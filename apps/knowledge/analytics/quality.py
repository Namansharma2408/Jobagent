from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.facts.store import Fact, FactSource
from apps.knowledge.facts.entities import CanonicalEntity
from apps.knowledge.learning.learning_pipeline import CandidateMapping
from apps.knowledge.analytics.usage import UsageAnalyzer, UsageStats


@dataclass
class QualityScore:
    """Quality score for a knowledge item."""
    item_id: str
    item_type: str
    score: float  # 0.0 to 1.0
    quality_class: str  # AUTHORITATIVE, HEALTHY, WATCH, STALE, CONFLICTED, SUSPENDED, ARCHIVE_CANDIDATE
    factors: dict[str, float] = None  # factor name -> contribution
    
    def __post_init__(self):
        if self.factors is None:
            self.factors = {}


class QualityClass:
    """Quality classification constants."""
    AUTHORITATIVE = "AUTHORITATIVE"  # Verified, high-trust source, consistently correct
    HEALTHY = "HEALTHY"              # Good usage, good success, no issues
    WATCH = "WATCH"                  # Minor issues, needs monitoring
    STALE = "STALE"                  # Unused for long period, may be obsolete
    CONFLICTED = "CONFLICTED"        # Has known conflicts
    SUSPENDED = "SUSPENDED"          # Explicitly suspended
    ARCHIVE_CANDIDATE = "ARCHIVE_CANDIDATE"  # Should be archived


