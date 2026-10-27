---
kind: source-module
source_path: apps/knowledge/core.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: de519bd143870a6fe7edc3d5528360e13d8c9257250be552a3662268a2c98268
---

# apps/knowledge/core.py

Generated structural note. Source file is authoritative: `apps/knowledge/core.py` (sha256 `de519bd143870a6f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/core.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24076 bytes |
| Source sha256 | `de519bd143870a6fe7edc3d5528360e13d8c9257250be552a3662268a2c98268` |

## Entry points

- `KnowledgeCore` (public_class, line 49)
- `get_knowledge_core` (public_function, line 627)

## Classes

- `KnowledgeCore` (line 49) — Unified knowledge core integrating: - Canonical Fact Store - Entity Registry - Rule Engine - Derived Answer Engine - Semantic Mapper - Resolution Index - Learning Pipeline - Legacy KnowledgeStore com…
  - methods: `__init__`, `initialize`, `resolve_question`, `learn_from_resolution`, `record_learning_validation`, `get_fact`, `set_fact`, `add_entity_alias`, `migrate_legacy_knowledge`, `learn_question_pattern`, `get_learning_stats`, `promote_semantic_cluster`, `learn_option_semantic`, `resolve_option_semantic`, `promote_option_semantic`, `get_hot_patterns`, `get_hot_mappings`, `cleanup_stale_candidates`, `get_missing_rule_candidates`, `get_missing_entity_candidates`, `get_missing_fact_requirements`, `promote_entity_candidate`, `record_resolution_outcome`, `invalidate_caches_for_mapping`, `invalidate_caches_for_entity`, `get_all_question_patterns`, `get_all_semantic_clusters`, `get_all_option_semantics`, `get_all_candidates`, `discover_missing_entity`, `get_knowledge_inventory`, `get_health_report`, `find_duplicates`, `find_conflicts`, `analyze_legacy`, `get_usage_analysis`, `get_quality_scores`, `create_curation_plan`, `execute_curation_plan`, `check_schema`, `run_migrations`, `check_indexes`, `rebuild_indexes`, `find_orphans`, `create_snapshot`, `list_snapshots`, `diff_snapshots`, `rollback_snapshot`, `analyze_drift`, `check_drift_alerts`, `get_resolution_distribution`, `analyze_gaps`, `get_roi_report`, `run_maintenance`, `get_analytics_cli`

## Functions

- `get_knowledge_core(facts_path: str | Path='config/facts.json', knowledge_path: str | Path='config/knowledge.json', profile_path: str | Path='config/profile.json')` (line 627)

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__orphans|apps/knowledge/analytics/orphans.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__schema|apps/knowledge/analytics/schema.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__orphans|apps/knowledge/analytics/orphans.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__schema|apps/knowledge/analytics/schema.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/facts.json`
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

