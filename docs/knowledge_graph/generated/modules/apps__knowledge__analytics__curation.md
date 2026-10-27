---
kind: source-module
source_path: apps/knowledge/analytics/curation.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: c690e774913e736655c1eee10e7031aa2f7b387c0a43bef2cbaea4442cd3d211
---

# apps/knowledge/analytics/curation.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/curation.py` (sha256 `c690e774913e7366…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/curation.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 21601 bytes |
| Source sha256 | `c690e774913e736655c1eee10e7031aa2f7b387c0a43bef2cbaea4442cd3d211` |

## Entry points

- `CurationMode` (public_class, line 19)
- `CurationAction` (public_class, line 27) — via `dataclass`
- `CurationPlan` (public_class, line 50) — via `dataclass`
- `CurationResult` (public_class, line 108) — via `dataclass`
- `CurationEngine` (public_class, line 130)
- `create_curation_engine` (public_function, line 511)

## Classes

- `CurationMode` (line 19) — inherits str, Enum — Curation operation modes.
- `CurationAction` (line 27) — A single curation action.
  - methods: `to_dict`
- `CurationPlan` (line 50) — A plan of curation actions.
  - methods: `__post_init__`, `to_dict`, `to_text`
- `CurationResult` (line 108) — Result of executing a curation plan.
  - methods: `__post_init__`, `to_dict`
- `CurationEngine` (line 130) — Engine for planning and executing knowledge curation.
  - methods: `__init__`, `create_plan`, `execute_plan`, `_create_backup`, `_execute_action`, `_execute_merge`, `_merge_mappings`, `_merge_patterns`, `_merge_aliases`, `_merge_option_semantics`, `_merge_facts`, `_execute_archive`, `_archive_legacy`, `_archive_candidates`, `_execute_rebuild_index`, `_execute_migrate`, `_execute_delete`, `_execute_promote`, `_execute_demote`

## Functions

- `create_curation_engine(core: KnowledgeCore)` (line 511) — Create a curation engine.

## Imports (first-party)

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__orphans|apps/knowledge/analytics/orphans.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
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

