from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.analytics.inventory import KnowledgeInventory, create_knowledge_inventory
from apps.knowledge.analytics.deduplication import DuplicateDetector, DuplicateGroup
from apps.knowledge.analytics.conflicts import ConflictDetector, ConflictRecord
from apps.knowledge.analytics.legacy import LegacyAnalyzer
from apps.knowledge.analytics.usage import UsageAnalyzer, KnowledgeTemperature
from apps.knowledge.analytics.quality import QualityScorer, QualityClass
from apps.knowledge.analytics.orphans import OrphanDetector, OrphanRecord
from apps.knowledge.analytics.indexes import IndexHealthChecker, IndexHealthReport
from apps.knowledge.core import KnowledgeCore


@dataclass
class HealthMetrics:
    """Computed health metrics."""
    deterministic_resolution_rate: float = 0.0
    llm_fallback_rate: float = 0.0
    unresolved_rate: float = 0.0
    duplicate_ratio: float = 0.0
    stale_ratio: float = 0.0
    conflict_ratio: float = 0.0
    knowledge_entries_per_100_resolutions: float = 0.0
    cache_hit_rate: float = 0.0
    avg_latency_ms: float = 0.0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "deterministic_resolution_rate": round(self.deterministic_resolution_rate, 1),
            "llm_fallback_rate": round(self.llm_fallback_rate, 1),
            "unresolved_rate": round(self.unresolved_rate, 1),
            "duplicate_ratio": round(self.duplicate_ratio, 3),
            "stale_ratio": round(self.stale_ratio, 3),
            "conflict_ratio": round(self.conflict_ratio, 3),
            "knowledge_entries_per_100_resolutions": round(self.knowledge_entries_per_100_resolutions, 1),
            "cache_hit_rate": round(self.cache_hit_rate, 1),
            "avg_latency_ms": round(self.avg_latency_ms, 1),
        }


@dataclass
class PotentialAction:
    """A recommended curation action."""
    action_type: str  # merge, archive, review, cleanup, promote, demote
    description: str
    affected_ids: list[str]
    priority: str  # high, medium, low
    estimated_impact: str
    auto_allowed: bool  # whether this can be done automatically in SAFE_CLEANUP
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "action_type": self.action_type,
            "description": self.description,
            "affected_ids": self.affected_ids,
            "priority": self.priority,
            "estimated_impact": self.estimated_impact,
            "auto_allowed": self.auto_allowed,
        }


