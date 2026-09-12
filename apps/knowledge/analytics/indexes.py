from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.indexes.resolution_index import ResolutionIndex, ResolutionIndexEntry
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.learning.learning_pipeline import CandidateMapping


@dataclass
class IndexHealthReport:
    """Report on index health."""
    missing_entries: list[str] = field(default_factory=list)
    stale_entries: list[str] = field(default_factory=list)
    duplicate_entries: list[str] = field(default_factory=list)
    orphaned_entries: list[str] = field(default_factory=list)
    total_index_entries: int = 0
    total_source_entries: int = 0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "missing_entries": self.missing_entries,
            "stale_entries": self.stale_entries,
            "duplicate_entries": self.duplicate_entries,
            "orphaned_entries": self.orphaned_entries,
            "total_index_entries": self.total_index_entries,
            "total_source_entries": self.total_source_entries,
            "issue_count": (
                len(self.missing_entries) + len(self.stale_entries) + 
                len(self.duplicate_entries) + len(self.orphaned_entries)
            ),
        }


class IndexHealthChecker:
    """Checks health of resolution indexes against source data."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def check_index_health(self) -> IndexHealthReport:
        """Check index health against authoritative sources."""
        report = IndexHealthReport()
        
        # Build index if not built
        if not self.core.resolution_index._built:
            self.core.resolution_index.build()
        
        # Get all authoritative mappings from semantic mapper
        source_mappings = {}
        for m in self.core.semantic_mapper.all_mappings():
            if m.status == "authoritative":
                source_mappings[m.mapping_id] = m
        
        report.total_source_entries = len(source_mappings)
        
        # Check exact index
        index_entries = self.core.resolution_index._exact_index
        report.total_index_entries = len(index_entries)
        
        # 1. Missing entries: source mappings not in index
        for mapping_id, mapping in source_mappings.items():
            if mapping.normalized_pattern not in index_entries:
                report.missing_entries.append(f"mapping:{mapping_id}:{mapping.normalized_pattern}")
        
        # 2. Stale entries: index entries not in source (or source status changed)
        for pattern, entry in index_entries.items():
            source_mapping = source_mappings.get(entry.mapping_id)
            if not source_mapping:
                report.stale_entries.append(f"index:{entry.mapping_id}:{pattern}")
            elif source_mapping.status != "authoritative":
                report.stale_entries.append(f"index:{entry.mapping_id}:{pattern} (source no longer authoritative)")
            elif source_mapping.normalized_pattern != entry.normalized_question:
                report.stale_entries.append(f"index:{entry.mapping_id}:{pattern} (pattern mismatch)")
        
        # 3. Duplicate entries: multiple index entries for same mapping_id
        seen_ids = {}
        for pattern, entry in index_entries.items():
            seen_ids.setdefault(entry.mapping_id, []).append(pattern)
        
        for mapping_id, patterns in seen_ids.items():
            if len(patterns) > 1:
                for p in patterns[1:]:
                    report.duplicate_entries.append(f"index:{mapping_id}:{p}")
        
        # 4. Orphaned entries: index entries referencing deleted entities/facts
        # Check if referenced entities exist
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        for pattern, entry in index_entries.items():
            entity = entry.entity
            if entity and entity not in ("", "static", "current"):
                found = False
                for e in entity_registry.all_entities():
                    if e.id == entity or entity in e.get_all_names():
                        found = True
                        break
                if not found:
                    report.orphaned_entries.append(f"index:{entry.mapping_id}:{pattern} (missing entity: {entity})")
        
        # Check normalized index
        for pattern, entries in self.core.resolution_index._normalized_index.items():
            for entry in entries:
                if entry.mapping_id not in source_mappings:
                    report.stale_entries.append(f"normalized_index:{entry.mapping_id}:{pattern}")
        
        # Check intent_entity_index
        for key, entries in self.core.resolution_index._intent_entity_index.items():
            for entry in entries:
                if entry.mapping_id not in source_mappings:
                    report.stale_entries.append(f"intent_entity_index:{entry.mapping_id}:{key}")
        
        # Check hot cache
        for key, entry in self.core.resolution_index._hot_cache.items():
            if entry.mapping_id not in source_mappings:
                report.stale_entries.append(f"hot_cache:{entry.mapping_id}:{key}")
        
        return report
    
    def rebuild_indexes(self) -> dict[str, Any]:
        """Rebuild all indexes from authoritative sources."""
        self.core.resolution_index.build()
        
        # Verify after rebuild
        report = self.check_index_health()
        
        return {
            "rebuilt": True,
            "index_health": report.to_dict(),
        }


def create_index_checker(core: KnowledgeCore) -> IndexHealthChecker:
    """Create an index health checker."""
    return IndexHealthChecker(core)