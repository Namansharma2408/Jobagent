from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.mappings.semantic import SemanticMapping
from apps.knowledge.mappings.patterns import QuestionPattern, SemanticCluster, OptionSemantic
from apps.knowledge.facts.store import Fact
from apps.knowledge.facts.entities import CanonicalEntity, EntityAlias


@dataclass
class DuplicateGroup:
    """A group of duplicate items."""
    group_type: str  # fact, mapping, alias, pattern, cluster, option_semantic
    members: list[str]  # IDs of duplicate items
    canonical_id: str = ""  # Suggested canonical ID to keep
    match_type: str = "exact"  # exact, semantic, near
    confidence: float = 1.0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "group_type": self.group_type,
            "members": self.members,
            "canonical_id": self.canonical_id,
            "match_type": self.match_type,
            "confidence": self.confidence,
        }


class DuplicateDetector:
    """Detects exact and semantic duplicates across all knowledge types."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
    
    def find_all_duplicates(self) -> list[DuplicateGroup]:
        """Find all duplicate groups across all knowledge types."""
        groups = []
        
        # Exact duplicates
        groups.extend(self._find_fact_duplicates())
        groups.extend(self._find_mapping_duplicates())
        groups.extend(self._find_alias_duplicates())
        groups.extend(self._find_pattern_duplicates())
        groups.extend(self._find_cluster_duplicates())
        groups.extend(self._find_option_semantic_duplicates())
        
        # Semantic duplicates (equivalent but different IDs)
        groups.extend(self._find_semantic_mapping_duplicates())
        groups.extend(self._find_semantic_pattern_duplicates())
        
        return groups
    
    # ============================================================
    # EXACT DUPLICATES
    # ============================================================
    
    def _find_fact_duplicates(self) -> list[DuplicateGroup]:
        """Find facts with identical key and value."""
        groups = []
        fact_store = self.core.fact_store
        fact_store.load()
        facts = fact_store.all_facts()
        
        # Group by (key, value, value_type)
        seen: dict[tuple, list[str]] = {}
        for key, fact in facts.items():
            sig = (key, str(fact.value), fact.value_type.value)
            seen.setdefault(sig, []).append(key)
        
        for sig, keys in seen.items():
            if len(keys) > 1:
                groups.append(DuplicateGroup(
                    group_type="fact",
                    members=keys,
                    canonical_id=keys[0],
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    def _find_mapping_duplicates(self) -> list[DuplicateGroup]:
        """Find mappings with identical normalized pattern and intent."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        mappings = semantic_mapper.all_mappings()
        
        # Group by (normalized_pattern, intent, entity_extractor, field_kind)
        seen: dict[tuple, list[str]] = {}
        for m in mappings:
            sig = (
                m.normalized_pattern,
                m.intent,
                m.entity_extractor,
                m.field_kind,
            )
            seen.setdefault(sig, []).append(m.mapping_id)
        
        for sig, ids in seen.items():
            if len(ids) > 1:
                groups.append(DuplicateGroup(
                    group_type="mapping",
                    members=ids,
                    canonical_id=ids[0],
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    def _find_alias_duplicates(self) -> list[DuplicateGroup]:
        """Find aliases pointing to the same canonical entity with same text."""
        groups = []
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        
        # Track alias text -> entity_id mappings
        alias_map: dict[str, list[str]] = {}
        for entity in entity_registry.all_entities():
            for alias in entity.aliases:
                key = alias.alias.lower().strip()
                alias_map.setdefault(key, []).append(entity.id)
        
        for alias_text, entity_ids in alias_map.items():
            if len(entity_ids) > 1:
                # Same alias text pointing to multiple entities
                groups.append(DuplicateGroup(
                    group_type="alias",
                    members=[f"{eid}:{alias_text}" for eid in entity_ids],
                    canonical_id=f"{entity_ids[0]}:{alias_text}",
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    def _find_pattern_duplicates(self) -> list[DuplicateGroup]:
        """Find question patterns with identical normalized pattern and intent."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        patterns = semantic_mapper.all_patterns()
        
        seen: dict[tuple, list[str]] = {}
        for p in patterns:
            sig = (p.normalized_pattern, p.intent, p.entity_slot)
            seen.setdefault(sig, []).append(p.pattern_id)
        
        for sig, ids in seen.items():
            if len(ids) > 1:
                groups.append(DuplicateGroup(
                    group_type="pattern",
                    members=ids,
                    canonical_id=ids[0],
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    def _find_cluster_duplicates(self) -> list[DuplicateGroup]:
        """Find semantic clusters with identical canonical intent and entity slot."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        clusters = semantic_mapper.all_clusters()
        
        seen: dict[tuple, list[str]] = {}
        for c in clusters:
            sig = (c.canonical_intent, c.entity_slot)
            seen.setdefault(sig, []).append(c.cluster_id)
        
        for sig, ids in seen.items():
            if len(ids) > 1:
                groups.append(DuplicateGroup(
                    group_type="cluster",
                    members=ids,
                    canonical_id=ids[0],
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    def _find_option_semantic_duplicates(self) -> list[DuplicateGroup]:
        """Find option semantics with identical concept, option_text, and semantic_value."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        option_semantics = list(semantic_mapper._option_semantics.values())
        
        seen: dict[tuple, list[str]] = {}
        for s in option_semantics:
            sig = (s.concept, s.option_text.lower().strip(), s.semantic_value)
            seen.setdefault(sig, []).append(s.semantic_id)
        
        for sig, ids in seen.items():
            if len(ids) > 1:
                groups.append(DuplicateGroup(
                    group_type="option_semantic",
                    members=ids,
                    canonical_id=ids[0],
                    match_type="exact",
                    confidence=1.0,
                ))
        
        return groups
    
    # ============================================================
    # SEMANTIC DUPLICATES
    # ============================================================
    
    def _find_semantic_mapping_duplicates(self) -> list[DuplicateGroup]:
        """Find mappings that are semantically equivalent but have different IDs/patterns."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        mappings = semantic_mapper.all_mappings()
        
        # Group by intent + entity extractor type
        by_concept: dict[str, list[SemanticMapping]] = {}
        for m in mappings:
            if m.status != "authoritative":
                continue
            key = f"{m.intent}:{m.entity_extractor}"
            by_concept.setdefault(key, []).append(m)
        
        for concept, maps in by_concept.items():
            if len(maps) <= 1:
                continue
            
            # Check for semantic equivalence
            # Two mappings are semantically equivalent if they:
            # 1. Have same intent
            # 2. Have same entity extractor
            # 3. Have equivalent parameters (after normalization)
            # 4. Would produce the same resolution for the same question
            
            for i in range(len(maps)):
                for j in range(i + 1, len(maps)):
                    m1, m2 = maps[i], maps[j]
                    if self._mappings_semantically_equivalent(m1, m2):
                        groups.append(DuplicateGroup(
                            group_type="mapping",
                            members=[m1.mapping_id, m2.mapping_id],
                            canonical_id=m1.mapping_id,
                            match_type="semantic",
                            confidence=0.85,
                        ))
        
        return groups
    
    def _mappings_semantically_equivalent(self, m1: SemanticMapping, m2: SemanticMapping) -> bool:
        """Check if two mappings are semantically equivalent."""
        # Same intent and entity extractor already guaranteed by grouping
        if m1.intent != m2.intent or m1.entity_extractor != m2.entity_extractor:
            return False
        
        # Check parameter equivalence
        params1 = self._normalize_parameters(m1.parameters)
        params2 = self._normalize_parameters(m2.parameters)
        
        if params1 != params2:
            return False
        
        # Check if patterns are semantically similar (e.g., "EXPERIENCE_YEARS(python)" vs "YEARS_EXPERIENCE(python)")
        # This is a heuristic - in practice, we'd want to check if they'd match the same questions
        norm1 = self._normalize_for_comparison(m1.normalized_pattern)
        norm2 = self._normalize_for_comparison(m2.normalized_pattern)
        
        # If the normalized patterns are very similar after removing entity placeholders
        return self._patterns_semantically_similar(norm1, norm2)
    
    def _normalize_parameters(self, params: dict[str, Any]) -> dict[str, Any]:
        """Normalize parameters for comparison."""
        normalized = {}
        for k, v in params.items():
            if isinstance(v, str):
                normalized[k] = v.lower().strip()
            else:
                normalized[k] = v
        return normalized
    
    def _normalize_for_comparison(self, pattern: str) -> str:
        """Normalize pattern for semantic comparison."""
        # Remove entity placeholders and generic terms
        text = pattern.lower()
        text = re.sub(r"<[^>]+>", "<ENTITY>", text)
        text = re.sub(r"\b(skill|country|entity)\b", "<ENTITY>", text)
        text = re.sub(r"[^a-z0-9_]+", "_", text)
        return text.strip("_")
    
    def _patterns_semantically_similar(self, p1: str, p2: str) -> bool:
        """Check if two patterns are semantically similar."""
        # Simple heuristic: if they share enough common terms
        terms1 = set(p1.split("_"))
        terms2 = set(p2.split("_"))
        
        if not terms1 or not terms2:
            return False
        
        intersection = terms1 & terms2
        union = terms1 | terms2
        
        # Jaccard similarity
        similarity = len(intersection) / len(union)
        return similarity > 0.7
    
    def _find_semantic_pattern_duplicates(self) -> list[DuplicateGroup]:
        """Find question patterns that are semantically equivalent."""
        groups = []
        semantic_mapper = self.core.semantic_mapper
        semantic_mapper.initialize()
        patterns = semantic_mapper.all_patterns()
        
        # Group by intent + entity_slot
        by_concept: dict[str, list[QuestionPattern]] = {}
        for p in patterns:
            if p.status != "authoritative":
                continue
            key = f"{p.intent}:{p.entity_slot}"
            by_concept.setdefault(key, []).append(p)
        
        for concept, pats in by_concept.items():
            if len(pats) <= 1:
                continue
            
            for i in range(len(pats)):
                for j in range(i + 1, len(pats)):
                    p1, p2 = pats[i], pats[j]
                    if self._patterns_semantically_equivalent(p1, p2):
                        groups.append(DuplicateGroup(
                            group_type="pattern",
                            members=[p1.pattern_id, p2.pattern_id],
                            canonical_id=p1.pattern_id,
                            match_type="semantic",
                            confidence=0.8,
                        ))
        
        return groups
    
    def _patterns_semantically_equivalent(self, p1: QuestionPattern, p2: QuestionPattern) -> bool:
        """Check if two patterns are semantically equivalent."""
        if p1.intent != p2.intent or p1.entity_slot != p2.entity_slot:
            return False
        
        # Check parameter equivalence
        params1 = self._normalize_parameters(p1.parameters)
        params2 = self._normalize_parameters(p2.parameters)
        
        if params1 != params2:
            return False
        
        # Compare normalized patterns
        norm1 = self._normalize_for_comparison(p1.normalized_pattern)
        norm2 = self._normalize_for_comparison(p2.normalized_pattern)
        
        return self._patterns_semantically_similar(norm1, norm2)


def create_duplicate_detector(core: KnowledgeCore) -> DuplicateDetector:
    """Create a duplicate detector."""
    return DuplicateDetector(core)