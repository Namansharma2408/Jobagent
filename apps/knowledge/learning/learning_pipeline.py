from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.mappings.semantic import SemanticMapping, SemanticMapper
from apps.knowledge.mappings.patterns import (
    QuestionPattern, RuleCandidate, EntityCandidate, FactRequirement,
    get_pattern_normalizer
)
from apps.knowledge.facts.store import FactStore
from apps.knowledge.rules.derived import DerivedAnswerEngine
from apps.knowledge.indexes.resolution_index import ResolutionIndex
from apps.forms.classifier import ClassificationResult
from apps.forms.models import FieldKind
from apps.knowledge.facts.entities import EntityType


@dataclass
class CandidateMapping:
    """A candidate mapping awaiting promotion."""
    mapping_id: str
    question: str
    normalized_question: str
    intent: str
    entity: str
    parameters: dict[str, Any]
    field_kind: str
    source: str  # BUILTIN, DETERMINISTIC, VERIFIED_KNOWLEDGE, LLM, USER
    confidence: float
    status: str = "candidate"  # candidate, authoritative, suspended
    evidence: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    validated_at: str | None = None
    validation_count: int = 0
    contradiction_count: int = 0
    last_accessed: str = ""
    access_count: int = 0

    def to_semantic_mapping(self) -> SemanticMapping:
        return SemanticMapping(
            mapping_id=self.mapping_id,
            pattern=self.question,
            normalized_pattern=self.normalized_question,
            intent=self.intent,
            entity_extractor=self._infer_extractor(),
            parameters=self.parameters,
            field_kind=self.field_kind,
            confidence=self.confidence,
            status="candidate",
            source=self.source,
            created_at=self.created_at,
        )

    def _infer_extractor(self) -> str:
        if self.intent in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS"):
            return "skill"
        elif self.intent in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
            return "country"
        return ""

    def touch(self) -> None:
        """Update last accessed time."""
        self.last_accessed = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.access_count += 1

    def is_stale(self, max_age_days: int = 30) -> bool:
        """Check if candidate hasn't been accessed recently."""
        if not self.last_accessed:
            return False
        from datetime import datetime, timedelta
        try:
            last = datetime.fromisoformat(self.last_accessed.replace('Z', '+00:00'))
            return datetime.utcnow() - last > timedelta(days=max_age_days)
        except Exception:
            return False


class PromotionPolicy:
    """
    Policy for promoting candidate mappings to authoritative.
    
    Requirements:
    - Deterministic evidence (rule evaluation succeeded)
    - Validated output (matches expected format/options)
    - Consistent repeated observations
    - No contradictions
    """

    def __init__(
        self,
        min_validations: int = 3,
        min_confidence: float = 0.8,
        max_contradictions: int = 0,
        require_deterministic_evidence: bool = True,
    ) -> None:
        self.min_validations = min_validations
        self.min_confidence = min_confidence
        self.max_contradictions = max_contradictions
        self.require_deterministic_evidence = require_deterministic_evidence

    def should_promote(self, candidate: CandidateMapping) -> tuple[bool, str]:
        if candidate.validation_count < self.min_validations:
            return False, f"Insufficient validations: {candidate.validation_count}/{self.min_validations}"

        if candidate.confidence < self.min_confidence:
            return False, f"Confidence too low: {candidate.confidence:.2f} < {self.min_confidence}"

        if candidate.contradiction_count > self.max_contradictions:
            return False, f"Too many contradictions: {candidate.contradiction_count} > {self.max_contradictions}"

        if self.require_deterministic_evidence:
            has_deterministic = any(
                e.get("type") == "deterministic_validation" and e.get("success")
                for e in candidate.evidence
            )
            if not has_deterministic:
                return False, "No deterministic validation evidence"

        return True, "Promotion criteria met"

    def should_demote(self, candidate: CandidateMapping) -> tuple[bool, str]:
        # Demote if contradictions exceed promotion threshold
        if candidate.contradiction_count > self.max_contradictions:
            return True, f"Contradictions exceed threshold: {candidate.contradiction_count} > {self.max_contradictions}"

        # Demote if confidence drops below promotion threshold
        if candidate.confidence < self.min_confidence:
            return True, f"Confidence below promotion threshold: {candidate.confidence:.2f} < {self.min_confidence}"

        # Demote if confidence critically low
        if candidate.confidence < 0.3:
            return True, f"Confidence critically low: {candidate.confidence:.2f}"

        return False, ""


