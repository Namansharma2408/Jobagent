---
kind: source-module
source_path: apps/knowledge/learning/learning_pipeline.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 671096fc85121753949d170884b9e0879a6edd19e655f0afe96186a05c8fcb54
---

# apps/knowledge/learning/learning_pipeline.py

Generated structural note. Source file is authoritative: `apps/knowledge/learning/learning_pipeline.py` (sha256 `671096fc85121753…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/learning/learning_pipeline.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24482 bytes |
| Source sha256 | `671096fc85121753949d170884b9e0879a6edd19e655f0afe96186a05c8fcb54` |

## Entry points

- `CandidateMapping` (public_class, line 21) — via `dataclass`
- `PromotionPolicy` (public_class, line 80)
- `LearningPipeline` (public_class, line 139)
- `create_learning_pipeline` (public_function, line 617)

## Classes

- `CandidateMapping` (line 21) — A candidate mapping awaiting promotion.
  - methods: `to_semantic_mapping`, `_infer_extractor`, `touch`, `is_stale`
- `PromotionPolicy` (line 80) — Policy for promoting candidate mappings to authoritative. Requirements: - Deterministic evidence (rule evaluation succeeded) - Validated output (matches expected format/options) - Consistent repeated…
  - methods: `__init__`, `should_promote`, `should_demote`
- `LearningPipeline` (line 139) — Self-learning pipeline for discovering and promoting semantic mappings. Flow: UNKNOWN QUESTION -> DEEP RESOLUTION -> VALIDATED MAPPING -> CANDIDATE -> PROMOTION -> FAST INDEX
  - methods: `__init__`, `process_unknown_question`, `_find_equivalent_candidate`, `_params_equivalent`, `_update_candidate_with_validation`, `record_validation`, `_promote_candidate`, `_candidate_to_concept`, `_demote_candidate`, `record_resolution_outcome`, `_track_missing_rule_or_fact`, `_infer_missing_fact`, `discover_missing_entity`, `promote_entity_candidate`, `cleanup_stale_candidates`, `_enforce_candidate_limit`, `get_candidate`, `get_all_candidates`, `find_candidate_for_question`, `get_rule_candidates`, `get_entity_candidates`, `get_fact_requirements`, `get_stats`, `_normalize`

## Functions

- `create_learning_pipeline(fact_store: FactStore, semantic_mapper: SemanticMapper, derived_engine: DerivedAnswerEngine, resolution_index: ResolutionIndex)` (line 617)

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__learning__init|apps/knowledge/learning/__init__.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

