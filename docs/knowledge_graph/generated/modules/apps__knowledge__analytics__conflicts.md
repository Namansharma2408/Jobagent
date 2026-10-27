---
kind: source-module
source_path: apps/knowledge/analytics/conflicts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 8c27dfdfed585f4359e84cab13a94154fc2f8a1c6ee72e0f8fc518eaffc8575a
---

# apps/knowledge/analytics/conflicts.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/conflicts.py` (sha256 `8c27dfdfed585f43…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/conflicts.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16150 bytes |
| Source sha256 | `8c27dfdfed585f4359e84cab13a94154fc2f8a1c6ee72e0f8fc518eaffc8575a` |

## Entry points

- `ConflictRecord` (public_class, line 14) — via `dataclass`
- `ConflictDetector` (public_class, line 32)
- `create_conflict_detector` (public_function, line 373)

## Classes

- `ConflictRecord` (line 14) — A detected conflict in the knowledge base.
  - methods: `to_dict`
- `ConflictDetector` (line 32) — Detects conflicts across all knowledge types.
  - methods: `__init__`, `find_all_conflicts`, `_find_mapping_conflicts`, `_find_fact_conflicts`, `_find_rule_conflicts`, `_infer_rule_concept`, `_rules_potentially_conflict`, `_find_option_semantic_conflicts`, `_find_entity_conflicts`

## Functions

- `create_conflict_detector(core: KnowledgeCore)` (line 373) — Create a conflict detector.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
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

