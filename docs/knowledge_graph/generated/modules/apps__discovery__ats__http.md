---
kind: source-module
source_path: apps/discovery/ats/http.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 53a9358b77de932587b75d9d612730887654a37fb0ed2f94bf99658b2ac921e6
---

# apps/discovery/ats/http.py

> Shared HTTP helper for ATS providers. One place for timeouts, User-Agent, error classification and Retry-After handling so providers stay thin parsers. Uses ``requests`` (the same transport as the existing ``apps.jobboards.boards.ats`` fetchers) — no browser, no async, matching the sync Django codebase.

Generated structural note. Source file is authoritative: `apps/discovery/ats/http.py` (sha256 `53a9358b77de9325…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/http.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3255 bytes |
| Source sha256 | `53a9358b77de932587b75d9d612730887654a37fb0ed2f94bf99658b2ac921e6` |

## Entry points

- `ats_session` (public_function, line 34)
- `get_json` (public_function, line 40)

## Classes

- None.

## Functions

- `ats_session()` (line 34)
- `get_json(session: requests.Session, url: str, *, provider: str, timeout_s: int=DEFAULT_TIMEOUT_S, params: dict[str, Any] | None=None)` (line 40) — GET ``url`` and return the decoded JSON body. Raises: ATSConfigurationError: HTTP 4xx (invalid board identifier, etc.). Never retried. ATSRateLimited: HTTP 429. Retryable; honors Retry-After upstream…

## Imports (first-party)

- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

