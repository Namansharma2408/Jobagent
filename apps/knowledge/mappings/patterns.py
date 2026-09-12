from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from apps.forms.classifier import QuestionCategory
from apps.forms.models import FieldKind
from apps.knowledge.facts.entities import EntityType


@dataclass
class QuestionPattern:
    """
    Reusable semantic pattern for question interpretation.
    
    Represents: normalized_pattern -> intent + entity_slot + parameters
    """
    pattern_id: str
    normalized_pattern: str
    intent: str
    entity_slot: str = ""  # "skill", "country", "static", ""
    parameters: dict[str, Any] = field(default_factory=dict)
    field_kind: str = ""
    option_semantics: dict[str, str] = field(default_factory=dict)  # option_text -> semantic_value
    confidence: float = 0.0
    status: str = "candidate"  # candidate, authoritative, suspended, deprecated
    source: str = "learned"  # builtin, learned, migrated, user
    created_at: str = ""
    promoted_at: str | None = None
    last_used: str = ""
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    contradiction_count: int = 0
    validation_count: int = 0
    version: int = 1
    evidence: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "normalized_pattern": self.normalized_pattern,
            "intent": self.intent,
            "entity_slot": self.entity_slot,
            "parameters": self.parameters,
            "field_kind": self.field_kind,
            "option_semantics": self.option_semantics,
            "confidence": self.confidence,
            "status": self.status,
            "source": self.source,
            "created_at": self.created_at,
            "promoted_at": self.promoted_at,
            "last_used": self.last_used,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "contradiction_count": self.contradiction_count,
            "validation_count": self.validation_count,
            "version": self.version,
            "evidence": self.evidence,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> QuestionPattern:
        return cls(**data)

    def matches_question(self, normalized_question: str) -> bool:
        """Check if this pattern matches a normalized question."""
        return (self.normalized_pattern in normalized_question or 
                normalized_question in self.normalized_pattern)

    def record_usage(self, success: bool) -> None:
        self.usage_count += 1
        self.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1

    def record_validation(self, success: bool, validation_type: str = "deterministic", 
                          details: dict[str, Any] | None = None) -> None:
        self.validation_count += 1
        if not success:
            self.contradiction_count += 1
        self.evidence.append({
            "type": validation_type,
            "success": success,
            "details": details or {},
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })


@dataclass
class SemanticCluster:
    """
    Cluster of equivalent question patterns mapping to same concept.
    """
    cluster_id: str
    canonical_intent: str
    entity_slot: str = ""
    member_pattern_ids: list[str] = field(default_factory=list)
    confidence: float = 0.0
    status: str = "candidate"  # candidate, authoritative, suspended
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    contradiction_count: int = 0
    created_at: str = ""
    promoted_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "cluster_id": self.cluster_id,
            "canonical_intent": self.canonical_intent,
            "entity_slot": self.entity_slot,
            "member_pattern_ids": self.member_pattern_ids,
            "confidence": self.confidence,
            "status": self.status,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "contradiction_count": self.contradiction_count,
            "created_at": self.created_at,
            "promoted_at": self.promoted_at,
        }


@dataclass
class OptionSemantic:
    """
    Learned semantic meaning of a form option in a specific concept context.
    """
    semantic_id: str
    concept: str
    option_text: str
    semantic_value: str  # TRUE, FALSE, REMOTE, ONSITE, COUNTRY:IN, etc.
    confidence: float = 0.0
    status: str = "candidate"
    source: str = "learned"
    usage_count: int = 0
    success_count: int = 0
    created_at: str = ""
    field_kind: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "semantic_id": self.semantic_id,
            "concept": self.concept,
            "option_text": self.option_text,
            "semantic_value": self.semantic_value,
            "confidence": self.confidence,
            "status": self.status,
            "source": self.source,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "created_at": self.created_at,
            "field_kind": self.field_kind,
        }


@dataclass
class RuleCandidate:
    """A missing rule discovered from repeated patterns."""
    candidate_id: str
    concept: str
    entity_slot: str
    description: str
    required_facts: list[str]
    observation_count: int = 0
    confidence: float = 0.0
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "concept": self.concept,
            "entity_slot": self.entity_slot,
            "description": self.description,
            "required_facts": self.required_facts,
            "observation_count": self.observation_count,
            "confidence": self.confidence,
            "created_at": self.created_at,
        }


