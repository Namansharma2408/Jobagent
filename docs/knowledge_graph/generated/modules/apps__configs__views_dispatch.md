---
kind: source-module
source_path: apps/configs/views_dispatch.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: d9e21ba55792ccbd4a84dcdfcd7bbe9e3134a3017a67414e510a9f6a43b8008f
---

# apps/configs/views_dispatch.py

> Method-dispatching views for endpoints that mix GET and mutations. Django paths are method-agnostic, so these small dispatchers route PUT/DELETE to the implementations in ``views.py`` while keeping the legacy URL shapes (``PUT /api/config/search`` etc.).

Generated structural note. Source file is authoritative: `apps/configs/views_dispatch.py` (sha256 `d9e21ba55792ccbd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/views_dispatch.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1503 bytes |
| Source sha256 | `d9e21ba55792ccbd4a84dcdfcd7bbe9e3134a3017a67414e510a9f6a43b8008f` |

## Entry points

- `put_search_config` (public_function, line 19) — via `csrf_exempt,require_http_methods(['PUT'])`
- `put_search_config` (registered, line 19) — via `require_http_methods(['PUT'])`
- `put_ats_config` (public_function, line 25) — via `csrf_exempt,require_http_methods(['PUT'])`
- `put_ats_config` (registered, line 25) — via `require_http_methods(['PUT'])`
- `put_profile` (public_function, line 31) — via `csrf_exempt,require_http_methods(['PUT'])`
- `put_profile` (registered, line 31) — via `require_http_methods(['PUT'])`
- `post_career_pages` (public_function, line 37) — via `csrf_exempt,require_http_methods(['POST'])`
- `post_career_pages` (registered, line 37) — via `require_http_methods(['POST'])`
- `delete_career_pages` (public_function, line 43) — via `csrf_exempt,require_http_methods(['DELETE'])`
- `delete_career_pages` (registered, line 43) — via `require_http_methods(['DELETE'])`
- `put_knowledge` (public_function, line 49) — via `csrf_exempt,require_http_methods(['PUT'])`
- `put_knowledge` (registered, line 49) — via `require_http_methods(['PUT'])`
- `delete_knowledge` (public_function, line 55) — via `csrf_exempt,require_http_methods(['DELETE'])`
- `delete_knowledge` (registered, line 55) — via `require_http_methods(['DELETE'])`

## Classes

- None.

## Functions

- `put_search_config(request: HttpRequest)` (line 19)
- `put_ats_config(request: HttpRequest)` (line 25)
- `put_profile(request: HttpRequest)` (line 31)
- `post_career_pages(request: HttpRequest)` (line 37)
- `delete_career_pages(request: HttpRequest)` (line 43)
- `put_knowledge(request: HttpRequest)` (line 49)
- `delete_knowledge(request: HttpRequest)` (line 55)

## Imports (first-party)

- apps/configs/__init__.py — evidence: `static_import`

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

