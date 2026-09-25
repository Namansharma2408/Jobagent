from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.mappings.semantic import SemanticMapping, SemanticMapper
# from apps.knowledge.mappings.patterns import QuestionPattern, get_pattern_normalizer  # Lazy import to avoid circular
from apps.knowledge.facts.store import FactStore
from apps.knowledge.facts.entities import EntityRegistry
from apps.knowledge.rules.derived import DerivedAnswerEngine
from apps.forms.classifier import QuestionCategory, ClassificationResult
from apps.forms.models import FieldKind


@dataclass
class ResolutionIndexEntry:
    """An entry in the fast resolution index."""
    mapping_id: str
    normalized_question: str
    fingerprint: str
    intent: str
    entity: str
    field_kind: str
    parameters: dict[str, Any]
    confidence: float
    status: str
    created_at: str
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    last_used: str = ""
    rule_version: int = 1  # Version of the rule used for this mapping


@dataclass
class ResolutionStats:
    """Resolution statistics."""
    total_resolutions: int = 0
    runtime_cache_hits: int = 0
    exact_index_hits: int = 0
    normalized_index_hits: int = 0
    intent_entity_index_hits: int = 0
    category_index_hits: int = 0
    field_kind_index_hits: int = 0
    question_pattern_hits: int = 0
    derived_rule_success: int = 0
    derived_rule_failure: int = 0
    llm_fallbacks: int = 0
    unresolved: int = 0
    
    # Learning stats
    patterns_learned: int = 0
    patterns_promoted: int = 0
    candidates_created: int = 0
    candidates_promoted: int = 0
    
    # Latency tracking (ms)
    total_latency_ms: int = 0
    
    def hit_rate(self, level: str) -> float:
        if self.total_resolutions == 0:
            return 0.0
        return getattr(self, f"{level}_hits", 0) / self.total_resolutions

    def derived_success_rate(self) -> float:
        total = self.derived_rule_success + self.derived_rule_failure
        return self.derived_rule_success / total if total > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_resolutions": self.total_resolutions,
            "runtime_cache_hit_rate": self.hit_rate("runtime_cache"),
            "exact_index_hit_rate": self.hit_rate("exact_index"),
            "normalized_index_hit_rate": self.hit_rate("normalized_index"),
            "intent_entity_index_hit_rate": self.hit_rate("intent_entity_index"),
            "category_index_hit_rate": self.hit_rate("category_index"),
            "field_kind_index_hit_rate": self.hit_rate("field_kind_index"),
            "question_pattern_hit_rate": self.hit_rate("question_pattern"),
            "derived_rule_success_rate": self.derived_success_rate(),
            "llm_fallback_rate": self.llm_fallbacks / max(1, self.total_resolutions),
            "unresolved_rate": self.unresolved / max(1, self.total_resolutions),
            "avg_latency_ms": self.total_latency_ms / max(1, self.total_resolutions),
            "patterns_learned": self.patterns_learned,
            "patterns_promoted": self.patterns_promoted,
            "candidates_created": self.candidates_created,
            "candidates_promoted": self.candidates_promoted,
        }


