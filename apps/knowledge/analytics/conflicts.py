from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import OptionSemantic
from apps.knowledge.facts.store import Fact, FactSource
from apps.knowledge.facts.entities import CanonicalEntity, EntityAlias
from apps.knowledge.rules.engine import RuleEngine
from apps.knowledge.store import KnowledgeStore


@dataclass
class ConflictRecord:
    """A detected conflict in the knowledge base."""
    conflict_type: str  # mapping, fact, rule, option_semantic, entity
    description: str
    involved_ids: list[str]
    severity: str = "medium"  # low, medium, high, critical
    details: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "conflict_type": self.conflict_type,
            "description": self.description,
            "involved_ids": self.involved_ids,
            "severity": self.severity,
            "details": self.details,
        }


class ConflictDetector:
    """Detects conflicts across all knowledge types."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def find_all_conflicts(self) -> list[ConflictRecord]:
        """Find all conflicts."""
        conflicts = []
        
        conflicts.extend(self._find_mapping_conflicts())
        conflicts.extend(self._find_fact_conflicts())
        conflicts.extend(self._find_rule_conflicts())
        conflicts.extend(self._find_option_semantic_conflicts())
        conflicts.extend(self._find_entity_conflicts())
        
        return conflicts
    
    # ============================================================
    # MAPPING CONFLICTS
    # ============================================================
    
    def _find_mapping_conflicts(self) -> list[ConflictRecord]:
        """Detect mappings with same question semantics but different concepts/rules."""
        conflicts = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        mappings = semantic_mapper.all_mappings()
        
        # Group by normalized pattern (questions that would match the same input)
        by_pattern: dict[str, list[SemanticMapping]] = {}
        for m in mappings:
            if m.status != "authoritative":
                continue
            by_pattern.setdefault(m.normalized_pattern, []).append(m)
        
        for pattern, maps in by_pattern.items():
            if len(maps) <= 1:
                continue
            
            # Check if they map to different intents
            intents = set(m.intent for m in maps)
            if len(intents) > 1:
                conflicts.append(ConflictRecord(
                    conflict_type="mapping",
                    description=f"Pattern '{pattern}' maps to multiple intents: {', '.join(intents)}",
                    involved_ids=[m.mapping_id for m in maps],
                    severity="high",
                    details={
                        "pattern": pattern,
                        "intents": list(intents),
                        "mappings": [
                            {"id": m.mapping_id, "intent": m.intent, "entity_extractor": m.entity_extractor}
                            for m in maps
                        ],
                    },
                ))
            
            # Check if same intent but different entity extractors (could be valid)
            extractors = set(m.entity_extractor for m in maps)
            if len(extractors) > 1 and len(intents) == 1:
                intent = next(iter(intents))
                # This might be OK (e.g., EXPERIENCE_YEARS with skill vs static)
                # But flag for review if both are authoritative
                conflicts.append(ConflictRecord(
                    conflict_type="mapping",
                    description=f"Pattern '{pattern}' for intent '{intent}' has multiple entity extractors: {', '.join(extractors)}",
                    involved_ids=[m.mapping_id for m in maps],
                    severity="medium",
                    details={
                        "pattern": pattern,
                        "intent": intent,
                        "extractors": list(extractors),
                    },
                ))
        
        return conflicts
    
    # ============================================================
    # FACT CONFLICTS
    # ============================================================
    
    def _find_fact_conflicts(self) -> list[ConflictRecord]:
        """Detect contradictory authoritative facts with same key."""
        conflicts = []
        fact_store = self.core.fact_store
        fact_store.load()
        facts = fact_store.all_facts()
        
        # Group by key
        by_key: dict[str, list[Fact]] = {}
        for fact in facts.values():
            by_key.setdefault(fact.key, []).append(fact)
        
        for key, fact_list in by_key.items():
            if len(fact_list) <= 1:
                continue
            
            # Check for contradictory values among high-priority sources
            high_priority = [f for f in fact_list if f.provenance.source in (
                FactSource.USER, FactSource.VERIFIED_PROFILE, FactSource.VERIFIED_KNOWLEDGE
            )]
            
            if len(high_priority) > 1:
                values = set(str(f.value) for f in high_priority)
                if len(values) > 1:
                    conflicts.append(ConflictRecord(
                        conflict_type="fact",
                        description=f"Fact '{key}' has contradictory values from authoritative sources: {', '.join(values)}",
                        involved_ids=[f.key for f in high_priority],
                        severity="critical",
                        details={
                            "key": key,
                            "values": list(values),
                            "sources": [f.provenance.source.value for f in high_priority],
                            "versions": [f.version for f in high_priority],
                        },
                    ))
            
            # Also check for contradictions between derived and user facts
            user_facts = [f for f in fact_list if f.provenance.source == FactSource.USER]
            derived_facts = [f for f in fact_list if f.provenance.source == FactSource.DETERMINISTIC_DERIVATION]
            
            if user_facts and derived_facts:
                user_values = set(str(f.value) for f in user_facts)
                derived_values = set(str(f.value) for f in derived_facts)
                
                if user_values != derived_values:
                    conflicts.append(ConflictRecord(
                        conflict_type="fact",
                        description=f"Fact '{key}' user value(s) {user_values} differ from derived value(s) {derived_values}",
                        involved_ids=[f.key for f in user_facts + derived_facts],
                        severity="high",
                        details={
                            "key": key,
                            "user_values": list(user_values),
                            "derived_values": list(derived_values),
                        },
                    ))
        
        return conflicts
    
    # ============================================================
    # RULE CONFLICTS
    # ============================================================
    
    def _find_rule_conflicts(self) -> list[ConflictRecord]:
        """Detect multiple rules claiming same concept with incompatible outputs."""
        conflicts = []
        rule_engine = self.core.rule_engine
        rule_registry = rule_engine._registry if hasattr(rule_engine, '_registry') else {}
        
        # Group rules by the concept they claim to resolve
        # This is heuristic - rules don't explicitly declare concepts
        # We infer from input_fact_keys and rule_id
        by_concept: dict[str, list] = {}
        
        for rule_id, rule in rule_registry.items():
            # Infer concept from rule_id and input facts
            concept = self._infer_rule_concept(rule_id, rule)
            if concept:
                by_concept.setdefault(concept, []).append((rule_id, rule))
        
        for concept, rules in by_concept.items():
            if len(rules) <= 1:
                continue
            
            # Check if rules could produce different outputs for same inputs
            # This is a simplified check - full analysis would need test cases
            if self._rules_potentially_conflict(rules):
                conflicts.append(ConflictRecord(
                    conflict_type="rule",
                    description=f"Multiple rules for concept '{concept}' may produce conflicting outputs",
                    involved_ids=[r[0] for r in rules],
                    severity="medium",
                    details={
                        "concept": concept,
                        "rules": [r[0] for r in rules],
                        "input_facts": list(set().union(*[set(r[1].input_fact_keys) for r in rules])),
                    },
                ))
        
        return conflicts
    
    def _infer_rule_concept(self, rule_id: str, rule: Any) -> str | None:
        """Infer the concept a rule resolves."""
        # Heuristic based on rule_id
        rule_id_lower = rule_id.lower()
        
        concept_mapping = {
            "experience": "EXPERIENCE_YEARS",
            "skill": "HAS_SKILL",
            "authorization": "WORK_AUTHORIZATION",
            "sponsorship": "SPONSORSHIP_REQUIRED",
            "country": "COUNTRY_CODE",
            "salary": "SALARY",
            "notice": "NOTICE_PERIOD",
            "education": "EDUCATION",
            "date": "START_DATE",
            "contact": "CONTACT",
            "preference": "WORK_PREFERENCE",
        }
        
        for keyword, concept in concept_mapping.items():
            if keyword in rule_id_lower:
                return concept
        
        # Check input fact keys
        for key in rule.input_fact_keys:
            if key.startswith("skills."):
                return "EXPERIENCE_YEARS"
            if key.startswith("authorization."):
                return "WORK_AUTHORIZATION"
            if key.startswith("location."):
                return "COUNTRY_CODE"
            if key.startswith("compensation."):
                return "SALARY"
        
        return None
    
    def _rules_potentially_conflict(self, rules: list[tuple]) -> bool:
        """Check if rules could produce different outputs for same input."""
        # Simplified: if they have different input fact keys, they might
        # handle different cases, but if they have same input keys, they conflict
        input_key_sets = [set(r[1].input_fact_keys) for r in rules]
        
        # If all have identical input keys, they definitely conflict
        if len(set(frozenset(s) for s in input_key_sets)) == 1:
            return True
        
        # If they significantly overlap, they might conflict
        for i in range(len(input_key_sets)):
            for j in range(i + 1, len(input_key_sets)):
                overlap = input_key_sets[i] & input_key_sets[j]
                if len(overlap) >= 2:  # Share at least 2 input facts
                    return True
        
        return False
    
    # ============================================================
    # OPTION SEMANTIC CONFLICTS
    # ============================================================
    
    def _find_option_semantic_conflicts(self) -> list[ConflictRecord]:
        """Detect same concept + option pattern with different semantic meanings."""
        conflicts = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        option_semantics = list(semantic_mapper._option_semantics.values())
        
        # Group by concept + option_text
        by_concept_option: dict[str, list[OptionSemantic]] = {}
        for s in option_semantics:
            if s.status != "authoritative":
                continue
            key = f"{s.concept}:{s.option_text.lower().strip()}"
            by_concept_option.setdefault(key, []).append(s)
        
        for key, semantics in by_concept_option.items():
            if len(semantics) <= 1:
                continue
            
            # Check for different semantic values
            values = set(s.semantic_value for s in semantics)
            if len(values) > 1:
                conflicts.append(ConflictRecord(
                    conflict_type="option_semantic",
                    description=f"Option '{key}' maps to multiple semantic values: {', '.join(values)}",
                    involved_ids=[s.semantic_id for s in semantics],
                    severity="high",
                    details={
                        "concept_option": key,
                        "values": list(values),
                        "semantics": [
                            {"id": s.semantic_id, "value": s.semantic_value, "confidence": s.confidence, "source": s.source}
                            for s in semantics
                        ],
                    },
                ))
        
        return conflicts
    
    # ============================================================
    # ENTITY CONFLICTS
    # ============================================================
    
    def _find_entity_conflicts(self) -> list[ConflictRecord]:
        """Detect aliases pointing to competing entities."""
        conflicts = []
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        # Build alias -> entity mapping
        alias_to_entities: dict[str, list[CanonicalEntity]] = {}
        for entity in entity_registry.all_entities():
            for alias in entity.aliases:
                key = alias.alias.lower().strip()
                alias_to_entities.setdefault(key, []).append(entity)
        
        for alias_text, entities in alias_to_entities.items():
            if len(entities) <= 1:
                continue
            
            # Check if entities are of different types (true conflict)
            types = set(e.entity_type for e in entities)
            if len(types) > 1:
                conflicts.append(ConflictRecord(
                    conflict_type="entity",
                    description=f"Alias '{alias_text}' maps to entities of different types: {', '.join(t.value for t in types)}",
                    involved_ids=[e.id for e in entities],
                    severity="high",
                    details={
                        "alias": alias_text,
                        "entities": [
                            {"id": e.id, "name": e.name, "type": e.entity_type.value}
                            for e in entities
                        ],
                    },
                ))
            else:
                # Same type but different entities - could be legitimate (e.g., two people named "John")
                # Flag as potential conflict for review
                if len(entities) > 2:
                    conflicts.append(ConflictRecord(
                        conflict_type="entity",
                        description=f"Alias '{alias_text}' maps to {len(entities)} entities of same type ({next(iter(types)).value})",
                        involved_ids=[e.id for e in entities],
                        severity="medium",
                        details={
                            "alias": alias_text,
                            "entities": [
                                {"id": e.id, "name": e.name, "type": e.entity_type.value}
                                for e in entities
                            ],
                        },
                    ))
        
        return conflicts


def create_conflict_detector(core: KnowledgeCore) -> ConflictDetector:
    """Create a conflict detector."""
    return ConflictDetector(core)