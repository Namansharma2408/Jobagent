---
kind: source-module
source_path: apps/runs/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: runs
language: python
extraction: exact
sha256: dd12de49dc4d277140414c5b7397c61487568efd9d3df16bd718dbc59848ffbe
---

# apps/runs/views.py

> Agent run control: start, stop, status. Port of the FastAPI ``/api/run/*`` endpoints. A module-level :class:`RunState` singleton guarded by a lock tracks the spawned agent process; logs stream to ``logs/run_dashboard_<ts>.log``.

Generated structural note. Source file is authoritative: `apps/runs/views.py` (sha256 `dd12de49dc4d2771…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/runs/views.py` |
| Subsystem | `runs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9165 bytes |
| Source sha256 | `dd12de49dc4d277140414c5b7397c61487568efd9d3df16bd718dbc59848ffbe` |

## Entry points

- `RunState` (public_class, line 26)
- `RunForm` (public_class, line 37)
- `run_start` (public_function, line 136) — via `csrf_exempt,api`
- `run_start` (registered, line 136) — via `api`
- `run_stop` (public_function, line 195) — via `csrf_exempt,api`
- `run_stop` (registered, line 195) — via `api`
- `run_status` (public_function, line 214) — via `api`
- `run_status` (registered, line 214) — via `api`

## Classes

- `RunState` (line 26)
  - methods: `__init__`
- `RunForm` (line 37) — inherits forms.Form
  - methods: `__init__`, `clean_boards`, `clean_limit`, `to_api_payload`

## Functions

- `_run_log_path()` (line 94)
- `_build_command(payload: dict)` (line 100)
- `run_start(request: HttpRequest)` (line 136)
- `run_stop(request: HttpRequest)` (line 195)
- `run_status(request: HttpRequest)` (line 214)

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

