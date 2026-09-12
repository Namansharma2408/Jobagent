from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.analytics.inventory import KnowledgeInventory, create_knowledge_inventory
from apps.knowledge.analytics.usage import UsageAnalyzer, create_usage_analyzer
from apps.knowledge.analytics.snapshots import SnapshotManager, create_snapshot_manager


@dataclass
class DriftMetrics:
    """Metrics for knowledge drift detection."""
    period_start: str
    period_end: str
    
    # New items
    new_concepts: int = 0
    new_entities: int = 0
    new_aliases: int = 0
    new_mappings: int = 0
    new_patterns: int = 0
    new_clusters: int = 0
    
    # Conflicts
    new_conflicts: int = 0
    resolved_conflicts: int = 0
    
    # Failures
    new_failures: int = 0
    unresolved_rate_change: float = 0.0
    
    # Quality
    quality_score_change: float = 0.0
    duplicate_ratio_change: float = 0.0
    
    # Resolution distribution
    deterministic_rate_change: float = 0.0
    llm_rate_change: float = 0.0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "period_start": self.period_start,
            "period_end": self.period_end,
            "new_concepts": self.new_concepts,
            "new_entities": self.new_entities,
            "new_aliases": self.new_aliases,
            "new_mappings": self.new_mappings,
            "new_patterns": self.new_patterns,
            "new_clusters": self.new_clusters,
            "new_conflicts": self.new_conflicts,
            "resolved_conflicts": self.resolved_conflicts,
            "new_failures": self.new_failures,
            "unresolved_rate_change": self.unresolved_rate_change,
            "quality_score_change": self.quality_score_change,
            "duplicate_ratio_change": self.duplicate_ratio_change,
            "deterministic_rate_change": self.deterministic_rate_change,
            "llm_rate_change": self.llm_rate_change,
        }


@dataclass
class ResolutionDistribution:
    """Resolution path distribution analysis."""
    total_resolutions: int = 0
    distribution: dict[str, int] = field(default_factory=dict)  # source -> count
    percentages: dict[str, float] = field(default_factory=dict)
    trend: dict[str, list[float]] = field(default_factory=dict)  # source -> [rates over time]
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "total_resolutions": self.total_resolutions,
            "distribution": self.distribution,
            "percentages": self.percentages,
            "trend": self.trend,
        }


