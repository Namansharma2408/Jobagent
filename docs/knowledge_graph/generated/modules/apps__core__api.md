---
kind: source-module
source_path: apps/core/api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: 3f765063a0d71b83e662dc8fbf26947bd4559d25c06b3e47ccb2543a45fdbce3
---

# apps/core/api.py

> Small API utilities shared by the dashboard-layer apps. ``api`` decorates JSON views so they can raise :class:`ApiError` and get FastAPI-style JSON error bodies (``{"detail": ...}``) without repeating try/except blocks everywhere.

Generated structural note. Source file is authoritative: `apps/core/api.py` (sha256 `3f765063a0d71b83…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/api.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5188 bytes |
| Source sha256 | `3f765063a0d71b83e662dc8fbf26947bd4559d25c06b3e47ccb2543a45fdbce3` |

## Entry points

- `ApiError` (public_class, line 23)
- `api` (public_function, line 32)
- `dispatch_methods` (public_function, line 45)
- `body_json` (public_function, line 69)
- `query_int` (public_function, line 77)
- `query_str` (public_function, line 98)
- `utc_now_iso` (public_function, line 103)
- `iso_from_timestamp` (public_function, line 107)
- `parse_ts` (public_function, line 113)
- `read_json_list` (public_function, line 120)
- `backup_and_write` (public_function, line 133)
- `read_log_tail` (public_function, line 150)

## Classes

- `ApiError` (line 23) — inherits Exception — Raise inside an ``@api``-decorated view to return a JSON error.
  - methods: `__init__`

## Functions

- `api(fn: Callable)` (line 32) — Wrap a view: catch ApiError, always return an HttpResponse.
- `dispatch_methods(methods: dict[str, Callable])` (line 45) — Route one URL path to different views by HTTP method. ``methods`` maps uppercase verbs (GET/POST/PUT/DELETE) to already ``@api``-decorated views; unmatched verbs get a 405 JSON error with an Allow he…
- `body_json(request: HttpRequest)` (line 69) — Parse the request body as JSON; raise ApiError on garbage.
- `query_int(request: HttpRequest, name: str, default: int, ge: int | None=None, le: int | None=None)` (line 77)
- `query_str(request: HttpRequest, name: str)` (line 98)
- `utc_now_iso()` (line 103)
- `iso_from_timestamp(ts: float | None)` (line 107)
- `parse_ts(value: str)` (line 113)
- `read_json_list(path: Path)` (line 120) — Tolerant loader for JSON-array log files (applied/outreach).
- `backup_and_write(path: Path, content: str)` (line 133) — Backup then atomically replace ``path``; returns the backup name.
- `read_log_tail(path: Path, lines: int, error_scan_limit: int | None, max_error_lines: int)` (line 150) — Return ``(tail, error_lines)`` for a log file. ``error_scan_limit`` bounds how much of the file is scanned for error lines (None = whole file); ``max_error_lines`` caps how many are returned.

## Imports (first-party)

- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`

## Dependents

- [[apps__analytics__views|apps/analytics/views.py]] — evidence: `static_import`
- [[apps__configs__urls|apps/configs/urls.py]] — evidence: `static_import`
- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__questions__api|apps/questions/api.py]] — evidence: `static_import`
- [[apps__questions__hitl|apps/questions/hitl.py]] — evidence: `static_import`
- [[apps__questions__urls_api|apps/questions/urls_api.py]] — evidence: `static_import`
- [[apps__runs__views|apps/runs/views.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

