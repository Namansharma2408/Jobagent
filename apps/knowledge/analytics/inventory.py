from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from apps.knowledge.facts.store import FactStore, FactSource, FactType
from apps.knowledge.facts.entities import EntityRegistry
from apps.knowledge.rules.engine import RuleEngine
from apps.knowledge.mappings.semantic import SemanticMapper, SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.indexes.resolution_index import ResolutionIndex
from apps.knowledge.learning.learning_pipeline import LearningPipeline, CandidateMapping, RuleCandidate, EntityCandidate, FactRequirement
from apps.knowledge.store import KnowledgeStore
from apps.knowledge.core import KnowledgeCore


@dataclass
class InventoryCounts:
    """Counts for all knowledge types."""
    facts: int = 0
    rules: int = 0
    mappings: int = 0
    patterns: int = 0
    clusters: int = 0
    aliases: int = 0
    option_semantics: int = 0
    rule_candidates: int = 0
    entity_candidates: int = 0
    fact_requirements: int = 0
    legacy_qa: int = 0
    form_patterns: int = 0
    workflow_patterns: int = 0
    
    # Memory footprint (approximate bytes)
    estimated_memory_bytes: int = 0
    
    # Breakdown by source/status
    facts_by_source: dict[str, int] = field(default_factory=dict)
    mappings_by_status: dict[str, int] = field(default_factory=dict)
    patterns_by_status: dict[str, int] = field(default_factory=dict)
    clusters_by_status: dict[str, int] = field(default_factory=dict)
    candidates_by_status: dict[str, int] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "facts": self.facts,
            "rules": self.rules,
            "mappings": self.mappings,
            "patterns": self.patterns,
            "clusters": self.clusters,
            "aliases": self.aliases,
            "option_semantics": self.option_semantics,
            "rule_candidates": self.rule_candidates,
            "entity_candidates": self.entity_candidates,
            "fact_requirements": self.fact_requirements,
            "legacy_qa": self.legacy_qa,
            "form_patterns": self.form_patterns,
            "workflow_patterns": self.workflow_patterns,
            "estimated_memory_bytes": self.estimated_memory_bytes,
            "facts_by_source": self.facts_by_source,
            "mappings_by_status": self.mappings_by_status,
            "patterns_by_status": self.patterns_by_status,
            "clusters_by_status": self.clusters_by_status,
            "candidates_by_status": self.candidates_by_status,
        }


@dataclass
class KnowledgeInventory:
    """Unified inventory of all knowledge in the system."""
    counts: InventoryCounts
    timestamp: str
    schema_version: str
    knowledge_version: str
    
    # Detailed references for analysis
    fact_keys: list[str] = field(default_factory=list)
    rule_ids: list[str] = field(default_factory=list)
    mapping_ids: list[str] = field(default_factory=list)
    pattern_ids: list[str] = field(default_factory=list)
    cluster_keys: list[str] = field(default_factory=list)
    alias_entries: list[dict[str, Any]] = field(default_factory=list)
    option_semantic_keys: list[str] = field(default_factory=list)
    candidate_ids: list[str] = field(default_factory=list)
    legacy_keys: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "counts": self.counts.to_dict(),
            "timestamp": self.timestamp,
            "schema_version": self.schema_version,
            "knowledge_version": self.knowledge_version,
            "fact_keys": self.fact_keys,
            "rule_ids": self.rule_ids,
            "mapping_ids": self.mapping_ids,
            "pattern_ids": self.pattern_ids,
            "cluster_keys": self.cluster_keys,
            "alias_entries": self.alias_entries,
            "option_semantic_keys": self.option_semantic_keys,
            "candidate_ids": self.candidate_ids,
            "legacy_keys": self.legacy_keys,
        }


