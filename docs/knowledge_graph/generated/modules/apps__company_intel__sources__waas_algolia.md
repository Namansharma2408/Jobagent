---
kind: source-module
source_path: apps/company_intel/sources/waas_algolia.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 8cfe16948609662f9af74e2bc6e0c78b19c220b4e662da100764ecdf608d737c
---

# apps/company_intel/sources/waas_algolia.py

Generated structural note. Source file is authoritative: `apps/company_intel/sources/waas_algolia.py` (sha256 `8cfe16948609662f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/waas_algolia.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13265 bytes |
| Source sha256 | `8cfe16948609662f9af74e2bc6e0c78b19c220b4e662da100764ecdf608d737c` |

## Entry points

- `WaasAlgoliaError` (public_class, line 26)
- `AlgoliaDirectoryResult` (public_class, line 31) — via `dataclass(frozen=True)`
- `discover_company_ids` (public_function, line 174)

## Classes

- `WaasAlgoliaError` (line 26) — inherits RuntimeError — Raised when Work at a Startup Algolia discovery fails.
- `AlgoliaDirectoryResult` (line 31)

## Functions

- `_decode_request_body(request: Any)` (line 39) — Read a Playwright request body without its lossy text accessor.
- `_replay_headers(headers: dict[str, str])` (line 113) — Keep application/auth headers while dropping stale transport headers.
- `_replace_page(body: str, page_number: int)` (line 122)
- `_extract_ids(response_data: dict[str, Any])` (line 150)
- `discover_company_ids(page, *, directory_url: str=DEFAULT_DIRECTORY_URL, limit: int | None=None, wait_ms: int=8000)` (line 174) — Discover unique company IDs from the authenticated live directory.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`
- [[tests__test_waas_algolia|tests/test_waas_algolia.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`
- [[tests__test_waas_algolia|tests/test_waas_algolia.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