@dataclass
class KnowledgeHealthReport:
    """Complete knowledge health report."""
    timestamp: str
    schema_version: str
    knowledge_version: str
    
    # Counts
    counts: dict[str, Any]
    
    # Health metrics
    metrics: HealthMetrics
    
    # Issues found
    duplicate_groups: list[DuplicateGroup] = field(default_factory=list)
    conflicts: list[ConflictRecord] = field(default_factory=list)
    legacy_classifications: dict[str, int] = field(default_factory=dict)
    orphans: list[OrphanRecord] = field(default_factory=list)
    index_health: IndexHealthReport | None = None
    
    # Quality breakdown
    quality_distribution: dict[str, int] = field(default_factory=dict)
    
    # Temperature breakdown
    temperature_distribution: dict[str, int] = field(default_factory=dict)
    
    # Recommendations
    recommendations: list[PotentialAction] = field(default_factory=list)
    
    # Overall health classification
    overall_health: str = "HEALTHY"  # HEALTHY, WATCH, DEGRADED, CORRUPTED
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "schema_version": self.schema_version,
            "knowledge_version": self.knowledge_version,
            "counts": self.counts,
            "metrics": self.metrics.to_dict(),
            "duplicate_groups": [g.to_dict() for g in self.duplicate_groups],
            "conflicts": [c.to_dict() for c in self.conflicts],
            "legacy_classifications": self.legacy_classifications,
            "orphans": [o.to_dict() for o in self.orphans],
            "index_health": self.index_health.to_dict() if self.index_health else None,
            "quality_distribution": self.quality_distribution,
            "temperature_distribution": self.temperature_distribution,
            "recommendations": [r.to_dict() for r in self.recommendations],
            "overall_health": self.overall_health,
        }
    
    def to_text(self) -> str:
        """Generate human-readable report."""
        lines = [
            "KNOWLEDGE HEALTH",
            "================",
            "",
            f"Timestamp: {self.timestamp}",
            f"Schema Version: {self.schema_version}",
            f"Knowledge Version: {self.knowledge_version}",
            f"Overall Health: {self.overall_health}",
            "",
            "COUNTS",
            "------",
        ]
        
        counts = self.counts
        for key in ["facts", "rules", "mappings", "patterns", "clusters", "aliases", 
                    "option_semantics", "rule_candidates", "entity_candidates", 
                    "fact_requirements", "legacy_qa", "form_patterns", "workflow_patterns"]:
            if key in counts:
                lines.append(f"  {key.replace('_', ' ').title():<25} {counts[key]}")
        
        lines.extend(["", "METRICS", "-------"])
        metrics = self.metrics.to_dict()
        for key, value in metrics.items():
            lines.append(f"  {key.replace('_', ' ').title():<35} {value}")
        
        lines.extend(["", "ISSUES FOUND", "------------"])
        
        if self.duplicate_groups:
            lines.append(f"  Duplicate Groups: {len(self.duplicate_groups)}")
            for g in self.duplicate_groups[:5]:
                lines.append(f"    - {g.group_type}: {len(g.members)} items (IDs: {', '.join(g.members[:3])}{'...' if len(g.members) > 3 else ''})")
            if len(self.duplicate_groups) > 5:
                lines.append(f"    ... and {len(self.duplicate_groups) - 5} more")
        else:
            lines.append("  Duplicate Groups: 0")
        
        if self.conflicts:
            lines.append(f"  Conflicts: {len(self.conflicts)}")
            for c in self.conflicts[:5]:
                lines.append(f"    - {c.conflict_type}: {c.description}")
            if len(self.conflicts) > 5:
                lines.append(f"    ... and {len(self.conflicts) - 5} more")
        else:
            lines.append("  Conflicts: 0")
        
        if self.orphans:
            lines.append(f"  Orphan References: {len(self.orphans)}")
        else:
            lines.append("  Orphan References: 0")
        
        if self.index_health:
            lines.append(f"  Index Issues: {len(self.index_health.missing_entries) + len(self.index_health.stale_entries) + len(self.index_health.duplicate_entries) + len(self.index_health.orphaned_entries)}")
        
        if self.legacy_classifications:
            lines.append("")
            lines.append("  LEGACY KNOWLEDGE CLASSIFICATION")
            for k, v in self.legacy_classifications.items():
                lines.append(f"    {k}: {v}")
        
        if self.recommendations:
            lines.extend(["", "POTENTIAL ACTIONS", "-----------------"])
            for r in self.recommendations[:10]:
                auto = " [AUTO]" if r.auto_allowed else " [MANUAL]"
                lines.append(f"  {r.action_type.upper()}{auto}: {r.description} (priority: {r.priority}, impact: {r.estimated_impact})")
        
        return "\n".join(lines)


