---
kind: source-module
source_path: apps/knowledge/analytics/quality.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: b0dbf2ecbbe61cb8e1427b784858cd1f46284f6946f5a792d59025fd60ed6fa3
---

# apps/knowledge/analytics/quality.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/quality.py` (sha256 `b0dbf2ecbbe61cb8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/quality.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17991 bytes |
| Source sha256 | `b0dbf2ecbbe61cb8e1427b784858cd1f46284f6946f5a792d59025fd60ed6fa3` |

## Entry points

- `QualityScore` (public_class, line 16) — via `dataclass`
- `QualityClass` (public_class, line 29)
- `QualityScorer` (public_class, line 40)
- `create_quality_scorer` (public_function, line 500)

## Classes

- `QualityScore` (line 16) — Quality score for a knowledge item.
  - methods: `__post_init__`
- `QualityClass` (line 29) — Quality classification constants.
- `QualityScorer` (line 40) — Scores knowledge items for quality and classifies them.
  - methods: `__init__`, `score_all`, `_score_mapping`, `_score_pattern`, `_score_cluster`, `_score_option_semantic`, `_score_fact`, `_score_entity`, `_score_candidate`, `_compute_recency_factor`, `_classify_from_score`, `get_quality_distribution`, `get_items_by_class`

## Functions

- `create_quality_scorer(core: KnowledgeCore)` (line 500) — Create a quality scorer.

## Imports (first-party)

- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

