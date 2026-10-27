---
kind: source-module
source_path: apps/knowledge/analytics/indexes.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: c963edb175d93003511c8bd7340d557c6ef794f6683d075d3610b74a5379538f
---

# apps/knowledge/analytics/indexes.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/indexes.py` (sha256 `c963edb175d93003…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/indexes.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5729 bytes |
| Source sha256 | `c963edb175d93003511c8bd7340d557c6ef794f6683d075d3610b74a5379538f` |

## Entry points

- `IndexHealthReport` (public_class, line 10) — via `dataclass`
- `IndexHealthChecker` (public_class, line 34)
- `create_index_checker` (public_function, line 134)

## Classes

- `IndexHealthReport` (line 10) — Report on index health.
  - methods: `to_dict`
- `IndexHealthChecker` (line 34) — Checks health of resolution indexes against source data.
  - methods: `__init__`, `check_index_health`, `rebuild_indexes`

## Functions

- `create_index_checker(core: KnowledgeCore)` (line 134) — Create an index health checker.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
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

