---
kind: source-module
source_path: apps/discovery/ats/ashby.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: ee1003a3db4021df2a3c9a1bedf5c11cafaf9ba7a21f9d9603f76f02bc3c4790
---

# apps/discovery/ats/ashby.py

> Ashby provider. Official interface (verified against the Ashby public Job Posting API docs — ``GET https://api.ashbyhq.com/posting-api/job-board/{BOARD}``): GET https://api.ashbyhq.com/posting-api/job-board/{BOARD_NAME}?includeCompensation=true - Public: no authentication. - No pagination: one response carries all published jobs. - Job fields: id, title, location, secondaryLocations[{location}],…

Generated structural note. Source file is authoritative: `apps/discovery/ats/ashby.py` (sha256 `ee1003a3db4021df…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/ashby.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9618 bytes |
| Source sha256 | `ee1003a3db4021df2a3c9a1bedf5c11cafaf9ba7a21f9d9603f76f02bc3c4790` |

## Entry points

- `AshbyProvider` (public_class, line 111) — via `register_ats_provider('ashby')`
- `AshbyProvider` (registered, line 111) — via `register_ats_provider('ashby')`

## Classes

- `AshbyProvider` (line 111) — inherits ATSProvider
  - methods: `discover_jobs`, `normalize_posting`

## Functions

- `_strip_html(text: str | None)` (line 44)
- `_locations(posting: dict[str, Any])` (line 52)
- `_salary_from_posting(posting: dict[str, Any])` (line 66) — Extract (min, max, currency) from Ashby compensation layouts.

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
- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `static_import`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `test_reference`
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

