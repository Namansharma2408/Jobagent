from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.indexes.resolution_index import ResolutionIndexEntry
from apps.knowledge.learning.learning_pipeline import CandidateMapping


@dataclass
class UsageStats:
    """Usage statistics for a knowledge item."""
    item_id: str
    item_type: str  # mapping, pattern, cluster, rule, fact, entity, option_semantic
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    last_used: str = ""
    first_seen: str = ""
    avg_latency_ms: float = 0.0
    
    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.0
    
    def is_stale(self, max_age_days: int = 90) -> bool:
        if not self.last_used:
            return False
        try:
            last = datetime.fromisoformat(self.last_used.replace('Z', '+00:00'))
            return datetime.utcnow() - last > timedelta(days=max_age_days)
        except Exception:
            return False


@dataclass
class KnowledgeTemperature:
    """Temperature classification for knowledge items."""
    HOT = "HOT"      # Frequently used, high success, recent
    WARM = "WARM"    # Moderately used, good success
    COOL = "COOL"    # Rarely used but recent
    COLD = "COLD"    # Never/rarely used, old
    FROZEN = "FROZEN"  # Stale, failed, or superseded
    
    @classmethod
    def classify(cls, stats: UsageStats, age_days: int = 90) -> str:
        """Classify knowledge temperature based on usage stats."""
        if stats.usage_count == 0:
            return cls.COLD
        
        # Calculate days since last use
        days_since_use = 999
        if stats.last_used:
            try:
                last = datetime.fromisoformat(stats.last_used.replace('Z', '+00:00'))
                days_since_use = (datetime.utcnow() - last).days
            except Exception:
                pass
        
        success_rate = stats.success_rate()
        
        # HOT: High usage, high success, recent
        if stats.usage_count >= 10 and success_rate >= 0.9 and days_since_use <= 7:
            return cls.HOT
        
        # WARM: Good usage, good success, reasonably recent
        if stats.usage_count >= 5 and success_rate >= 0.8 and days_since_use <= 30:
            return cls.WARM
        
        # COOL: Some usage but not recent or lower success
        if stats.usage_count >= 2 and days_since_use <= age_days:
            return cls.COOL
        
        # FROZEN: Has failures or contradictions
        if stats.failure_count > 0 or (hasattr(stats, 'contradiction_count') and getattr(stats, 'contradiction_count', 0) > 0):
            return cls.FROZEN
        
        # COLD: Everything else
        return cls.COLD