class QualityScorer:
    """Scores knowledge items for quality and classifies them."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.usage_analyzer = UsageAnalyzer(core)
        self._usage_stats = self.usage_analyzer.collect_usage_stats()
    
    def score_all(self) -> dict[str, QualityScore]:
        """Score all knowledge items."""
        scores = {}
        
        # Score mappings
        for m in self.core.semantic_mapper.all_mappings():
            scores[f"mapping:{m.mapping_id}"] = self._score_mapping(m)
        
        # Score patterns
        for p in self.core.semantic_mapper.all_patterns():
            scores[f"pattern:{p.pattern_id}"] = self._score_pattern(p)
        
        # Score clusters
        for c in self.core.semantic_mapper.all_clusters():
            scores[f"cluster:{c.cluster_id}"] = self._score_cluster(c)
        
        # Score option semantics
        for s in self.core.semantic_mapper._option_semantics.values():
            scores[f"option_semantic:{s.semantic_id}"] = self._score_option_semantic(s)
        
        # Score facts
        fact_store = self.core.fact_store
        fact_store.load()
        for fact in fact_store.all_facts().values():
            scores[f"fact:{fact.key}"] = self._score_fact(fact)
        
        # Score entities
        for e in self.core.entity_registry.all_entities():
            scores[f"entity:{e.id}"] = self._score_entity(e)
        
        # Score candidates
        for c in self.core.learning_pipeline.get_all_candidates():
            scores[f"candidate:{c.mapping_id}"] = self._score_candidate(c)
        
        return scores
    
    def _score_mapping(self, mapping: SemanticMapping) -> QualityScore:
        """Score a semantic mapping."""
        factors = {}
        
        # Source trust (0-1)
        source_trust = {
            "builtin": 1.0,
            "migrated": 0.9,
            "verified_knowledge": 0.85,
            "learned": 0.7,
            "user": 0.8,
        }.get(mapping.source, 0.5)
        factors["source_trust"] = source_trust * 0.25
        
        # Usage factor (0-1)
        usage_key = f"mapping:{mapping.mapping_id}"
        usage = self._usage_stats.get(usage_key)
        if usage:
            usage_factor = min(1.0, usage.usage_count / 20.0) * 0.2
            success_factor = usage.success_rate() * 0.2
        else:
            usage_factor = 0.0
            success_factor = 0.5 * 0.2  # Neutral
        factors["usage"] = usage_factor
        factors["success_rate"] = success_factor
        
        # Recency factor (0-1)
        recency = self._compute_recency_factor(mapping.last_used, mapping.created_at)
        factors["recency"] = recency * 0.15
        
        # Confidence factor
        factors["confidence"] = mapping.confidence * 0.15
        
        # Status factor
        status_factor = {
            "authoritative": 1.0,
            "candidate": 0.5,
            "suspended": 0.1,
        }.get(mapping.status, 0.0)
        factors["status"] = status_factor * 0.05
        
        # Contradiction penalty
        contradiction_penalty = 0.0
        if hasattr(mapping, 'contradiction_count') and mapping.contradiction_count > 0:
            contradiction_penalty = min(0.5, mapping.contradiction_count * 0.1)
        factors["contradiction_penalty"] = -contradiction_penalty
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        quality_class = self._classify_from_score(score, mapping.status, contradiction_penalty > 0)
        
        return QualityScore(
            item_id=mapping.mapping_id,
            item_type="mapping",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_pattern(self, pattern: QuestionPattern) -> QualityScore:
        """Score a question pattern."""
        factors = {}
        
        # Source trust
        source_trust = {
            "builtin": 1.0,
            "learned": 0.7,
            "migrated": 0.8,
            "user": 0.85,
        }.get(pattern.source, 0.5)
        factors["source_trust"] = source_trust * 0.2
        
        # Usage
        usage_key = f"pattern:{pattern.pattern_id}"
        usage = self._usage_stats.get(usage_key)
        if usage:
            usage_factor = min(1.0, usage.usage_count / 20.0) * 0.25
            success_factor = usage.success_rate() * 0.25
        else:
            usage_factor = 0.0
            success_factor = 0.5 * 0.25
        factors["usage"] = usage_factor
        factors["success_rate"] = success_factor
        
        # Recency
        recency = self._compute_recency_factor(pattern.last_used, pattern.created_at)
        factors["recency"] = recency * 0.15
        
        # Confidence
        factors["confidence"] = pattern.confidence * 0.15
        
        # Generalization bonus (parameterized patterns are more valuable)
        generalization_bonus = 0.1 if pattern.entity_slot else 0.0
        factors["generalization"] = generalization_bonus
        
        # Contradiction penalty
        contradiction_penalty = 0.0
        if pattern.contradiction_count > 0:
            contradiction_penalty = min(0.5, pattern.contradiction_count * 0.1)
        factors["contradiction_penalty"] = -contradiction_penalty
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        quality_class = self._classify_from_score(score, pattern.status, contradiction_penalty > 0)
        
        return QualityScore(
            item_id=pattern.pattern_id,
            item_type="pattern",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_cluster(self, cluster: SemanticCluster) -> QualityScore:
        """Score a semantic cluster."""
        factors = {}
        
        # Usage
        usage_factor = min(1.0, cluster.usage_count / 50.0) * 0.3
        success_factor = (cluster.success_count / max(1, cluster.usage_count)) * 0.3
        factors["usage"] = usage_factor
        factors["success_rate"] = success_factor
        
        # Member count (more members = more robust)
        member_factor = min(1.0, len(cluster.member_pattern_ids) / 10.0) * 0.2
        factors["member_count"] = member_factor
        
        # Recency
        recency = self._compute_recency_factor(cluster.promoted_at, cluster.created_at)
        factors["recency"] = recency * 0.1
        
        # Contradiction penalty
        contradiction_penalty = 0.0
        if cluster.contradiction_count > 0:
            contradiction_penalty = min(0.5, cluster.contradiction_count * 0.1)
        factors["contradiction_penalty"] = -contradiction_penalty
        
        # Status
        status_factor = {
            "authoritative": 1.0,
            "candidate": 0.5,
            "suspended": 0.1,
        }.get(cluster.status, 0.0)
        factors["status"] = status_factor * 0.1
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        quality_class = self._classify_from_score(score, cluster.status, contradiction_penalty > 0)
        
        return QualityScore(
            item_id=cluster.cluster_id,
            item_type="cluster",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_option_semantic(self, semantic: OptionSemantic) -> QualityScore:
        """Score an option semantic."""
        factors = {}
        
        # Usage
        usage_factor = min(1.0, semantic.usage_count / 20.0) * 0.3
        success_factor = (semantic.success_count / max(1, semantic.usage_count)) * 0.3
        factors["usage"] = usage_factor
        factors["success_rate"] = success_factor
        
        # Confidence
        factors["confidence"] = semantic.confidence * 0.3
        
        # Status
        status_factor = {
            "authoritative": 1.0,
            "candidate": 0.5,
        }.get(semantic.status, 0.0)
        factors["status"] = status_factor * 0.1
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        quality_class = self._classify_from_score(score, semantic.status, False)
        
        return QualityScore(
            item_id=semantic.semantic_id,
            item_type="option_semantic",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_fact(self, fact: Fact) -> QualityScore:
        """Score a canonical fact."""
        factors = {}
        
        # Source trust (highest factor for facts)
        source_priority = {
            FactSource.USER: 1.0,
            FactSource.VERIFIED_PROFILE: 0.95,
            FactSource.VERIFIED_KNOWLEDGE: 0.9,
            FactSource.DETERMINISTIC_DERIVATION: 0.7,
            FactSource.LLM_INFERENCE: 0.4,
            FactSource.UNKNOWN: 0.1,
        }.get(fact.provenance.source, 0.1)
        factors["source_trust"] = source_priority * 0.4
        
        # Provenance confidence
        factors["provenance_confidence"] = fact.provenance.confidence * 0.2
        
        # Version (higher version = more updates = potentially more accurate)
        version_factor = min(1.0, fact.version / 5.0) * 0.1
        factors["version"] = version_factor
        
        # Recency
        recency = self._compute_recency_factor(
            fact.provenance.updated_at, fact.provenance.created_at
        )
        factors["recency"] = recency * 0.15
        
        # Verified
        verified_bonus = 0.15 if fact.provenance.verified_at else 0.0
        factors["verified"] = verified_bonus
        
        # Editable penalty (user-editable facts are less authoritative)
        editable_penalty = -0.1 if fact.provenance.editable else 0.0
        factors["editable_penalty"] = editable_penalty
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        # Facts from verified sources are always at least HEALTHY
        if fact.provenance.source in (FactSource.USER, FactSource.VERIFIED_PROFILE, FactSource.VERIFIED_KNOWLEDGE):
            quality_class = QualityClass.AUTHORITATIVE if score > 0.7 else QualityClass.HEALTHY
        else:
            quality_class = self._classify_from_score(score, "active", False)
        
        return QualityScore(
            item_id=fact.key,
            item_type="fact",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_entity(self, entity: CanonicalEntity) -> QualityScore:
        """Score a canonical entity."""
        factors = {}
        
        # Alias count (more aliases = more robust)
        alias_factor = min(1.0, len(entity.aliases) / 10.0) * 0.3
        factors["alias_count"] = alias_factor
        
        # Alias confidence
        if entity.aliases:
            avg_alias_conf = sum(a.confidence for a in entity.aliases) / len(entity.aliases)
            factors["alias_confidence"] = avg_alias_conf * 0.2
        else:
            factors["alias_confidence"] = 0.0
        
        # Source
        source_trust = {
            "default": 1.0,
            "manual": 0.9,
            "learned": 0.7,
        }.get(entity.source, 0.5)
        factors["source_trust"] = source_trust * 0.2
        
        # Status
        status_factor = {
            "active": 1.0,
            "deprecated": 0.2,
            "merged": 0.1,
        }.get(entity.status, 0.5)
        factors["status"] = status_factor * 0.3
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        quality_class = self._classify_from_score(score, entity.status, False)
        
        return QualityScore(
            item_id=entity.id,
            item_type="entity",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _score_candidate(self, candidate: CandidateMapping) -> QualityScore:
        """Score a learning candidate."""
        factors = {}
        
        # Validation count
        validation_factor = min(1.0, candidate.validation_count / 5.0) * 0.3
        factors["validations"] = validation_factor
        
        # Confidence
        factors["confidence"] = candidate.confidence * 0.3
        
        # Source trust
        source_trust = {
            "BUILTIN": 1.0,
            "DETERMINISTIC": 0.95,
            "VERIFIED_KNOWLEDGE": 0.9,
            "LLM": 0.7,
            "USER": 0.8,
            "MIGRATED": 0.75,
        }.get(candidate.source, 0.5)
        factors["source_trust"] = source_trust * 0.2
        
        # Contradiction penalty
        contradiction_penalty = 0.0
        if candidate.contradiction_count > 0:
            contradiction_penalty = min(0.5, candidate.contradiction_count * 0.15)
        factors["contradiction_penalty"] = -contradiction_penalty
        
        # Staleness penalty
        staleness_penalty = 0.0
        if candidate.is_stale(30):
            staleness_penalty = -0.2
        factors["staleness_penalty"] = staleness_penalty
        
        score = sum(factors.values())
        score = max(0.0, min(1.0, score))
        
        if candidate.status == "suspended":
            quality_class = QualityClass.SUSPENDED
        elif candidate.contradiction_count > 2:
            quality_class = QualityClass.CONFLICTED
        elif candidate.is_stale(30) or candidate.validation_count == 0:
            quality_class = QualityClass.STALE
        elif score > 0.7:
            quality_class = QualityClass.HEALTHY
        else:
            quality_class = QualityClass.WATCH
        
        return QualityScore(
            item_id=candidate.mapping_id,
            item_type="candidate",
            score=score,
            quality_class=quality_class,
            factors=factors,
        )
    
    def _compute_recency_factor(self, last_used: str, created_at: str) -> float:
        """Compute recency factor (0-1)."""
        if not last_used:
            last_used = created_at
        if not last_used:
            return 0.5
        
        try:
            last = datetime.fromisoformat(last_used.replace('Z', '+00:00'))
            days_ago = (datetime.utcnow() - last).days
            
            if days_ago <= 1:
                return 1.0
            elif days_ago <= 7:
                return 0.9
            elif days_ago <= 30:
                return 0.7
            elif days_ago <= 90:
                return 0.5
            elif days_ago <= 180:
                return 0.3
            else:
                return 0.1
        except Exception:
            return 0.5
    
    def _classify_from_score(self, score: float, status: str, has_conflicts: bool) -> str:
        """Classify quality from score and status."""
        if status == "suspended":
            return QualityClass.SUSPENDED
        
        if has_conflicts:
            return QualityClass.CONFLICTED
        
        if score >= 0.8:
            return QualityClass.AUTHORITATIVE
        elif score >= 0.6:
            return QualityClass.HEALTHY
        elif score >= 0.4:
            return QualityClass.WATCH
        elif score >= 0.2:
            return QualityClass.STALE
        else:
            return QualityClass.ARCHIVE_CANDIDATE
    
    def get_quality_distribution(self) -> dict[str, int]:
        """Get count of items by quality class."""
        scores = self.score_all()
        distribution = {
            QualityClass.AUTHORITATIVE: 0,
            QualityClass.HEALTHY: 0,
            QualityClass.WATCH: 0,
            QualityClass.STALE: 0,
            QualityClass.CONFLICTED: 0,
            QualityClass.SUSPENDED: 0,
            QualityClass.ARCHIVE_CANDIDATE: 0,
        }
        
        for score in scores.values():
            distribution[score.quality_class] += 1
        
        return distribution
    
    def get_items_by_class(self, quality_class: str) -> list[QualityScore]:
        """Get all items of a specific quality class."""
        scores = self.score_all()
        return [s for s in scores.values() if s.quality_class == quality_class]


def create_quality_scorer(core: KnowledgeCore) -> QualityScorer:
    """Create a quality scorer."""
    return QualityScorer(core)