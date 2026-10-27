---
kind: source-module
source_path: apps/analytics/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: analytics
language: python
extraction: exact
sha256: fa4ed6357ad14532f477b39ed98122f5638574e7647b67cf64866e7632e327c8
---

# apps/analytics/views.py

> Analytics and log endpoints. Port of the FastAPI ``/api/summary``, ``/api/applications``, ``/api/outreach/*``, ``/api/errors``, ``/api/logs``, and ``/api/logs/tail`` endpoints over ``data/applied_jobs.json`` and ``data/outreach_log.json``.

Generated structural note. Source file is authoritative: `apps/analytics/views.py` (sha256 `fa4ed6357ad14532…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/analytics/views.py` |
| Subsystem | `analytics` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10680 bytes |
| Source sha256 | `fa4ed6357ad14532f477b39ed98122f5638574e7647b67cf64866e7632e327c8` |

## Entry points

- `summary` (public_function, line 44) — via `api`
- `summary` (registered, line 44) — via `api`
- `applications_view` (public_function, line 126) — via `api`
- `applications_view` (registered, line 126) — via `api`
- `outreach_summary` (public_function, line 149) — via `api`
- `outreach_summary` (registered, line 149) — via `api`
- `outreach_contacts` (public_function, line 204) — via `api`
- `outreach_contacts` (registered, line 204) — via `api`
- `errors_view` (public_function, line 227) — via `api`
- `errors_view` (registered, line 227) — via `api`
- `list_logs` (public_function, line 264) — via `api`
- `list_logs` (registered, line 264) — via `api`
- `tail_log` (public_function, line 283) — via `api`
- `tail_log` (registered, line 283) — via `api`

## Classes

- None.

## Functions

- `_load_entries()` (line 35)
- `_load_outreach_entries()` (line 39)
- `summary(request: HttpRequest)` (line 44)
- `applications_view(request: HttpRequest)` (line 126)
- `outreach_summary(request: HttpRequest)` (line 149)
- `outreach_contacts(request: HttpRequest)` (line 204)
- `errors_view(request: HttpRequest)` (line 227)
- `list_logs(request: HttpRequest)` (line 264)
- `tail_log(request: HttpRequest)` (line 283)

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__core__errors|apps/core/errors.py]] — evidence: `static_import`
- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`

## Dependents

- [[apps__analytics__urls|apps/analytics/urls.py]] — evidence: `static_import`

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