class ResolutionIndex:
    """
    Multi-level fast resolution index.
    
    Level 0: Exact runtime cache (per-application)
    Level 1: Canonical semantic mapping -> deterministic rule
    Level 2: Question patterns (parameterized)
    Level 3: Alias/category/entity indexes
    Level 4: Knowledge retrieval
    Level 5: Semantic retrieval
    Level 6: LLM
    """

    # Hot cache size limit
    MAX_HOT_CACHE_SIZE = 500
    MAX_RUNTIME_CACHE_SIZE = 1000

    def __init__(
        self,
        fact_store: FactStore,
        entity_registry: EntityRegistry,
        semantic_mapper: SemanticMapper,
        derived_engine: DerivedAnswerEngine,
    ) -> None:
        self.fact_store = fact_store
        self.entity_registry = entity_registry
        self.semantic_mapper = semantic_mapper
        self.derived_engine = derived_engine

        # Indexes
        self._exact_index: dict[str, ResolutionIndexEntry] = {}
        self._normalized_index: dict[str, list[ResolutionIndexEntry]] = {}
        self._intent_entity_index: dict[str, list[ResolutionIndexEntry]] = {}
        self._alias_index: dict[str, list[ResolutionIndexEntry]] = {}
        self._category_index: dict[str, list[ResolutionIndexEntry]] = {}
        self._field_kind_index: dict[str, list[ResolutionIndexEntry]] = {}

        # Runtime cache (Level 0) - per application session
        self._runtime_cache: dict[str, Any] = {}

        # Hot mapping cache (frequently used mappings)
        self._hot_cache: dict[str, ResolutionIndexEntry] = {}
        self._hot_cache_order: list[str] = []  # LRU order

        # Mapping collision tracking
        self._mapping_conflicts: list[dict[str, Any]] = []

        self._built = False
        self._stats = ResolutionStats()
        # Lazy import to avoid circular dependency
        from apps.knowledge.mappings.patterns import get_pattern_normalizer
        self._normalizer = get_pattern_normalizer()

    def build(self) -> None:
        """Build all indexes from semantic mappings."""
        self._exact_index.clear()
        self._normalized_index.clear()
        self._intent_entity_index.clear()
        self._alias_index.clear()
        self._category_index.clear()
        self._field_kind_index.clear()

        for mapping in self.semantic_mapper.all_mappings():
            if mapping.status != "authoritative":
                continue

            # Get rule version for this mapping's intent
            rule = self.derived_engine.rule_engine.get_rule(mapping.intent)
            rule_version = rule.version if rule else 1

            entry = ResolutionIndexEntry(
                mapping_id=mapping.mapping_id,
                normalized_question=mapping.normalized_pattern,
                fingerprint=self._compute_fingerprint(mapping),
                intent=mapping.intent,
                entity=mapping.parameters.get("skill", mapping.parameters.get("country", "")),
                field_kind=mapping.field_kind,
                parameters=mapping.parameters,
                confidence=mapping.confidence,
                status=mapping.status,
                created_at=mapping.created_at,
                usage_count=mapping.usage_count,
                success_count=mapping.success_count,
                failure_count=mapping.failure_count,
                last_used=mapping.last_used,
                rule_version=rule_version,
            )

            # Exact index
            self._exact_index[mapping.normalized_pattern] = entry

            # Normalized index (for partial matches)
            self._normalized_index.setdefault(mapping.normalized_pattern, []).append(entry)

            # Intent+Entity index
            key = f"{mapping.intent}:{entry.entity}"
            self._intent_entity_index.setdefault(key, []).append(entry)

            # Category index
            if mapping.parameters.get("category"):
                self._category_index.setdefault(mapping.parameters["category"], []).append(entry)

            # Field kind index
            if mapping.field_kind:
                self._field_kind_index.setdefault(mapping.field_kind, []).append(entry)

        self._built = True

    def _compute_fingerprint(self, mapping: SemanticMapping) -> str:
        """Compute stable fingerprint for a mapping."""
        parts = [
            mapping.intent,
            mapping.entity_extractor,
            mapping.field_kind,
            str(sorted(mapping.parameters.items())),
        ]
        return re.sub(r"[^a-z0-9]+", "_", "|".join(parts).lower()).strip("_")

    def _normalize_question(self, question: str) -> str:
        return self._normalizer.normalize(question)

    def lookup_fast(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None = None,
    ) -> tuple[str | None, dict[str, Any] | None, float, str]:
        """
        Fast lookup through the index hierarchy.
        
        Returns: (intent, parameters, confidence, source_level) or (None, None, 0.0, "miss")
        """
        start_time = time.monotonic()
        
        if not self._built:
            self.build()

        normalized = self._normalize_question(question)
        self._stats.total_resolutions += 1

        # Level 0: Runtime cache (exact question match)
        cache_key = f"{normalized}|{field_kind.value if field_kind else 'unknown'}"
        if cache_key in self._runtime_cache:
            self._stats.runtime_cache_hits += 1
            self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
            return None, None, 1.0, "runtime_cache"

        # Level 1: Hot cache (frequently used mappings)
        hot_key = f"{normalized}|{field_kind.value if field_kind else 'unknown'}"
        if hot_key in self._hot_cache:
            entry = self._hot_cache[hot_key]
            self._update_hot_cache_lru(hot_key)
            entry.usage_count += 1
            self._stats.question_pattern_hits += 1
            self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
            return entry.intent, entry.parameters, entry.confidence, "hot_cache"

        # Level 2: Exact index match
        if normalized in self._exact_index:
            entry = self._exact_index[normalized]
            entry.usage_count += 1
            entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            self._maybe_promote_to_hot(entry, normalized, field_kind)
            self._stats.exact_index_hits += 1
            self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
            return entry.intent, entry.parameters, entry.confidence, "exact_index"

        # Level 3: Normalized pattern match (substring, one direction).
        # Phase 4 item 29: the old bidirectional check
        # (`pattern in normalized or normalized in pattern`) let short
        # patterns ("degree") match inside unrelated words ("agreed")
        # and let long patterns match tiny questions. Only a pattern
        # contained in the question counts, with a minimum length.
        for pattern, entries in self._normalized_index.items():
            if len(pattern) < 4 or pattern not in normalized:
                continue
                for entry in entries:
                    if field_kind and entry.field_kind and entry.field_kind != field_kind.value:
                        continue
                    entry.usage_count += 1
                    entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self._maybe_promote_to_hot(entry, normalized, field_kind)
                    self._stats.normalized_index_hits += 1
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return entry.intent, entry.parameters, entry.confidence * 0.9, "normalized_index"

        # Level 3b: Key term overlap match
        normalized_terms = set(normalized.split("_"))
        for pattern, entries in self._normalized_index.items():
            pattern_terms = set(pattern.split("_"))
            if len(pattern_terms) >= 2 and pattern_terms.issubset(normalized_terms):
                for entry in entries:
                    if field_kind and entry.field_kind and entry.field_kind != field_kind.value:
                        continue
                    entry.usage_count += 1
                    entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self._maybe_promote_to_hot(entry, normalized, field_kind)
                    self._stats.normalized_index_hits += 1
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return entry.intent, entry.parameters, entry.confidence * 0.85, "normalized_index_overlap"

        # Level 4: Question Pattern match (parameterized patterns)
        pattern_match = self._match_question_patterns(question, classification, field_kind)
        if pattern_match:
            intent, parameters, confidence = pattern_match
            self._stats.question_pattern_hits += 1
            self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
            return intent, parameters, confidence, "question_pattern"

        # Level 5: Intent+Entity match
        if classification.category != QuestionCategory.UNKNOWN:
            intent = self.semantic_mapper.category_to_concept(classification.category)
            entity = ""
            if intent in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
                entity = self._extract_skill_from_question(question)
            elif intent in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
                entity = self._extract_country_from_question(question)

            key = f"{intent}:{entity}"
            if key in self._intent_entity_index:
                for entry in self._intent_entity_index[key]:
                    if field_kind and entry.field_kind and entry.field_kind != field_kind.value:
                        continue
                    entry.usage_count += 1
                    entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self._maybe_promote_to_hot(entry, normalized, field_kind)
                    self._stats.intent_entity_index_hits += 1
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return entry.intent, entry.parameters, entry.confidence * 0.85, "intent_entity_index"

        # Level 6: Category match
        if classification.category != QuestionCategory.UNKNOWN:
            cat_key = classification.category.value
            if cat_key in self._category_index:
                for entry in self._category_index[cat_key]:
                    if field_kind and entry.field_kind and entry.field_kind != field_kind.value:
                        continue
                    entry.usage_count += 1
                    entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self._stats.category_index_hits += 1
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return entry.intent, entry.parameters, entry.confidence * 0.7, "category_index"

        # Level 7: Field kind match — Phase 4 item 29: requires at
        # least one shared token with the question. A field-kind-only
        # hit with zero lexical evidence previously returned an
        # intent at 0.6 confidence (wrong derived answer).
        if field_kind:
            fk_key = field_kind.value
            if fk_key in self._field_kind_index:
                question_tokens = set(normalized.split("_")) - {""}
                for entry in self._field_kind_index[fk_key]:
                    entry_tokens = set(
                        str(getattr(entry, "normalized_question", "") or "").split("_")
                    ) - {""}
                    if question_tokens and not (
                        question_tokens & entry_tokens
                    ):
                        continue
                    entry.usage_count += 1
                    entry.last_used = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                    self._stats.field_kind_index_hits += 1
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return entry.intent, entry.parameters, entry.confidence * 0.6, "field_kind_index"

        # Level 8: Semantic mapper fallback (classifier-based extraction)
        # Use the semantic mapper to extract concept and entity, then try derived engine
        if classification.category != QuestionCategory.UNKNOWN:
            concept = self.semantic_mapper.map_question(question, classification, field_kind)
            if concept.intent != "UNKNOWN":
                # Extract entity from question if not already in parameters
                entity = concept.entity
                parameters = dict(concept.parameters)
                
                # For experience concepts, ensure entity is in parameters
                if concept.intent in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
                    if entity and "skill" not in parameters:
                        parameters["skill"] = entity
                elif concept.intent in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
                    if entity and "country" not in parameters:
                        parameters["country"] = entity
                
                derived = self.derived_engine.derive(concept.intent, entity, parameters)
                if derived.success:
                    self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                    return concept.intent, parameters, concept.confidence * 0.5, "semantic_mapper_fallback"

        self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
        return None, None, 0.0, "miss"

    def _match_question_patterns(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None,
    ) -> tuple[str, dict[str, Any], float] | None:
        """Match against learned question patterns."""
        patterns = self.semantic_mapper.all_patterns()
        normalized = self._normalize_question(question)
        
        best_match = None
        best_confidence = 0.0
        
        for pattern in patterns:
            if pattern.status != "authoritative":
                continue
            if field_kind and pattern.field_kind and pattern.field_kind != field_kind.value:
                continue
            if pattern.matches_question(normalized):
                # Boost confidence for parameterized patterns (they generalize better)
                conf = pattern.confidence * (1.0 if pattern.entity_slot else 0.9)
                if conf > best_confidence:
                    best_confidence = conf
                    best_match = pattern
        
        if best_match:
            # Extract entity from question for parameterized pattern
            parameters = dict(best_match.parameters)
            if best_match.entity_slot == "skill":
                entity = self._extract_skill_from_question(question)
                if entity:
                    parameters["skill"] = entity
            elif best_match.entity_slot == "country":
                entity = self._extract_country_from_question(question)
                if entity:
                    parameters["country"] = entity
            return best_match.intent, parameters, best_confidence
        
        return None

    def _maybe_promote_to_hot(self, entry: ResolutionIndexEntry, normalized: str, field_kind: FieldKind | None) -> None:
        """Promote frequently used entries to hot cache."""
        if entry.usage_count >= 5 and entry.success_count > 0:
            hot_key = f"{normalized}|{field_kind.value if field_kind else 'unknown'}"
            if hot_key not in self._hot_cache:
                self._add_to_hot_cache(hot_key, entry)

    def _add_to_hot_cache(self, key: str, entry: ResolutionIndexEntry) -> None:
        """Add entry to hot cache with LRU eviction."""
        if len(self._hot_cache) >= self.MAX_HOT_CACHE_SIZE:
            # Evict least recently used
            lru_key = self._hot_cache_order.pop(0)
            self._hot_cache.pop(lru_key, None)
        
        self._hot_cache[key] = entry
        self._hot_cache_order.append(key)

    def _update_hot_cache_lru(self, key: str) -> None:
        """Update LRU order for hot cache access."""
        if key in self._hot_cache_order:
            self._hot_cache_order.remove(key)
        self._hot_cache_order.append(key)

    def _extract_skill_from_question(self, question: str) -> str:
        return self.semantic_mapper.parameter_extractor._extract_skill(question)

    def _extract_country_from_question(self, question: str) -> str:
        return self.semantic_mapper.parameter_extractor._extract_country(question)

    def resolve(
        self,
        question: str,
        classification: ClassificationResult,
        field_kind: FieldKind | None = None,
        options: list[str] | None = None,
    ) -> tuple[str | None, Any, float, str]:
        """
        Full resolution through the pipeline.
        
        Returns: (source, answer, confidence, explanation)
        """
        start_time = time.monotonic()
        
        # Level 0: Runtime cache
        cache_key = f"{self._normalize_question(question)}|{field_kind.value if field_kind else 'unknown'}"
        if cache_key in self._runtime_cache:
            cached = self._runtime_cache[cache_key]
            self._stats.runtime_cache_hits += 1
            self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
            return "runtime_cache", cached, 1.0, "runtime_cache_hit"

        # Level 1-7: Index lookup -> derived answer
        intent, parameters, confidence, source_level = self.lookup_fast(question, classification, field_kind)

        if intent:
            # Extract entity from question at resolution time
            entity = ""
            if intent in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
                entity = self._extract_skill_from_question(question)
                parameters = dict(parameters)
                parameters["skill"] = entity
            elif intent in ("COUNTRY_CODE", "WORK_AUTHORIZATION", "CURRENT_COUNTRY"):
                entity = self._extract_country_from_question(question)
                parameters = dict(parameters)
                parameters["country"] = entity
            elif intent in ("EMAIL", "PHONE", "FIRST_NAME", "LAST_NAME", "FULL_NAME", "LINKEDIN", "GITHUB", "PORTFOLIO"):
                # These are direct profile fact lookups - no entity needed
                pass

            derived = self.derived_engine.derive(intent, entity, parameters)
            if derived.success:
                # Option-aware formatting for select/radio
                formatted = self._format_for_field_kind(derived.value, field_kind, options)
                
                # Update runtime cache (bounded)
                if len(self._runtime_cache) >= self.MAX_RUNTIME_CACHE_SIZE:
                    # Simple eviction: clear half
                    keys_to_remove = list(self._runtime_cache.keys())[:self.MAX_RUNTIME_CACHE_SIZE // 2]
                    for k in keys_to_remove:
                        self._runtime_cache.pop(k, None)
                
                self._runtime_cache[cache_key] = formatted
                
                self._stats.derived_rule_success += 1
                self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
                return f"derived_rule:{derived.rule_id}", formatted, derived.confidence, derived.explanation
            else:
                self._stats.derived_rule_failure += 1

        self._stats.unresolved += 1
        self._stats.total_latency_ms += int((time.monotonic() - start_time) * 1000)
        return None, None, 0.0, "no_fast_match"

    def record_llm_fallback(self) -> None:
        """Record that LLM fallback was used."""
        self._stats.llm_fallbacks += 1

    def record_learning_event(self, event_type: str) -> None:
        """Record a learning event."""
        if event_type == "pattern_learned":
            self._stats.patterns_learned += 1
        elif event_type == "pattern_promoted":
            self._stats.patterns_promoted += 1
        elif event_type == "candidate_created":
            self._stats.candidates_created += 1
        elif event_type == "candidate_promoted":
            self._stats.candidates_promoted += 1

    def _format_for_field_kind(
        self,
        value: Any,
        field_kind: FieldKind | None,
        options: list[str] | None,
    ) -> str:
        if field_kind in (FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.RADIO) and options:
            value_str = str(value).lower().strip()
            for opt in options:
                opt_lower = str(opt).lower().strip()
                if value_str in opt_lower or opt_lower in value_str:
                    return opt
            # Try yes/no for boolean
            if value_str in ("yes", "true", "1"):
                for opt in options:
                    if str(opt).lower().strip() in ("yes", "true", "1"):
                        return opt
            if value_str in ("no", "false", "0"):
                for opt in options:
                    if str(opt).lower().strip() in ("no", "false", "0"):
                        return opt
        return str(value)

    def add_to_runtime_cache(self, question: str, field_kind: FieldKind | None, answer: str) -> None:
        cache_key = f"{self._normalize_question(question)}|{field_kind.value if field_kind else 'unknown'}"
        if len(self._runtime_cache) >= self.MAX_RUNTIME_CACHE_SIZE:
            keys_to_remove = list(self._runtime_cache.keys())[:self.MAX_RUNTIME_CACHE_SIZE // 2]
            for k in keys_to_remove:
                self._runtime_cache.pop(k, None)
        self._runtime_cache[cache_key] = answer

    def clear_runtime_cache(self) -> None:
        self._runtime_cache.clear()
        self._hot_cache.clear()
        self._hot_cache_order.clear()

    def add_mapping(self, mapping: SemanticMapping) -> None:
        """Add a new mapping to the index (for learning)."""
        if mapping.status != "authoritative":
            return

        # Get rule version for this mapping's intent
        rule = self.derived_engine.rule_engine.get_rule(mapping.intent)
        rule_version = rule.version if rule else 1

        entry = ResolutionIndexEntry(
            mapping_id=mapping.mapping_id,
            normalized_question=mapping.normalized_pattern,
            fingerprint=self._compute_fingerprint(mapping),
            intent=mapping.intent,
            entity=mapping.parameters.get("skill", mapping.parameters.get("country", "")),
            field_kind=mapping.field_kind,
            parameters=mapping.parameters,
            confidence=mapping.confidence,
            status=mapping.status,
            created_at=mapping.created_at,
            rule_version=rule_version,
        )

        # Check for mapping collisions - same fingerprint but different mapping_id
        collision = self._check_mapping_collision(entry)
        if collision:
            # Log collision but don't add the conflicting mapping
            import logging
            logging.warning(
                f"[resolution_index] MAPPING_CONFLICT: {mapping.mapping_id} conflicts with {collision.mapping_id} "
                f"(same fingerprint: {entry.fingerprint})"
            )
            # Could also store collision for later review
            self._record_mapping_conflict(mapping.mapping_id, collision.mapping_id, entry.fingerprint)
            return

        self._exact_index[mapping.normalized_pattern] = entry
        self._normalized_index.setdefault(mapping.normalized_pattern, []).append(entry)
        key = f"{mapping.intent}:{entry.entity}"
        self._intent_entity_index.setdefault(key, []).append(entry)
        if mapping.field_kind:
            self._field_kind_index.setdefault(mapping.field_kind, []).append(entry)

    def _check_mapping_collision(self, new_entry: ResolutionIndexEntry) -> ResolutionIndexEntry | None:
        """Check if a new mapping conflicts with existing ones."""
        # Check exact fingerprint match (same intent, entity_extractor, field_kind, parameters)
        existing = self._exact_index.get(new_entry.normalized_question)
        if existing and existing.mapping_id != new_entry.mapping_id:
            if existing.fingerprint == new_entry.fingerprint:
                return existing
        
        # Check intent+entity with different parameters (semantic collision)
        key = f"{new_entry.intent}:{new_entry.entity}"
        if key in self._intent_entity_index:
            for existing in self._intent_entity_index[key]:
                if existing.mapping_id != new_entry.mapping_id:
                    # Different parameters for same intent+entity
                    if existing.parameters != new_entry.parameters:
                        return existing
        return None

    def _record_mapping_conflict(self, mapping_id1: str, mapping_id2: str, fingerprint: str) -> None:
        """Record a mapping collision for audit."""
        if not hasattr(self, '_mapping_conflicts'):
            self._mapping_conflicts = []
        self._mapping_conflicts.append({
            "mapping_id_1": mapping_id1,
            "mapping_id_2": mapping_id2,
            "fingerprint": fingerprint,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })

    def get_stats(self) -> dict[str, Any]:
        """Get resolution statistics."""
        return self._stats.to_dict()

    def get_hot_mappings(self, limit: int = 20) -> list[ResolutionIndexEntry]:
        """Get most frequently used mappings from hot cache."""
        entries = list(self._hot_cache.values())
        entries.sort(key=lambda e: -e.usage_count)
        return entries[:limit]

    def invalidate_cache_for_mapping(self, mapping_id: str) -> None:
        """Invalidate caches when a mapping changes."""
        # Remove from runtime cache
        keys_to_remove = [k for k in self._runtime_cache if mapping_id in k]
        for k in keys_to_remove:
            self._runtime_cache.pop(k, None)
        
        # Remove from hot cache
        keys_to_remove = [k for k in self._hot_cache if self._hot_cache[k].mapping_id == mapping_id]
        for k in keys_to_remove:
            self._hot_cache.pop(k, None)
            if k in self._hot_cache_order:
                self._hot_cache_order.remove(k)

    def invalidate_cache_for_entity(self, entity: str) -> None:
        """Invalidate caches when an entity changes."""
        keys_to_remove = [k for k in self._runtime_cache if entity.lower() in k.lower()]
        for k in keys_to_remove:
            self._runtime_cache.pop(k, None)
        
        keys_to_remove = [k for k in self._hot_cache if entity.lower() in k.lower()]
        for k in keys_to_remove:
            self._hot_cache.pop(k, None)
            if k in self._hot_cache_order:
                self._hot_cache_order.remove(k)

    def invalidate_cache_for_rule(self, rule_id: str) -> None:
        """Invalidate caches when a rule changes."""
        # Could implement more granular invalidation if needed
        pass


def create_resolution_index(
    fact_store: FactStore,
    entity_registry: EntityRegistry,
    semantic_mapper: SemanticMapper,
    derived_engine: DerivedAnswerEngine,
) -> ResolutionIndex:
    index = ResolutionIndex(fact_store, entity_registry, semantic_mapper, derived_engine)
    index.build()
    return index