---
kind: source-module
source_path: apps/discovery/ats/lever.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: f2569681388be35b675cc2646b85c76f71435f234a6321f48f78c467bd7d444d
---

# apps/discovery/ats/lever.py

> Lever provider. Official interface (verified against Lever's official Postings API docs at https://github.com/Lever/postings-api): GET https://api.lever.co/v0/postings/{SITE}?mode=json&skip=X&limit=Y GET https://api.eu.lever.co/v0/postings/{SITE}?mode=json (EU instance) - Public: no authentication for GET list/detail. - Paginated via ``skip``/``limit``; single posting via ``GET /v0/postings/{SITE…

Generated structural note. Source file is authoritative: `apps/discovery/ats/lever.py` (sha256 `f2569681388be35b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/lever.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8823 bytes |
| Source sha256 | `f2569681388be35b675cc2646b85c76f71435f234a6321f48f78c467bd7d444d` |

## Entry points

- `LeverProvider` (public_class, line 72) — via `register_ats_provider('lever')`
- `LeverProvider` (registered, line 72) — via `register_ats_provider('lever')`

## Classes

- `LeverProvider` (line 72) — inherits ATSProvider
  - methods: `discover_jobs`, `_fetch_all_pages`, `_paginate`, `normalize_posting`

## Functions

- `_strip_html(text: str | None)` (line 44)
- `_locations(categories: dict[str, Any])` (line 52)
- `_is_remote(location: str, workplace: str | None)` (line 63)

## Imports (first-party)

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__http|apps/discovery/ats/http.py]] — evidence: `static_import`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `static_import`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `test_reference`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