class KnowledgeInventoryBuilder:
    """Builds a unified knowledge inventory from all components."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def build(self) -> KnowledgeInventory:
        """Build complete inventory."""
        import time
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        counts = InventoryCounts()
        
        # Facts
        fact_store = self.core.fact_store
        fact_store.load()
        facts = fact_store.all_facts()
        counts.facts = len(facts)
        fact_keys = list(facts.keys())
        
        # Facts by source
        for fact in facts.values():
            source = fact.provenance.source
            if hasattr(source, 'value'):
                source = source.value
            counts.facts_by_source[source] = counts.facts_by_source.get(source, 0) + 1
        
        # Estimate fact memory
        counts.estimated_memory_bytes += len(facts) * 500  # rough estimate
        
        # Rules
        rule_engine = self.core.rule_engine
        rule_registry = rule_engine._registry if hasattr(rule_engine, '_registry') else {}
        counts.rules = len(rule_registry)
        rule_ids = list(rule_registry.keys())
        
        # Mappings
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        mappings = semantic_mapper.all_mappings()
        counts.mappings = len(mappings)
        mapping_ids = [m.mapping_id for m in mappings]
        
        for m in mappings:
            counts.mappings_by_status[m.status] = counts.mappings_by_status.get(m.status, 0) + 1
            counts.estimated_memory_bytes += 1000
        
        # Patterns
        patterns = semantic_mapper.all_patterns()
        counts.patterns = len(patterns)
        pattern_ids = [p.pattern_id for p in patterns]
        
        for p in patterns:
            counts.patterns_by_status[p.status] = counts.patterns_by_status.get(p.status, 0) + 1
            counts.estimated_memory_bytes += 800
        
        # Clusters
        clusters = semantic_mapper.all_clusters()
        counts.clusters = len(clusters)
        cluster_keys = [c.cluster_id for c in clusters]
        
        for c in clusters:
            counts.clusters_by_status[c.status] = counts.clusters_by_status.get(c.status, 0) + 1
            counts.estimated_memory_bytes += 500
        
        # Aliases (from entity registry)
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        aliases = []
        for entity in entity_registry.all_entities():
            for alias in entity.aliases:
                aliases.append({
                    "entity_id": entity.id,
                    "entity_name": entity.name,
                    "entity_type": entity.entity_type.value,
                    "alias": alias.alias,
                    "confidence": alias.confidence,
                    "source": alias.source,
                    "usage_count": alias.usage_count,
                })
                counts.aliases += 1
                counts.estimated_memory_bytes += 200
        
        # Option semantics
        option_semantics = list(semantic_mapper._option_semantics.values())
        counts.option_semantics = len(option_semantics)
        option_semantic_keys = [s.semantic_id for s in option_semantics]
        counts.estimated_memory_bytes += len(option_semantics) * 300
        
        # Candidates
        learning_pipeline = self.core.learning_pipeline
        candidates = learning_pipeline.get_all_candidates()
        counts.rule_candidates = len(learning_pipeline.get_rule_candidates())
        counts.entity_candidates = len(learning_pipeline.get_entity_candidates())
        counts.fact_requirements = len(learning_pipeline.get_fact_requirements())
        candidate_ids = [c.mapping_id for c in candidates]
        
        for c in candidates:
            counts.candidates_by_status[c.status] = counts.candidates_by_status.get(c.status, 0) + 1
            counts.estimated_memory_bytes += 500
        
        # Legacy knowledge
        legacy_data = self.core.legacy_knowledge._load()
        legacy_answers = legacy_data.get("answers", {})
        counts.legacy_qa = len(legacy_answers)
        legacy_keys = list(legacy_answers.keys())
        counts.estimated_memory_bytes += len(legacy_answers) * 1000
        
        # Form patterns (if available)
        # This would integrate with Agent 5's form pattern system
        counts.form_patterns = 0
        counts.workflow_patterns = 0
        
        return KnowledgeInventory(
            counts=counts,
            timestamp=timestamp,
            schema_version="1.0",
            knowledge_version=self._compute_knowledge_version(),
            fact_keys=fact_keys,
            rule_ids=rule_ids,
            mapping_ids=mapping_ids,
            pattern_ids=pattern_ids,
            cluster_keys=cluster_keys,
            alias_entries=aliases,
            option_semantic_keys=option_semantic_keys,
            candidate_ids=candidate_ids,
            legacy_keys=legacy_keys,
        )
    
    def _compute_knowledge_version(self) -> str:
        """Compute a version hash for the current knowledge state."""
        import hashlib
        parts = [
            str(self.counts.facts) if hasattr(self, 'counts') else "0",
            str(self.counts.mappings) if hasattr(self, 'counts') else "0",
            str(self.counts.patterns) if hasattr(self, 'counts') else "0",
            str(self.counts.clusters) if hasattr(self, 'counts') else "0",
        ]
        # Build a simple version string
        return f"v{len(parts)}.{sum(int(p) for p in parts) % 1000}"


def create_knowledge_inventory(core: KnowledgeCore) -> KnowledgeInventory:
    """Create a knowledge inventory from the core."""
    builder = KnowledgeInventoryBuilder(core)
    return builder.build()