class HealthReportGenerator:
    """Generates comprehensive knowledge health reports."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.inventory = None
    
    def generate(self) -> KnowledgeHealthReport:
        """Generate complete health report."""
        import time
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        # Build inventory
        self.inventory = create_knowledge_inventory(self.core)
        
        # Initialize analyzers
        duplicate_detector = DuplicateDetector(self.core)
        conflict_detector = ConflictDetector(self.core)
        legacy_analyzer = LegacyAnalyzer(self.core)
        usage_analyzer = UsageAnalyzer(self.core)
        quality_scorer = QualityScorer(self.core)
        orphan_detector = OrphanDetector(self.core)
        index_checker = IndexHealthChecker(self.core)
        
        # Run analyses
        duplicate_groups = duplicate_detector.find_all_duplicates()
        conflicts = conflict_detector.find_all_conflicts()
        legacy_classifications = legacy_analyzer.classify_all()
        orphans = orphan_detector.find_all_orphans()
        index_health = index_checker.check_index_health()
        
        # Quality and temperature distributions
        quality_distribution = quality_scorer.get_quality_distribution()
        temperature_distribution = usage_analyzer.get_temperature_distribution()
        
        # Compute metrics
        metrics = self._compute_metrics(
            duplicate_groups, conflicts, orphans, index_health, temperature_distribution
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            duplicate_groups, conflicts, legacy_classifications, orphans, 
            index_health, quality_distribution, temperature_distribution
        )
        
        # Determine overall health
        overall_health = self._determine_overall_health(
            metrics, len(conflicts), len(duplicate_groups), len(orphans)
        )
        
        return KnowledgeHealthReport(
            timestamp=timestamp,
            schema_version=self.inventory.schema_version,
            knowledge_version=self.inventory.knowledge_version,
            counts=self.inventory.counts.to_dict(),
            metrics=metrics,
            duplicate_groups=duplicate_groups,
            conflicts=conflicts,
            legacy_classifications=legacy_classifications,
            orphans=orphans,
            index_health=index_health,
            quality_distribution=quality_distribution,
            temperature_distribution=temperature_distribution,
            recommendations=recommendations,
            overall_health=overall_health,
        )
    
    def _compute_metrics(
        self,
        duplicate_groups: list[DuplicateGroup],
        conflicts: list[ConflictRecord],
        orphans: list[OrphanRecord],
        index_health: IndexHealthReport,
        temperature_distribution: dict[str, int],
    ) -> HealthMetrics:
        """Compute health metrics from analysis results."""
        counts = self.inventory.counts
        total_entries = sum([
            counts.facts, counts.rules, counts.mappings, counts.patterns,
            counts.clusters, counts.aliases, counts.option_semantics,
            counts.rule_candidates, counts.entity_candidates, counts.fact_requirements,
            counts.legacy_qa,
        ])
        
        # Get resolution stats
        resolution_stats = self.core.resolution_index.get_stats()
        total_resolutions = resolution_stats.get("total_resolutions", 1)
        
        metrics = HealthMetrics()
        
        # Resolution rates
        runtime_cache_rate = resolution_stats.get("runtime_cache_hit_rate", 0)
        exact_index_rate = resolution_stats.get("exact_index_hit_rate", 0)
        normalized_index_rate = resolution_stats.get("normalized_index_hit_rate", 0)
        pattern_rate = resolution_stats.get("question_pattern_hit_rate", 0)
        derived_success_rate = resolution_stats.get("derived_rule_success_rate", 0)
        
        deterministic_rate = (
            runtime_cache_rate + exact_index_rate + normalized_index_rate + 
            pattern_rate + derived_success_rate
        ) * 100
        metrics.deterministic_resolution_rate = min(100.0, deterministic_rate)
        
        metrics.llm_fallback_rate = resolution_stats.get("llm_fallback_rate", 0) * 100
        metrics.unresolved_rate = resolution_stats.get("unresolved_rate", 0) * 100
        metrics.cache_hit_rate = (runtime_cache_rate + exact_index_rate) * 100
        metrics.avg_latency_ms = resolution_stats.get("avg_latency_ms", 0)
        
        # Duplicate ratio
        duplicate_items = sum(len(g.members) - 1 for g in duplicate_groups)
        metrics.duplicate_ratio = duplicate_items / max(1, total_entries)
        
        # Stale ratio (candidates + cold knowledge)
        stale_items = counts.rule_candidates + counts.entity_candidates + counts.fact_requirements
        cold_knowledge = sum(1 for v in temperature_distribution.values() if v == "COLD")
        stale_items += cold_knowledge
        metrics.stale_ratio = stale_items / max(1, total_entries)
        
        # Conflict ratio
        metrics.conflict_ratio = len(conflicts) / max(1, total_entries)
        
        # Knowledge entries per 100 resolutions
        metrics.knowledge_entries_per_100_resolutions = (total_entries / max(1, total_resolutions)) * 100
        
        return metrics
    
    def _generate_recommendations(
        self,
        duplicate_groups: list[DuplicateGroup],
        conflicts: list[ConflictRecord],
        legacy_classifications: dict[str, int],
        orphans: list[OrphanRecord],
        index_health: IndexHealthReport,
        quality_distribution: dict[str, int],
        temperature_distribution: dict[str, int],
    ) -> list[PotentialAction]:
        """Generate curation recommendations."""
        recommendations = []
        
        # Duplicate recommendations
        for group in duplicate_groups:
            if group.group_type in ("mapping", "alias", "pattern", "option_semantic"):
                recommendations.append(PotentialAction(
                    action_type="merge",
                    description=f"Merge {len(group.members)} duplicate {group.group_type}s",
                    affected_ids=group.members,
                    priority="high" if len(group.members) > 2 else "medium",
                    estimated_impact=f"Reduces {group.group_type} count by {len(group.members) - 1}",
                    auto_allowed=True,  # Exact duplicates can be auto-merged
                ))
        
        # Conflict recommendations
        for conflict in conflicts:
            recommendations.append(PotentialAction(
                action_type="review",
                description=f"Resolve {conflict.conflict_type}: {conflict.description}",
                affected_ids=conflict.involved_ids,
                priority="high",
                estimated_impact="Prevents incorrect resolutions",
                auto_allowed=False,  # Conflicts require human review
            ))
        
        # Legacy recommendations
        redundant_legacy = legacy_classifications.get("REDUNDANT", 0)
        migratable_legacy = legacy_classifications.get("MIGRATABLE", 0)
        if redundant_legacy > 0:
            recommendations.append(PotentialAction(
                action_type="archive",
                description=f"Archive {redundant_legacy} redundant legacy QA entries",
                affected_ids=[],
                priority="medium",
                estimated_impact=f"Reduces legacy store by {redundant_legacy}",
                auto_allowed=True,
            ))
        if migratable_legacy > 0:
            recommendations.append(PotentialAction(
                action_type="migrate",
                description=f"Migrate {migratable_legacy} legacy entries to semantic mappings",
                affected_ids=[],
                priority="medium",
                estimated_impact="Improves deterministic resolution coverage",
                auto_allowed=False,  # Migration needs validation
            ))
        
        # Orphan recommendations
        if orphans:
            recommendations.append(PotentialAction(
                action_type="cleanup",
                description=f"Fix or remove {len(orphans)} orphaned references",
                affected_ids=[o.referencing_id for o in orphans],
                priority="high",
                estimated_impact="Restores reference integrity",
                auto_allowed=False,
            ))
        
        # Index repair
        index_issues = (
            len(index_health.missing_entries) + len(index_health.stale_entries) + 
            len(index_health.duplicate_entries) + len(index_health.orphaned_entries)
        )
        if index_issues > 0:
            recommendations.append(PotentialAction(
                action_type="rebuild_index",
                description=f"Rebuild indexes to fix {index_issues} index issues",
                affected_ids=[],
                priority="high",
                estimated_impact="Restores fast-path resolution accuracy",
                auto_allowed=True,
            ))
        
        # Stale candidates
        stale_candidates = temperature_distribution.get("COLD", 0)
        if stale_candidates > 10:
            recommendations.append(PotentialAction(
                action_type="cleanup",
                description=f"Clean up {stale_candidates} cold/stale candidates",
                affected_ids=[],
                priority="medium",
                estimated_impact="Reduces candidate noise",
                auto_allowed=True,
            ))
        
        # Quality issues
        watch_count = quality_distribution.get("WATCH", 0)
        conflicted_count = quality_distribution.get("CONFLICTED", 0)
        if watch_count > 0 or conflicted_count > 0:
            recommendations.append(PotentialAction(
                action_type="review",
                description=f"Review {watch_count} WATCH and {conflicted_count} CONFLICTED quality items",
                affected_ids=[],
                priority="medium",
                estimated_impact="Improves knowledge reliability",
                auto_allowed=False,
            ))
        
        return recommendations
    
    def _determine_overall_health(
        self,
        metrics: HealthMetrics,
        conflict_count: int,
        duplicate_count: int,
        orphan_count: int,
    ) -> str:
        """Determine overall health classification."""
        # CORRUPTED: High conflict rate or many orphans
        if metrics.conflict_ratio > 0.05 or orphan_count > 10:
            return "CORRUPTED"
        
        # DEGRADED: High duplicate rate, high stale ratio, or low deterministic rate
        if (metrics.duplicate_ratio > 0.1 or 
            metrics.stale_ratio > 0.3 or 
            metrics.deterministic_resolution_rate < 80):
            return "DEGRADED"
        
        # WATCH: Some issues but not critical
        if (metrics.duplicate_ratio > 0.05 or 
            metrics.stale_ratio > 0.15 or 
            conflict_count > 0 or 
            duplicate_count > 5 or
            metrics.deterministic_resolution_rate < 90):
            return "WATCH"
        
        return "HEALTHY"


def create_health_report(core: KnowledgeCore) -> KnowledgeHealthReport:
    """Create a health report from the knowledge core."""
    generator = HealthReportGenerator(core)
    return generator.generate()