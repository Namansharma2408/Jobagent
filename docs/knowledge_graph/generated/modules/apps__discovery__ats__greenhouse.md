---
kind: source-module
source_path: apps/discovery/ats/greenhouse.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: caa6b52bbfa6d29574126e227caf7cec8642e84b2c6573f3b97eda607c0238e1
---

# apps/discovery/ats/greenhouse.py

> Greenhouse provider. Official interface (verified against the current Greenhouse Job Board API docs at https://developers.greenhouse.io/job-board.html): GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true - Public: no authentication for GET endpoints. - No pagination: a single response carries ``jobs`` + ``meta.total``. - List fields: id, title, absolute_url, location{n…

Generated structural note. Source file is authoritative: `apps/discovery/ats/greenhouse.py` (sha256 `caa6b52bbfa6d295…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/greenhouse.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8649 bytes |
| Source sha256 | `caa6b52bbfa6d29574126e227caf7cec8642e84b2c6573f3b97eda607c0238e1` |

## Entry points

- `GreenhouseProvider` (public_class, line 104) — via `register_ats_provider('greenhouse')`
- `GreenhouseProvider` (registered, line 104) — via `register_ats_provider('greenhouse')`

## Classes

- `GreenhouseProvider` (line 104) — inherits ATSProvider
  - methods: `discover_jobs`, `normalize_posting`

## Functions

- `_strip_html(text: str | None)` (line 40)
- `_location_names(posting: dict[str, Any])` (line 48)
- `_is_remote(location: str)` (line 73)
- `_pay_from_ranges(ranges: Any)` (line 82) — Parse Greenhouse pay_input_ranges (cents) if present.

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
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `static_import`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `test_reference`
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