class DriftAnalyzer:
    """Analyzes knowledge drift over time."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.snapshot_manager = SnapshotManager(core)
        self.usage_analyzer = UsageAnalyzer(core)
    
    def analyze_drift(self, period_days: int = 7) -> DriftMetrics:
        """Analyze drift over the specified period."""
        # Get current state
        current_inventory = create_knowledge_inventory(self.core)
        current_stats = self.core.resolution_index.get_stats()
        
        # Try to find a snapshot from period_days ago
        snapshots = self.snapshot_manager.list_snapshots()
        if not snapshots:
            # Create baseline snapshot
            self.snapshot_manager.create_snapshot(tags=["baseline"])
            return DriftMetrics(
                period_start=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                period_end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
        
        # Find snapshot closest to period_days ago
        target_time = time.time() - (period_days * 86400)
        baseline_snapshot = None
        min_diff = float('inf')
        
        for snap in snapshots:
            try:
                snap_time = time.mktime(time.strptime(snap["timestamp"], "%Y-%m-%dT%H:%M:%SZ"))
                diff = abs(snap_time - target_time)
                if diff < min_diff:
                    min_diff = diff
                    baseline_snapshot = snap
            except Exception:
                continue
        
        if not baseline_snapshot:
            # Use oldest snapshot
            baseline_snapshot = min(snapshots, key=lambda s: s["timestamp"])
        
        # Load baseline
        baseline = self.snapshot_manager.load_snapshot(baseline_snapshot["snapshot_id"])
        if not baseline:
            return DriftMetrics(
                period_start=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                period_end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
        
        # Compare inventories
        metrics = DriftMetrics(
            period_start=baseline.timestamp,
            period_end=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        
        # Get baseline inventory counts
        baseline_counts = baseline.inventory.counts if hasattr(baseline.inventory, 'counts') else baseline.inventory.get('counts', {})
        
        # Count new items
        metrics.new_mappings = current_inventory.counts.mappings - baseline_counts.get('mappings', 0)
        metrics.new_patterns = current_inventory.counts.patterns - baseline_counts.get('patterns', 0)
        metrics.new_clusters = current_inventory.counts.clusters - baseline_counts.get('clusters', 0)
        metrics.new_entities = current_inventory.counts.aliases - baseline_counts.get('aliases', 0)  # approx
        
        # Resolution distribution changes
        current_det_rate = current_stats.get("runtime_cache_hit_rate", 0) + \
                          current_stats.get("exact_index_hit_rate", 0) + \
                          current_stats.get("normalized_index_hit_rate", 0) + \
                          current_stats.get("question_pattern_hit_rate", 0) + \
                          current_stats.get("derived_rule_success_rate", 0)
        
        # We'd need historical resolution stats for accurate trend
        # For now, use snapshot inventory counts as proxy
        
        return metrics
    
    def get_resolution_distribution(self) -> ResolutionDistribution:
        """Get current resolution path distribution."""
        stats = self.core.resolution_index.get_stats()
        
        dist = ResolutionDistribution()
        dist.total_resolutions = stats.get("total_resolutions", 0)
        
        if dist.total_resolutions > 0:
            dist.distribution = {
                "runtime_cache": int(stats.get("runtime_cache_hit_rate", 0) * dist.total_resolutions),
                "exact_index": int(stats.get("exact_index_hit_rate", 0) * dist.total_resolutions),
                "normalized_index": int(stats.get("normalized_index_hit_rate", 0) * dist.total_resolutions),
                "intent_entity_index": int(stats.get("intent_entity_index_hit_rate", 0) * dist.total_resolutions),
                "category_index": int(stats.get("category_index_hit_rate", 0) * dist.total_resolutions),
                "field_kind_index": int(stats.get("field_kind_index_hit_rate", 0) * dist.total_resolutions),
                "question_pattern": int(stats.get("question_pattern_hit_rate", 0) * dist.total_resolutions),
                "derived_rule": stats.get("derived_rule_success", 0) + stats.get("derived_rule_failure", 0),
                "llm_fallback": stats.get("llm_fallbacks", 0),
                "unresolved": stats.get("unresolved", 0),
            }
            
            for source, count in dist.distribution.items():
                dist.percentages[source] = (count / dist.total_resolutions) * 100
        
        return dist
    
    def track_resolution_trend(self, snapshot_count: int = 10) -> dict[str, list[float]]:
        """Track resolution distribution trend over recent snapshots."""
        snapshots = self.snapshot_manager.list_snapshots()
        snapshots.sort(key=lambda s: s["timestamp"])
        recent = snapshots[-snapshot_count:]
        
        trend = {}
        for snap in recent:
            # We'd need to store resolution stats in snapshots for this
            # For now, return empty trend
            pass
        
        return trend
    
    def check_drift_alerts(self, period_days: int = 7) -> list[dict[str, Any]]:
        """Check for drift alerts."""
        alerts = []
        metrics = self.analyze_drift(period_days)
        
        # Conflict rate increase
        if metrics.new_conflicts > 5:
            alerts.append({
                "type": "conflict_rate_increase",
                "severity": "high" if metrics.new_conflicts > 10 else "medium",
                "message": f"{metrics.new_conflicts} new conflicts detected in {period_days} days",
                "metric": "new_conflicts",
                "value": metrics.new_conflicts,
            })
        
        # Duplicate rate increase
        if metrics.duplicate_ratio_change > 0.05:
            alerts.append({
                "type": "duplicate_rate_increase",
                "severity": "medium",
                "message": f"Duplicate ratio increased by {metrics.duplicate_ratio_change:.1%}",
                "metric": "duplicate_ratio_change",
                "value": metrics.duplicate_ratio_change,
            })
        
        # Unresolved rate increase
        if metrics.unresolved_rate_change > 0.02:
            alerts.append({
                "type": "unresolved_rate_increase",
                "severity": "high" if metrics.unresolved_rate_change > 0.05 else "medium",
                "message": f"Unresolved rate increased by {metrics.unresolved_rate_change:.1%}",
                "metric": "unresolved_rate_change",
                "value": metrics.unresolved_rate_change,
            })
        
        # LLM fallback increase
        if metrics.llm_rate_change > 0.03:
            alerts.append({
                "type": "llm_fallback_increase",
                "severity": "medium",
                "message": f"LLM fallback rate increased by {metrics.llm_rate_change:.1%}",
                "metric": "llm_rate_change",
                "value": metrics.llm_rate_change,
            })
        
        # Quality decrease
        if metrics.quality_score_change < -0.1:
            alerts.append({
                "type": "quality_decrease",
                "severity": "medium",
                "message": f"Overall quality score decreased by {abs(metrics.quality_score_change):.1%}",
                "metric": "quality_score_change",
                "value": metrics.quality_score_change,
            })
        
        return alerts


def create_drift_analyzer(core: KnowledgeCore) -> DriftAnalyzer:
    """Create a drift analyzer."""
    return DriftAnalyzer(core)