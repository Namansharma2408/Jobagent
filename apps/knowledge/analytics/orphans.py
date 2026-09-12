from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.facts.entities import CanonicalEntity, EntityType
from apps.knowledge.learning.learning_pipeline import CandidateMapping


@dataclass
class OrphanRecord:
    """An orphaned reference in the knowledge base."""
    reference_type: str  # mapping_entity, pattern_entity, cluster_pattern, option_semantic_concept, candidate_mapping, etc.
    referencing_id: str
    referenced_id: str
    referenced_type: str
    severity: str = "medium"  # low, medium, high
    details: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "reference_type": self.reference_type,
            "referencing_id": self.referencing_id,
            "referenced_id": self.referenced_id,
            "referenced_type": self.referenced_type,
            "severity": self.severity,
            "details": self.details,
        }


class OrphanDetector:
    """Detects orphaned references across all knowledge types."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def find_all_orphans(self) -> list[OrphanRecord]:
        """Find all orphaned references."""
        orphans = []
        
        orphans.extend(self._find_mapping_entity_orphans())
        orphans.extend(self._find_pattern_entity_orphans())
        orphans.extend(self._find_cluster_pattern_orphans())
        orphans.extend(self._find_option_semantic_concept_orphans())
        orphans.extend(self._find_candidate_mapping_orphans())
        orphans.extend(self._find_fact_dependency_orphans())
        orphans.extend(self._find_rule_fact_orphans())
        
        return orphans
    
    def _find_mapping_entity_orphans(self) -> list[OrphanRecord]:
        """Find mappings referencing non-existent entities."""
        orphans = []
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        # Build set of valid entity IDs and aliases
        valid_entities = set()
        for e in entity_registry.all_entities():
            valid_entities.add(e.id)
            valid_entities.add(e.name.lower())
            for alias in e.aliases:
                valid_entities.add(alias.alias.lower())
        
        for m in self.core.semantic_mapper.all_mappings():
            if m.status != "authoritative":
                continue
            
            entity = m.parameters.get("skill") or m.parameters.get("country") or m.parameters.get("target_country")
            if entity and entity not in ("", "static", "current"):
                if entity.lower() not in valid_entities:
                    orphans.append(OrphanRecord(
                        reference_type="mapping_entity",
                        referencing_id=m.mapping_id,
                        referenced_id=entity,
                        referenced_type="entity",
                        severity="high",
                        details={
                            "mapping_pattern": m.pattern,
                            "intent": m.intent,
                            "entity_extractor": m.entity_extractor,
                        },
                    ))
        
        return orphans
    
    def _find_pattern_entity_orphans(self) -> list[OrphanRecord]:
        """Find patterns referencing non-existent entities."""
        orphans = []
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        valid_entities = set()
        for e in entity_registry.all_entities():
            valid_entities.add(e.id)
            valid_entities.add(e.name.lower())
            for alias in e.aliases:
                valid_entities.add(alias.alias.lower())
        
        for p in self.core.semantic_mapper.all_patterns():
            if p.status != "authoritative":
                continue
            
            entity = p.parameters.get("skill") or p.parameters.get("country")
            if entity and entity not in ("", "static", "current"):
                if entity.lower() not in valid_entities:
                    orphans.append(OrphanRecord(
                        reference_type="pattern_entity",
                        referencing_id=p.pattern_id,
                        referenced_id=entity,
                        referenced_type="entity",
                        severity="high",
                        details={
                            "pattern": p.normalized_pattern,
                            "intent": p.intent,
                            "entity_slot": p.entity_slot,
                        },
                    ))
        
        return orphans
    
    def _find_cluster_pattern_orphans(self) -> list[OrphanRecord]:
        """Find clusters referencing non-existent patterns."""
        orphans = []
        pattern_ids = set(p.pattern_id for p in self.core.semantic_mapper.all_patterns())
        
        for c in self.core.semantic_mapper.all_clusters():
            for member_id in c.member_pattern_ids:
                if member_id not in pattern_ids:
                    orphans.append(OrphanRecord(
                        reference_type="cluster_pattern",
                        referencing_id=c.cluster_id,
                        referenced_id=member_id,
                        referenced_type="pattern",
                        severity="medium",
                        details={
                            "cluster_intent": c.canonical_intent,
                        },
                    ))
        
        return orphans
    
    def _find_option_semantic_concept_orphans(self) -> list[OrphanRecord]:
        """Find option semantics referencing concepts without mappings."""
        orphans = []
        
        # Get all concepts that have authoritative mappings
        valid_concepts = set()
        for m in self.core.semantic_mapper.all_mappings():
            if m.status == "authoritative":
                valid_concepts.add(m.intent)
        
        for s in self.core.semantic_mapper._option_semantics.values():
            if s.status != "authoritative":
                continue
            
            if s.concept not in valid_concepts:
                orphans.append(OrphanRecord(
                    reference_type="option_semantic_concept",
                    referencing_id=s.semantic_id,
                    referenced_id=s.concept,
                    referenced_type="concept",
                    severity="medium",
                    details={
                        "option_text": s.option_text,
                        "semantic_value": s.semantic_value,
                    },
                ))
        
        return orphans
    
    def _find_candidate_mapping_orphans(self) -> list[OrphanRecord]:
        """Find candidates referencing non-existent entities or concepts."""
        orphans = []
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        valid_entities = set()
        for e in entity_registry.all_entities():
            valid_entities.add(e.id)
            valid_entities.add(e.name.lower())
            for alias in e.aliases:
                valid_entities.add(alias.alias.lower())
        
        # Valid concepts from authoritative mappings
        valid_concepts = set()
        for m in self.core.semantic_mapper.all_mappings():
            if m.status == "authoritative":
                valid_concepts.add(m.intent)
        
        for c in self.core.learning_pipeline.get_all_candidates():
            if c.status == "archived":
                continue
            
            # Check entity
            if c.entity and c.entity not in ("", "static", "current"):
                if c.entity.lower() not in valid_entities:
                    orphans.append(OrphanRecord(
                        reference_type="candidate_entity",
                        referencing_id=c.mapping_id,
                        referenced_id=c.entity,
                        referenced_type="entity",
                        severity="medium",
                        details={
                            "question": c.question,
                            "intent": c.intent,
                        },
                    ))
            
            # Check concept
            if c.intent not in valid_concepts:
                orphans.append(OrphanRecord(
                    reference_type="candidate_concept",
                    referencing_id=c.mapping_id,
                    referenced_id=c.intent,
                    referenced_type="concept",
                    severity="low",
                    details={
                        "question": c.question,
                        "source": c.source,
                    },
                ))
        
        return orphans
    
    def _find_fact_dependency_orphans(self) -> list[OrphanRecord]:
        """Find facts referencing other facts that don't exist."""
        orphans = []
        fact_store = self.core.fact_store
        fact_store.load()
        facts = fact_store.all_facts()
        
        fact_keys = set(facts.keys())
        
        for fact in facts.values():
            for dep in fact.dependencies:
                if dep not in fact_keys:
                    orphans.append(OrphanRecord(
                        reference_type="fact_dependency",
                        referencing_id=fact.key,
                        referenced_id=dep,
                        referenced_type="fact",
                        severity="high",
                        details={
                            "fact_type": fact.value_type.value,
                            "source": fact.provenance.source.value,
                        },
                    ))
        
        return orphans
    
    def _find_rule_fact_orphans(self) -> list[OrphanRecord]:
        """Find rules referencing non-existent facts."""
        orphans = []
        rule_engine = self.core.rule_engine
        rule_registry = rule_engine._registry if hasattr(rule_engine, '_registry') else {}
        
        fact_store = self.core.fact_store
        fact_store.load()
        fact_keys = set(fact_store.all_facts().keys())
        
        for rule_id, rule in rule_registry.items():
            for fact_key in rule.input_fact_keys:
                if fact_key not in fact_keys:
                    orphans.append(OrphanRecord(
                        reference_type="rule_fact",
                        referencing_id=rule_id,
                        referenced_id=fact_key,
                        referenced_type="fact",
                        severity="high",
                        details={
                            "rule_type": type(rule).__name__,
                        },
                    ))
        
        return orphans


def create_orphan_detector(core: KnowledgeCore) -> OrphanDetector:
    """Create an orphan detector."""
    return OrphanDetector(core)