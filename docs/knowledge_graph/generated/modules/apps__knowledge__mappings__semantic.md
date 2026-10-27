---
kind: source-module
source_path: apps/knowledge/mappings/semantic.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 8064b5dedbb876ff837077ca3bd2ba21e117face3029061cc0b67bbf181be1cc
---

# apps/knowledge/mappings/semantic.py

Generated structural note. Source file is authoritative: `apps/knowledge/mappings/semantic.py` (sha256 `8064b5dedbb876ff…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/mappings/semantic.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 29267 bytes |
| Source sha256 | `8064b5dedbb876ff837077ca3bd2ba21e117face3029061cc0b67bbf181be1cc` |

## Entry points

- `QuestionConcept` (public_class, line 14) — via `dataclass`
- `SemanticMapping` (public_class, line 31) — via `dataclass`
- `ParameterExtractor` (public_class, line 77)
- `SemanticMapper` (public_class, line 245)
- `create_semantic_mapper` (public_function, line 688)
- `get_semantic_mapper` (public_function, line 697)

## Classes

- `QuestionConcept` (line 14) — Represents a classified question concept with extracted parameters.
- `SemanticMapping` (line 31) — A learned or built-in mapping from question pattern to concept.
  - methods: `to_dict`, `from_dict`
- `ParameterExtractor` (line 77) — Extracts entities and parameters from classified questions.
  - methods: `__init__`, `extract`, `_category_to_concept`, `category_to_concept`, `_extract_skill`, `_extract_country`, `_extract_number`
- `SemanticMapper` (line 245) — Maps questions to semantic concepts using deterministic classification and learned mappings.
  - methods: `__init__`, `initialize`, `category_to_concept`, `_create_builtin_mappings`, `_normalize`, `map_question`, `add_learned_mapping`, `get_learned_mapping`, `promote_mapping`, `suspend_mapping`, `record_usage`, `all_mappings`, `learn_pattern`, `_infer_entity_slot`, `_find_matching_pattern`, `_try_generalize_pattern`, `match_pattern`, `get_pattern`, `all_patterns`, `get_cluster`, `all_clusters`, `promote_cluster`, `learn_option_semantic`, `resolve_option_semantic`, `promote_option_semantic`, `get_hot_patterns`, `get_learning_stats`, `_calculate_success_rate`

## Functions

- `create_semantic_mapper(entity_registry: EntityRegistry | None=None)` (line 688)
- `get_semantic_mapper()` (line 697)

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__init|apps/knowledge/mappings/__init__.py]] — evidence: `static_import`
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

