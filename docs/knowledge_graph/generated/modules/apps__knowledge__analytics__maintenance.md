---
kind: source-module
source_path: apps/knowledge/analytics/maintenance.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: c2dacf3268b901b2600abf2ee1ea6142c35b0360471359f45cb3d468d3c384ad
---

# apps/knowledge/analytics/maintenance.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/maintenance.py` (sha256 `c2dacf3268b901b2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/maintenance.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9701 bytes |
| Source sha256 | `c2dacf3268b901b2600abf2ee1ea6142c35b0360471359f45cb3d468d3c384ad` |

## Entry points

- `MaintenanceMode` (public_class, line 17)
- `MaintenanceResult` (public_class, line 25) — via `dataclass`
- `MaintenanceRunner` (public_class, line 131)
- `create_maintenance_runner` (public_function, line 225)

## Classes

- `MaintenanceMode` (line 17) — inherits str, Enum — Maintenance operation modes.
- `MaintenanceResult` (line 25) — Result of a maintenance run.
  - methods: `to_dict`, `to_text`
- `MaintenanceRunner` (line 131) — Runs periodic knowledge maintenance operations.
  - methods: `__init__`, `run_maintenance`, `run_analyze_only`, `run_safe_cleanup`, `run_full_curate`

## Functions

- `create_maintenance_runner(core: KnowledgeCore)` (line 225) — Create a maintenance runner.

## Imports (first-party)

- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__schema|apps/knowledge/analytics/schema.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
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

