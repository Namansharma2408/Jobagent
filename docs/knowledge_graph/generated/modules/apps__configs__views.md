---
kind: source-module
source_path: apps/configs/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: 43a1b9e0c612a10350f8a1c142da4d99115e88f1401399cac1636f901cd843c2
---

# apps/configs/views.py

> Config CRUD: search, ATS, profile, career pages, knowledge base. Faithful port of the FastAPI ``/api/config/*`` endpoints, including the unknown-key preservation on PUT, provider whitelists, the comment-preserving career_pages.txt editor, and knowledge.json upsert/delete semantics.

Generated structural note. Source file is authoritative: `apps/configs/views.py` (sha256 `43a1b9e0c612a103…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/views.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16371 bytes |
| Source sha256 | `43a1b9e0c612a10350f8a1c142da4d99115e88f1401399cac1636f901cd843c2` |

## Entry points

- `get_search_config` (public_function, line 47) — via `require_GET,api`
- `get_search_config` (registered, line 47) — via `api`
- `put_search_config` (public_function, line 81) — via `csrf_exempt,require_http_methods(['PUT']),api`
- `put_search_config` (registered, line 81) — via `require_http_methods(['PUT'])`
- `put_search_config` (registered, line 81) — via `api`
- `get_ats_config` (public_function, line 149) — via `require_GET,api`
- `get_ats_config` (registered, line 149) — via `api`
- `put_ats_config` (public_function, line 161) — via `csrf_exempt,require_http_methods(['PUT']),api`
- `put_ats_config` (registered, line 161) — via `require_http_methods(['PUT'])`
- `put_ats_config` (registered, line 161) — via `api`
- `get_profile` (public_function, line 179) — via `require_GET,api`
- `get_profile` (registered, line 179) — via `api`
- `put_profile` (public_function, line 252) — via `csrf_exempt,require_http_methods(['PUT']),api`
- `put_profile` (registered, line 252) — via `require_http_methods(['PUT'])`
- `put_profile` (registered, line 252) — via `api`
- `get_career_pages` (public_function, line 297) — via `require_GET,api`
- `get_career_pages` (registered, line 297) — via `api`
- `add_career_page` (public_function, line 306) — via `csrf_exempt,require_http_methods(['POST']),api`
- `add_career_page` (registered, line 306) — via `require_http_methods(['POST'])`
- `add_career_page` (registered, line 306) — via `api`
- `delete_career_page` (public_function, line 334) — via `csrf_exempt,require_http_methods(['DELETE']),api`
- `delete_career_page` (registered, line 334) — via `require_http_methods(['DELETE'])`
- `delete_career_page` (registered, line 334) — via `api`
- `get_knowledge` (public_function, line 372) — via `require_GET,api`
- `get_knowledge` (registered, line 372) — via `api`
- `upsert_knowledge` (public_function, line 412) — via `csrf_exempt,require_http_methods(['PUT']),api`
- `upsert_knowledge` (registered, line 412) — via `require_http_methods(['PUT'])`
- `upsert_knowledge` (registered, line 412) — via `api`
- `delete_knowledge` (public_function, line 463) — via `csrf_exempt,require_http_methods(['DELETE']),api`
- `delete_knowledge` (registered, line 463) — via `require_http_methods(['DELETE'])`
- `delete_knowledge` (registered, line 463) — via `api`

## Classes

- None.

## Functions

- `_read_json_config(name: str)` (line 24)
- `_write_json_config(name: str, data: dict)` (line 34)
- `get_search_config(request: HttpRequest)` (line 47)
- `put_search_config(request: HttpRequest)` (line 81)
- `get_ats_config(request: HttpRequest)` (line 149)
- `put_ats_config(request: HttpRequest)` (line 161)
- `get_profile(request: HttpRequest)` (line 179)
- `_sync_profile_to_canonical(payload: dict)` (line 196) — Dual-write dashboard profile edits into canonical DB facts.
- `put_profile(request: HttpRequest)` (line 252)
- `_parse_career_pages()` (line 268) — Return entries preserving comments: [{type: comment|url|blank, text}].
- `get_career_pages(request: HttpRequest)` (line 297)
- `add_career_page(request: HttpRequest)` (line 306)
- `delete_career_page(request: HttpRequest)` (line 334)
- `get_knowledge(request: HttpRequest)` (line 372)
- `upsert_knowledge(request: HttpRequest)` (line 412)
- `delete_knowledge(request: HttpRequest)` (line 463)

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`
- [[apps__profile__aliases|apps/profile/aliases.py]] — evidence: `static_import`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `static_import`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[apps__profile__validation|apps/profile/validation.py]] — evidence: `static_import`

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

