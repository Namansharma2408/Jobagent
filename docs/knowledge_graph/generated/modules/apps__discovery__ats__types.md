---
kind: source-module
source_path: apps/discovery/ats/types.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: af8ea1a6238f60e405fca99337263cf17894c3c3712c94ee97c7320780a10609
---

# apps/discovery/ats/types.py

> Shared types for the ATS discovery layer.

Generated structural note. Source file is authoritative: `apps/discovery/ats/types.py` (sha256 `af8ea1a6238f60e4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/types.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3652 bytes |
| Source sha256 | `af8ea1a6238f60e405fca99337263cf17894c3c3712c94ee97c7320780a10609` |

## Entry points

- `ATSCompany` (public_class, line 10) — via `dataclass(frozen=True)`
- `ATSMetrics` (public_class, line 21) — via `dataclass`
- `ATSError` (public_class, line 62)
- `ATSConfigurationError` (public_class, line 81)
- `ATSAuthorizationError` (public_class, line 88)
- `ATSTransientError` (public_class, line 102)
- `ATSRateLimited` (public_class, line 109)
- `ATSFetchResult` (public_class, line 114) — via `dataclass`

## Classes

- `ATSCompany` (line 10) — Which ATS a company uses. Mirrors the future ``ATSCompany`` model.
- `ATSMetrics` (line 21) — Per-run counters for one provider (or a whole discovery run).
  - methods: `average_request_ms`, `to_dict`
- `ATSError` (line 62) — inherits RuntimeError — Base class for provider-specific failures.
  - methods: `__init__`
- `ATSConfigurationError` (line 81) — inherits ATSError — Invalid board/company identifier (HTTP 404, bad payload shape).
  - methods: `__init__`
- `ATSAuthorizationError` (line 88) — inherits ATSError — The provider/source is not authorized to be queried at all. Distinct from :class:`ATSConfigurationError` (wrong board token) and from transient failures (timeout / 5xx / 429): no retry, wait or confi…
  - methods: `__init__`
- `ATSTransientError` (line 102) — inherits ATSError — Timeout / connection / HTTP 5xx / HTTP 429. Safe to retry.
  - methods: `__init__`
- `ATSRateLimited` (line 109) — inherits ATSTransientError — HTTP 429. Caller should honor ``retry_after`` before retrying.
- `ATSFetchResult` (line 114)

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__companies|apps/discovery/ats/companies.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__http|apps/discovery/ats/http.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__ats_discover|apps/discovery/management/commands/ats_discover.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `static_import`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `test_reference`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `test_reference`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