@dataclass
class EntityCandidate:
    """A missing entity discovered from repeated mentions."""
    candidate_id: str
    entity_text: str
    entity_type: EntityType
    canonical_id: str = ""  # suggested canonical ID
    aliases: list[str] = field(default_factory=list)
    observation_count: int = 0
    confidence: float = 0.0
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "entity_text": self.entity_text,
            "entity_type": self.entity_type.value,
            "canonical_id": self.canonical_id,
            "aliases": self.aliases,
            "observation_count": self.observation_count,
            "confidence": self.confidence,
            "created_at": self.created_at,
        }


@dataclass
class FactRequirement:
    """A missing canonical fact required for a rule."""
    fact_key: str
    fact_type: str
    reason: str
    concept: str
    entity: str = ""
    confidence: float = 0.0
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "fact_key": self.fact_key,
            "fact_type": self.fact_type,
            "reason": self.reason,
            "concept": self.concept,
            "entity": self.entity,
            "confidence": self.confidence,
            "created_at": self.created_at,
        }


class PatternNormalizer:
    """Normalizes questions preserving semantics while removing noise."""
    
    # Prefixes that don't change semantic meaning
    QUESTION_PREFIXES = (
        "how many",
        "how much",
        "what is",
        "what are",
        "can you",
        "could you",
        "would you",
        "do you",
        "does your",
        "are you",
        "is your",
        "have you",
        "has your",
        "tell me",
        "please tell",
        "i would like to know",
        "we would like to know",
        "what is your",
        "what are your",
    )
    
    # Wording variants that map to same concept
    WORDING_VARIANTS = {
        "years of experience": "experience_years",
        "years experience": "experience_years",
        "experience in years": "experience_years",
        "how long have you worked": "experience_years",
        "how long have you used": "experience_years",
        "years using": "experience_years",
        "years with": "experience_years",
        "experience with": "experience_years",
        "authorized to work": "work_authorized",
        "legally authorized": "work_authorized",
        "eligible to work": "work_authorized",
        "right to work": "work_authorized",
        "work authorization": "work_authorized",
        "visa sponsorship": "sponsorship",
        "require sponsorship": "sponsorship",
        "need sponsorship": "sponsorship",
        "will you require sponsorship": "sponsorship",
        "country of residence": "current_country",
        "country code": "phone_country_code",
        "phone country code": "phone_country_code",
        "mobile country code": "phone_country_code",
        "calling code": "phone_country_code",
        "dialing code": "phone_country_code",
        "isd code": "phone_country_code",
        "notice period": "notice_period",
        "days of notice": "notice_period",
        "how many days notice": "notice_period",
        "expected salary": "expected_salary",
        "desired salary": "expected_salary",
        "salary expectation": "expected_salary",
        "current salary": "current_salary",
        "current compensation": "current_salary",
        "highest qualification": "education",
        "highest degree": "education",
        "willing to relocate": "relocation",
        "open to relocation": "relocation",
        "remote work": "remote",
        "work from home": "remote",
        "work remotely": "remote",
        "hybrid work": "hybrid",
        "onsite work": "onsite",
        "on-site work": "onsite",
    }
    
    # Terms that must NOT be normalized away
    PROTECTED_TERMS = {
        "not", "no", "never", "none", "without", "lack", "absence",
        "at least", "minimum", "min", "more than", "greater than", "above",
        "less than", "maximum", "max", "fewer than", "under", "below",
        "equal to", "exactly",
        "year", "years", "month", "months", "day", "days",
        "skill", "language", "framework", "technology", "tool",
    }

    def normalize(self, question: str) -> str:
        """Normalize question preserving semantic meaning."""
        text = question.lower().strip()
        
        # Remove question marks
        text = text.replace("?", "")
        
        # Remove common prefixes
        for prefix in self.QUESTION_PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
                break
        
        # Apply wording variants (longest first to avoid partial matches)
        for variant, canonical in sorted(self.WORDING_VARIANTS.items(), key=lambda x: -len(x[0])):
            text = text.replace(variant, canonical)
        
        # Normalize whitespace and punctuation
        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"\s+", "_", text.strip())
        text = text.strip("_")
        
        return text

    def extract_threshold(self, question: str) -> tuple[int | None, str | None]:
        """Extract numeric threshold and unit from question."""
        question_lower = question.lower()
        
        # "at least 3 years", "minimum 3 years", "more than 3 years"
        patterns = [
            (r"at least\s+(\d+)\s*(year|month|day)", "at_least"),
            (r"minimum\s+(\d+)\s*(year|month|day)", "at_least"),
            (r"more than\s+(\d+)\s*(year|month|day)", "greater_than"),
            (r"greater than\s+(\d+)\s*(year|month|day)", "greater_than"),
            (r"above\s+(\d+)\s*(year|month|day)", "greater_than"),
            (r"less than\s+(\d+)\s*(year|month|day)", "less_than"),
            (r"fewer than\s+(\d+)\s*(year|month|day)", "less_than"),
            (r"under\s+(\d+)\s*(year|month|day)", "less_than"),
            (r"below\s+(\d+)\s*(year|month|day)", "less_than"),
            (r"maximum\s+(\d+)\s*(year|month|day)", "at_most"),
            (r"max\s+(\d+)\s*(year|month|day)", "at_most"),
            (r"exactly\s+(\d+)\s*(year|month|day)", "equal"),
            (r"equal to\s+(\d+)\s*(year|month|day)", "equal"),
            (r"(\d+)\s*(year|month|day)\s*or\s*more", "at_least"),
            (r"(\d+)\s*(year|month|day)\s*or\s*less", "at_most"),
        ]
        
        for pattern, comparison in patterns:
            match = re.search(pattern, question_lower)
            if match:
                value = int(match.group(1))
                unit = match.group(2)
                return value, comparison
        
        return None, None

    def has_negation(self, question: str) -> bool:
        """Check if question contains semantic negation."""
        question_lower = question.lower()
        negation_indicators = [
            "not authorized", "not eligible", "not willing", "not open",
            "do not have", "does not have", "don't have", "doesn't have",
            "have not", "haven't", "has not", "hasn't",
            "no experience", "without experience", "lack of experience",
            "no restrictions", "without restrictions",
            "not required", "not need", "don't need", "doesn't need",
        ]
        return any(neg in question_lower for neg in negation_indicators)

    def extract_comparison(self, question: str) -> tuple[str | None, int | None, str | None]:
        """Extract comparison operator, value, and unit."""
        threshold, comparison = self.extract_threshold(question)
        if threshold is not None:
            return comparison, threshold, "years"  # default unit
        return None, None, None