class UsageAnalyzer:
    """Analyzes usage patterns across all knowledge types."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def collect_usage_stats(self) -> dict[str, UsageStats]:
        """Collect usage statistics for all knowledge items."""
        stats = {}
        
        # Mappings
        for m in self.core.semantic_mapper.all_mappings():
            if m.status == "authoritative":
                stats[f"mapping:{m.mapping_id}"] = UsageStats(
                    item_id=m.mapping_id,
                    item_type="mapping",
                    usage_count=m.usage_count,
                    success_count=m.success_count,
                    failure_count=m.failure_count,
                    last_used=m.last_used,
                    first_seen=m.created_at,
                )
        
        # Patterns
        for p in self.core.semantic_mapper.all_patterns():
            if p.status == "authoritative":
                stats[f"pattern:{p.pattern_id}"] = UsageStats(
                    item_id=p.pattern_id,
                    item_type="pattern",
                    usage_count=p.usage_count,
                    success_count=p.success_count,
                    failure_count=p.failure_count,
                    last_used=p.last_used,
                    first_seen=p.created_at,
                    # contradiction_count is not in UsageStats but we can add it
                )
        
        # Clusters
        for c in self.core.semantic_mapper.all_clusters():
            if c.status == "authoritative":
                stats[f"cluster:{c.cluster_id}"] = UsageStats(
                    item_id=c.cluster_id,
                    item_type="cluster",
                    usage_count=c.usage_count,
                    success_count=c.success_count,
                    failure_count=c.failure_count,
                    last_used=c.promoted_at or c.created_at,
                    first_seen=c.created_at,
                )
        
        # Option semantics
        for s in self.core.semantic_mapper._option_semantics.values():
            if s.status == "authoritative":
                stats[f"option_semantic:{s.semantic_id}"] = UsageStats(
                    item_id=s.semantic_id,
                    item_type="option_semantic",
                    usage_count=s.usage_count,
                    success_count=s.success_count,
                    failure_count=0,
                    last_used="",  # Not tracked
                    first_seen=s.created_at,
                )
        
        # Resolution index entries (hot cache)
        for entry in self.core.resolution_index._hot_cache.values():
            key = f"index:{entry.mapping_id}"
            if key not in stats:
                stats[key] = UsageStats(
                    item_id=entry.mapping_id,
                    item_type="index_entry",
                    usage_count=entry.usage_count,
                    success_count=entry.success_count,
                    failure_count=entry.failure_count,
                    last_used=entry.last_used,
                    first_seen=entry.created_at,
                )
        
        # Candidates (for staleness tracking)
        for c in self.core.learning_pipeline.get_all_candidates():
            stats[f"candidate:{c.mapping_id}"] = UsageStats(
                item_id=c.mapping_id,
                item_type="candidate",
                usage_count=c.access_count,
                success_count=c.validation_count,
                failure_count=c.contradiction_count,
                last_used=c.last_accessed,
                first_seen=c.created_at,
            )
        
        return stats
    
    def get_temperature_distribution(self) -> dict[str, int]:
        """Get count of items by temperature."""
        stats = self.collect_usage_stats()
        distribution = {
            "HOT": 0,
            "WARM": 0,
            "COOL": 0,
            "COLD": 0,
            "FROZEN": 0,
        }
        
        for s in stats.values():
            temp = KnowledgeTemperature.classify(s)
            distribution[temp] += 1
        
        return distribution
    
    def get_hot_knowledge(self, limit: int = 20) -> list[tuple[str, UsageStats]]:
        """Get hottest knowledge items."""
        stats = self.collect_usage_stats()
        # Sort by usage_count * success_rate
        scored = []
        for key, s in stats.items():
            if s.item_type == "candidate":
                continue
            score = s.usage_count * s.success_rate()
            scored.append((key, s, score))
        
        scored.sort(key=lambda x: -x[2])
        return [(key, s) for key, s, _ in scored[:limit]]
    
    def get_cold_knowledge(self, limit: int = 20) -> list[tuple[str, UsageStats]]:
        """Get coldest knowledge items."""
        stats = self.collect_usage_stats()
        cold_items = []
        for key, s in stats.items():
            if s.item_type == "candidate":
                continue
            if s.usage_count == 0 or s.is_stale(90):
                cold_items.append((key, s))
        
        # Sort by last_used (oldest first)
        cold_items.sort(key=lambda x: x[1].last_used or "9999-12-31")
        return cold_items[:limit]
    
    def get_stale_candidates(self, max_age_days: int = 30) -> list[CandidateMapping]:
        """Get stale learning candidates."""
        return [
            c for c in self.core.learning_pipeline.get_all_candidates()
            if c.is_stale(max_age_days)
        ]
    
    def get_usage_summary(self) -> dict[str, Any]:
        """Get overall usage summary."""
        stats = self.collect_usage_stats()
        temp_dist = self.get_temperature_distribution()
        
        total_items = len(stats)
        total_usage = sum(s.usage_count for s in stats.values())
        total_success = sum(s.success_count for s in stats.values())
        total_failure = sum(s.failure_count for s in stats.values())
        
        # By type
        by_type: dict[str, dict[str, int]] = {}
        for s in stats.values():
            if s.item_type not in by_type:
                by_type[s.item_type] = {"count": 0, "usage": 0, "success": 0, "failure": 0}
            by_type[s.item_type]["count"] += 1
            by_type[s.item_type]["usage"] += s.usage_count
            by_type[s.item_type]["success"] += s.success_count
            by_type[s.item_type]["failure"] += s.failure_count
        
        return {
            "total_items": total_items,
            "total_usage": total_usage,
            "overall_success_rate": total_success / max(1, total_success + total_failure),
            "temperature_distribution": temp_dist,
            "by_type": by_type,
        }


def create_usage_analyzer(core: KnowledgeCore) -> UsageAnalyzer:
    """Create a usage analyzer."""
    return UsageAnalyzer(core)