class LearningPipeline:
    """
    Self-learning pipeline for discovering and promoting semantic mappings.
    
    Flow:
    UNKNOWN QUESTION -> DEEP RESOLUTION -> VALIDATED MAPPING -> CANDIDATE -> PROMOTION -> FAST INDEX
    """

    # Learning sources in order of quality
    SOURCE_QUALITY = {
        "BUILTIN": 1.0,
        "DETERMINISTIC": 0.95,
        "VERIFIED_KNOWLEDGE": 0.9,
        "LLM": 0.9,
        "USER": 0.85,
        "MIGRATED": 0.75,
    }

    def __init__(
        self,
        fact_store: FactStore,
        semantic_mapper: SemanticMapper,
        derived_engine: DerivedAnswerEngine,
        resolution_index: ResolutionIndex,
        promotion_policy: PromotionPolicy | None = None,
        candidate_ttl_days: int = 30,
        max_candidates: int = 10000,
    ) -> None:
        self.fact_store = fact_store
        self.semantic_mapper = semantic_mapper
        self.derived_engine = derived_engine
        self.resolution_index = resolution_index
        self.promotion_policy = promotion_policy or PromotionPolicy()
        self.candidate_ttl_days = candidate_ttl_days
        self.max_candidates = max_candidates

        self._candidates: dict[str, CandidateMapping] = {}
        self._candidate_counter = 0

        # Missing discovery tracking
        self._rule_candidates: dict[str, RuleCandidate] = {}
        self._entity_candidates: dict[str, EntityCandidate] = {}
        self._fact_requirements: list[FactRequirement] = []
        self._rule_candidate_counter = 0
        self._entity_candidate_counter = 0

        # Statistics
        self._stats = {
            "total_questions_seen": 0,
            "new_questions": 0,
            "known_questions": 0,
            "new_patterns": 0,
            "known_patterns": 0,
            "candidate_mappings_created": 0,
            "promoted_mappings": 0,
            "rejected_mappings": 0,
            "demoted_mappings": 0,
            "rule_candidates_discovered": 0,
            "entity_candidates_discovered": 0,
            "fact_requirements_identified": 0,
            "first_pass_resolution_rate": 0.0,
            "fast_path_resolution_rate": 0.0,
            "llm_fallback_rate": 0.0,
        }

    def process_unknown_question(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None,
        llm_mapping: dict[str, Any] | None,
        derived_result: Any | None,
        options: list[str] | None = None,
    ) -> CandidateMapping | None:
        """
        Process an unknown question that went through deep resolution.
        
        If LLM provided a mapping and derived engine validated it, create a candidate.
        """
        self._stats["total_questions_seen"] += 1
        
        if not llm_mapping:
            return None

        intent = llm_mapping.get("intent")
        entity = llm_mapping.get("entity", "")
        parameters = llm_mapping.get("parameters", {})

        if not intent:
            return None

        # Check if derived engine can validate this mapping
        derived = self.derived_engine.derive(intent, entity, parameters)
        if not derived.success:
            # Track missing rule/fact
            self._track_missing_rule_or_fact(intent, entity, parameters, derived.error)
            return None

        # Deduplicate: check for existing equivalent candidate
        existing = self._find_equivalent_candidate(question, intent, entity, parameters)
        if existing:
            existing.touch()
            self._stats["known_questions"] += 1
            return self._update_candidate_with_validation(existing, derived, llm_mapping)

        self._stats["new_questions"] += 1
        
        # Create candidate
        self._candidate_counter += 1
        mapping_id = f"candidate_{self._candidate_counter}_{int(time.time())}"

        # Determine source quality
        source = llm_mapping.get("source", "LLM")
        base_confidence = llm_mapping.get("confidence", 0.8)
        quality = self.SOURCE_QUALITY.get(source, 0.7)
        confidence = min(0.99, base_confidence * quality)

        candidate = CandidateMapping(
            mapping_id=mapping_id,
            question=question,
            normalized_question=self._normalize(question),
            intent=intent,
            entity=entity,
            parameters=parameters,
            field_kind=field_kind.value if field_kind else "unknown",
            source=source,
            confidence=confidence,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            last_accessed=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            evidence=[{
                "type": "deterministic_validation" if derived.success else "llm_only",
                "success": derived.success,
                "rule_id": derived.rule_id,
                "derived_value": derived.value,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }],
        )

        self._candidates[mapping_id] = candidate
        self._stats["candidate_mappings_created"] += 1
        self._enforce_candidate_limit()
        return candidate

    def _find_equivalent_candidate(
        self, 
        question: str, 
        intent: str, 
        entity: str, 
        parameters: dict[str, Any]
    ) -> CandidateMapping | None:
        """Find semantically equivalent candidate for deduplication."""
        normalized = self._normalize(question)
        
        for candidate in self._candidates.values():
            if candidate.intent != intent:
                continue
            if candidate.entity != entity:
                continue
            # Check parameter equivalence
            if self._params_equivalent(candidate.parameters, parameters):
                # Check normalized question similarity
                if candidate.normalized_question == normalized:
                    return candidate
        return None

    def _params_equivalent(self, p1: dict[str, Any], p2: dict[str, Any]) -> bool:
        """Check if two parameter dicts are semantically equivalent."""
        # Normalize and compare
        keys = set(p1.keys()) | set(p2.keys())
        for k in keys:
            v1 = p1.get(k)
            v2 = p2.get(k)
            if v1 != v2:
                return False
        return True

    def _update_candidate_with_validation(
        self, 
        candidate: CandidateMapping, 
        derived: Any, 
        llm_mapping: dict[str, Any]
    ) -> CandidateMapping:
        """Update existing candidate with new validation evidence."""
        candidate.touch()
        candidate.evidence.append({
            "type": "deterministic_validation" if derived.success else "llm_only",
            "success": derived.success,
            "rule_id": derived.rule_id,
            "derived_value": derived.value,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        
        if derived.success:
            candidate.validation_count += 1
            # Boost confidence slightly for repeated validation
            candidate.confidence = min(0.99, candidate.confidence + 0.01)
        else:
            candidate.contradiction_count += 1
            
        return candidate

    def record_validation(
        self,
        mapping_id: str,
        success: bool,
        validation_type: str = "deterministic",
        details: dict[str, Any] | None = None,
    ) -> bool:
        """Record a validation result for a candidate."""
        candidate = self._candidates.get(mapping_id)
        if not candidate:
            return False

        candidate.touch()
        candidate.validation_count += 1
        if not success:
            candidate.contradiction_count += 1
        else:
            # Boost confidence on successful validation
            candidate.confidence = min(0.99, candidate.confidence + 0.02)

        candidate.evidence.append({
            "type": validation_type,
            "success": success,
            "details": details or {},
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })

        # Check for promotion
        should_promote, reason = self.promotion_policy.should_promote(candidate)
        if should_promote:
            self._promote_candidate(mapping_id, candidate)
            return True

        # Check for demotion
        should_demote, reason = self.promotion_policy.should_demote(candidate)
        if should_demote:
            self._demote_candidate(mapping_id, candidate)

        return False

    def _promote_candidate(self, mapping_id: str, candidate: CandidateMapping) -> None:
        """Promote candidate to authoritative mapping."""
        semantic_mapping = candidate.to_semantic_mapping()
        semantic_mapping.status = "authoritative"
        semantic_mapping.promoted_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        self.semantic_mapper.add_learned_mapping(semantic_mapping)
        self.resolution_index.add_mapping(semantic_mapping)

        # Also learn the question pattern
        self.semantic_mapper.learn_pattern(
            candidate.question,
            # Create a QuestionConcept from candidate
            self._candidate_to_concept(candidate),
            field_kind=FieldKind(candidate.field_kind) if candidate.field_kind != "unknown" else None,
            source=candidate.source,
            validation_success=True,
        )

        del self._candidates[mapping_id]
        self._stats["promoted_mappings"] += 1

    def _candidate_to_concept(self, candidate: CandidateMapping):
        from apps.knowledge.mappings.semantic import QuestionConcept
        from apps.forms.classifier import QuestionCategory
        return QuestionConcept(
            intent=candidate.intent,
            entity=candidate.entity,
            parameters=candidate.parameters,
            confidence=candidate.confidence,
            original_question=candidate.question,
        )

    def _demote_candidate(self, mapping_id: str, candidate: CandidateMapping) -> None:
        """Demote candidate (or authoritative mapping) to suspended."""
        if mapping_id in self._candidates:
            candidate.status = "suspended"
            self._stats["demoted_mappings"] += 1
            # Don't delete - keep for analysis

    def record_resolution_outcome(
        self,
        question: str,
        source: str,
        success: bool,
        used_llm: bool = False,
    ) -> None:
        """Record resolution outcome for statistics."""
        self._stats["total_questions_seen"] += 1
        
        if source in ("runtime_cache", "derived_rule", "semantic_mapping", "canonical_fact"):
            self._stats["first_pass_resolution_rate"] = (
                (self._stats["first_pass_resolution_rate"] * (self._stats["total_questions_seen"] - 1) + 1)
                / self._stats["total_questions_seen"]
            )
        elif source in ("runtime_cache", "derived_rule:fast"):
            self._stats["fast_path_resolution_rate"] = (
                (self._stats["fast_path_resolution_rate"] * (self._stats["total_questions_seen"] - 1) + 1)
                / self._stats["total_questions_seen"]
            )
        
        if used_llm:
            self._stats["llm_fallback_rate"] = (
                (self._stats["llm_fallback_rate"] * (self._stats["total_questions_seen"] - 1) + 1)
                / self._stats["total_questions_seen"]
            )

    def _track_missing_rule_or_fact(
        self, 
        intent: str, 
        entity: str, 
        parameters: dict[str, Any],
        error: str | None
    ) -> None:
        """Track missing rules or facts when derivation fails."""
        error = error or ""
        
        # Check if it's a missing fact
        if "missing" in error.lower() or "not found" in error.lower():
            fact_key = self._infer_missing_fact(intent, entity, parameters)
            if fact_key:
                req = FactRequirement(
                    fact_key=fact_key,
                    fact_type="INTEGER" if "year" in intent.lower() else "STRING",
                    reason=f"needed to answer {intent}({entity})",
                    concept=intent,
                    entity=entity,
                    confidence=0.8,
                    created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                )
                # Deduplicate
                if not any(r.fact_key == fact_key for r in self._fact_requirements):
                    self._fact_requirements.append(req)
                    self._stats["fact_requirements_identified"] += 1
        
        # Check if it's a missing rule (concept not supported)
        if "no rules" in error.lower() or "unknown" in error.lower():
            rule_key = f"{intent}:{entity}"
            if rule_key not in self._rule_candidates:
                self._rule_candidate_counter += 1
                candidate = RuleCandidate(
                    candidate_id=f"rule_cand_{self._rule_candidate_counter}",
                    concept=intent,
                    entity_slot="skill" if entity else "static",
                    description=f"Rule for {intent} with entity {entity}",
                    required_facts=[self._infer_missing_fact(intent, entity, parameters)] if entity else [],
                    observation_count=1,
                    confidence=0.6,
                    created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                )
                self._rule_candidates[rule_key] = candidate
                self._stats["rule_candidates_discovered"] += 1
            else:
                self._rule_candidates[rule_key].observation_count += 1

    def _infer_missing_fact(self, intent: str, entity: str, parameters: dict[str, Any]) -> str:
        """Infer the missing canonical fact key."""
        if intent in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
            if entity:
                skill_key = entity.lower().replace(" ", "_").replace(".", "_")
                return f"skills.{skill_key}.started_at"
        elif intent in ("WORK_AUTHORIZATION", "COUNTRY_CODE"):
            if entity:
                return f"location.current_country"
        return ""

    def discover_missing_entity(self, question: str, entity_text: str, entity_type: EntityType) -> EntityCandidate | None:
        """Track a potentially missing entity from repeated mentions."""
        key = f"{entity_type.value}:{entity_text.lower()}"
        if key in self._entity_candidates:
            self._entity_candidates[key].observation_count += 1
            return self._entity_candidates[key]
        
        self._entity_candidate_counter += 1
        candidate = EntityCandidate(
            candidate_id=f"entity_cand_{self._entity_candidate_counter}",
            entity_text=entity_text,
            entity_type=entity_type,
            canonical_id=entity_text.lower().replace(" ", "_").replace(".", "_"),
            aliases=[entity_text],
            observation_count=1,
            confidence=0.5,
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        self._entity_candidates[key] = candidate
        self._stats["entity_candidates_discovered"] += 1
        return candidate

    def promote_entity_candidate(self, candidate_id: str) -> bool:
        """Promote an entity candidate to the registry."""
        candidate = None
        for c in self._entity_candidates.values():
            if c.candidate_id == candidate_id:
                candidate = c
                break
        if not candidate or candidate.observation_count < 3:
            return False
        
        # Add to entity registry
        self.semantic_mapper.entity_registry.add_entity(
            type('CanonicalEntity', (), {
                'id': candidate.canonical_id,
                'name': candidate.entity_text,
                'entity_type': candidate.entity_type,
                'aliases': [type('EntityAlias', (), {'alias': a})() for a in candidate.aliases],
                'attributes': {},
                'created_at': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                'updated_at': time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                'source': 'learned',
                'confidence': candidate.confidence,
                'status': 'active',
                'get_all_names': lambda self: [self.name.lower(), self.id.lower()] + [a.alias.lower() for a in self.aliases]
            })()
        )
        
        # Add aliases
        for alias in candidate.aliases:
            self.semantic_mapper.entity_registry.add_alias(candidate.canonical_id, alias, source="learned")
        
        del self._entity_candidates[candidate_id]
        return True

    def cleanup_stale_candidates(self) -> int:
        """Remove candidates that haven't been accessed recently."""
        removed = 0
        stale_ids = [
            cid for cid, cand in self._candidates.items()
            if cand.is_stale(self.candidate_ttl_days) and cand.status == "candidate"
        ]
        for cid in stale_ids:
            del self._candidates[cid]
            removed += 1
        return removed

    def _enforce_candidate_limit(self) -> None:
        """Enforce maximum candidate limit by removing oldest stale candidates."""
        if len(self._candidates) <= self.max_candidates:
            return
        
        # Sort by last_accessed and remove oldest stale ones
        sorted_candidates = sorted(
            self._candidates.items(),
            key=lambda x: x[1].last_accessed or ""
        )
        to_remove = len(self._candidates) - self.max_candidates
        for cid, _ in sorted_candidates[:to_remove]:
            if self._candidates[cid].status == "candidate":
                del self._candidates[cid]

    def get_candidate(self, mapping_id: str) -> CandidateMapping | None:
        return self._candidates.get(mapping_id)

    def get_all_candidates(self) -> list[CandidateMapping]:
        return list(self._candidates.values())

    def find_candidate_for_question(self, question: str) -> CandidateMapping | None:
        normalized = self._normalize(question)
        for candidate in self._candidates.values():
            if candidate.normalized_question == normalized:
                return candidate
        return None

    def get_rule_candidates(self) -> list[RuleCandidate]:
        return list(self._rule_candidates.values())

    def get_entity_candidates(self) -> list[EntityCandidate]:
        return list(self._entity_candidates.values())

    def get_fact_requirements(self) -> list[FactRequirement]:
        return list(self._fact_requirements)

    def get_stats(self) -> dict[str, Any]:
        return dict(self._stats)

    def _normalize(self, question: str) -> str:
        return get_pattern_normalizer().normalize(question)


def create_learning_pipeline(
    fact_store: FactStore,
    semantic_mapper: SemanticMapper,
    derived_engine: DerivedAnswerEngine,
    resolution_index: ResolutionIndex,
) -> LearningPipeline:
    return LearningPipeline(
        fact_store,
        semantic_mapper,
        derived_engine,
        resolution_index,
    )