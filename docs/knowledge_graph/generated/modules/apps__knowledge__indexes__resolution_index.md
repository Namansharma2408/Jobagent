---
kind: source-module
source_path: apps/knowledge/indexes/resolution_index.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 6b5d10e60256f049d80e9ed93b741485fa1572207d732fe373fb1d3c70b4ce2d
---

# apps/knowledge/indexes/resolution_index.py

Generated structural note. Source file is authoritative: `apps/knowledge/indexes/resolution_index.py` (sha256 `6b5d10e60256f049…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/indexes/resolution_index.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 31386 bytes |
| Source sha256 | `6b5d10e60256f049d80e9ed93b741485fa1572207d732fe373fb1d3c70b4ce2d` |

## Entry points

- `ResolutionIndexEntry` (public_class, line 18) — via `dataclass`
- `ResolutionStats` (public_class, line 38) — via `dataclass`
- `ResolutionIndex` (public_class, line 92)
- `create_resolution_index` (public_function, line 680)

## Classes

- `ResolutionIndexEntry` (line 18) — An entry in the fast resolution index.
- `ResolutionStats` (line 38) — Resolution statistics.
  - methods: `hit_rate`, `derived_success_rate`, `to_dict`
- `ResolutionIndex` (line 92) — Multi-level fast resolution index. Level 0: Exact runtime cache (per-application) Level 1: Canonical semantic mapping -> deterministic rule Level 2: Question patterns (parameterized) Level 3: Alias/c…
  - methods: `__init__`, `build`, `_compute_fingerprint`, `_normalize_question`, `lookup_fast`, `_match_question_patterns`, `_maybe_promote_to_hot`, `_add_to_hot_cache`, `_update_hot_cache_lru`, `_extract_skill_from_question`, `_extract_country_from_question`, `resolve`, `record_llm_fallback`, `record_learning_event`, `_format_for_field_kind`, `add_to_runtime_cache`, `clear_runtime_cache`, `add_mapping`, `_check_mapping_collision`, `_record_mapping_conflict`, `get_stats`, `get_hot_mappings`, `invalidate_cache_for_mapping`, `invalidate_cache_for_entity`, `invalidate_cache_for_rule`

## Functions

- `create_resolution_index(fact_store: FactStore, entity_registry: EntityRegistry, semantic_mapper: SemanticMapper, derived_engine: DerivedAnswerEngine)` (line 680)

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__init|apps/knowledge/indexes/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