class PatternGeneralizer:
    """Generalizes question patterns to parameterized templates."""
    
    def __init__(self, entity_registry=None):
        self.entity_registry = entity_registry

    def generalize(self, question: str, intent: str, entity: str, 
                   parameters: dict[str, Any]) -> QuestionPattern | None:
        """Create a parameterized pattern from a concrete question."""
        normalized = self._normalize_for_generalization(question)
        
        # Identify entity slot type
        entity_slot = self._identify_entity_slot(intent, entity)
        
        # Create parameterized pattern by replacing entity with placeholder
        pattern_text = self._create_parameterized_pattern(normalized, entity, entity_slot)
        
        if not pattern_text or pattern_text == normalized:
            return None  # Could not generalize
        
        pattern = QuestionPattern(
            pattern_id=f"pattern_{intent.lower()}_{entity_slot}_{int(time.time())}",
            normalized_pattern=pattern_text,
            intent=intent,
            entity_slot=entity_slot,
            parameters=parameters,
            confidence=0.7,
            source="learned",
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        
        return pattern

    def _normalize_for_generalization(self, question: str) -> str:
        normalizer = PatternNormalizer()
        return normalizer.normalize(question)

    def _identify_entity_slot(self, intent: str, entity: str) -> str:
        if not entity:
            return "static"
        
        skill_intents = {"EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", 
                         "HAS_EXPERIENCE_AT_LEAST", "HAS_SKILL", "SKILL_PROFICIENCY"}
        country_intents = {"WORK_AUTHORIZATION", "COUNTRY_CODE", "CURRENT_COUNTRY", 
                           "SPONSORSHIP_REQUIRED", "VISA_TYPE"}
        
        if intent in skill_intents:
            return "skill"
        elif intent in country_intents:
            return "country"
        return "generic"

    def _create_parameterized_pattern(self, normalized: str, entity: str, entity_slot: str) -> str:
        if not entity:
            return normalized
        
        entity_normalized = re.sub(r"[^\w]+", "_", entity.lower()).strip("_")
        placeholder = f"<{entity_slot}>"
        
        # Try to replace the entity in the normalized pattern
        if entity_normalized in normalized:
            return normalized.replace(entity_normalized, placeholder)
        
        # Try with original entity variations
        for name in entity.split():
            name_norm = re.sub(r"[^\w]+", "_", name.lower()).strip("_")
            if name_norm in normalized:
                return normalized.replace(name_norm, placeholder)
        
        return normalized


class PatternClusterer:
    """Groups semantically equivalent patterns into clusters."""
    
    def __init__(self):
        self._clusters: dict[str, SemanticCluster] = {}
        self._pattern_to_cluster: dict[str, str] = {}

    def add_pattern(self, pattern: QuestionPattern) -> str:
        """Add a pattern to an existing cluster or create new cluster."""
        cluster_key = f"{pattern.intent}:{pattern.entity_slot}"
        
        if cluster_key in self._clusters:
            cluster = self._clusters[cluster_key]
            if pattern.pattern_id not in cluster.member_pattern_ids:
                cluster.member_pattern_ids.append(pattern.pattern_id)
                self._pattern_to_cluster[pattern.pattern_id] = cluster_key
                cluster.usage_count += pattern.usage_count
                cluster.success_count += pattern.success_count
                cluster.failure_count += pattern.failure_count
                cluster.contradiction_count += pattern.contradiction_count
        else:
            cluster = SemanticCluster(
                cluster_id=cluster_key,
                canonical_intent=pattern.intent,
                entity_slot=pattern.entity_slot,
                member_pattern_ids=[pattern.pattern_id],
                confidence=pattern.confidence,
                status=pattern.status,
                usage_count=pattern.usage_count,
                success_count=pattern.success_count,
                failure_count=pattern.failure_count,
                contradiction_count=pattern.contradiction_count,
                created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
            self._clusters[cluster_key] = cluster
            self._pattern_to_cluster[pattern.pattern_id] = cluster_key
        
        return cluster_key

    def get_cluster(self, cluster_key: str) -> SemanticCluster | None:
        return self._clusters.get(cluster_key)

    def get_pattern_cluster(self, pattern_id: str) -> str | None:
        return self._pattern_to_cluster.get(pattern_id)

    def all_clusters(self) -> list[SemanticCluster]:
        return list(self._clusters.values())

    def should_promote_cluster(self, cluster: SemanticCluster, 
                               min_usage: int = 5, min_success_rate: float = 0.8) -> bool:
        if cluster.status == "authoritative":
            return False
        if cluster.usage_count < min_usage:
            return False
        if cluster.success_count == 0:
            return False
        success_rate = cluster.success_count / max(1, cluster.usage_count)
        if success_rate < min_success_rate:
            return False
        if cluster.contradiction_count > 0:
            return False
        return True


# Global instances
_global_normalizer: PatternNormalizer | None = None
_global_generalizer: PatternGeneralizer | None = None
_global_clusterer: PatternClusterer | None = None


def get_pattern_normalizer() -> PatternNormalizer:
    global _global_normalizer
    if _global_normalizer is None:
        _global_normalizer = PatternNormalizer()
    return _global_normalizer


def get_pattern_generalizer(entity_registry=None) -> PatternGeneralizer:
    global _global_generalizer
    if _global_generalizer is None:
        _global_generalizer = PatternGeneralizer(entity_registry)
    return _global_generalizer


def get_pattern_clusterer() -> PatternClusterer:
    global _global_clusterer
    if _global_clusterer is None:
        _global_clusterer = PatternClusterer()
    return _global_clusterer