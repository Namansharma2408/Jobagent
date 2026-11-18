---
kind: source-module
source_path: apps/company_intel/sources/workatastartup.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: ec3e9d9ff96b628c109babee9a0d218bd686d870f228ed776dc550488e290f7f
---

# apps/company_intel/sources/workatastartup.py

> Work at a Startup (YC) source adapter. Evidence: ``ycombinator/*.html`` (see docs/company_intelligence/ dom_evidence_report.md and the sanitized fixtures under ``tests/fixtures/company_intel/``). Key facts used: * Pages are server-rendered Inertia/React; the ``data-page`` JSON attribute carries the full props object (``rawCompany`` for company pages). * The directory page does NOT embed ``rawComp…

Generated structural note. Source file is authoritative: `apps/company_intel/sources/workatastartup.py` (sha256 `ec3e9d9ff96b628c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/workatastartup.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 43790 bytes |
| Source sha256 | `ec3e9d9ff96b628c109babee9a0d218bd686d870f228ed776dc550488e290f7f` |

## Entry points

- `collect_sightings` (public_function, line 63)
- `persist_discovery_results` (public_function, line 70)
- `WaasAdapterConfig` (public_class, line 91) — via `dataclass(frozen=True)`
- `WorkAtAStartupAdapter` (public_class, line 112)
- `DiscoveryResult` (public_class, line 1029) — via `dataclass`
- `run_interactive_discovery` (public_function, line 1038)

## Classes

- `WaasAdapterConfig` (line 91) — Configuration for the WaaS adapter's live browser behavior.
- `WorkAtAStartupAdapter` (line 112) — inherits CompanySourceAdapter
  - methods: `__init__`, `source_metadata`, `validate_source_access`, `list_directory`, `_ensure_authenticated_browser`, `_list_directory_algolia`, `_fetch_company_records`, `get_company_details`, `discover_company_jobs`, `_fetch_directory_html`, `_fetch_company_html`, `_fetch_with_legacy_browser`, `_fetch_with_legacy_browser_detail`, `_extract_body_text`, `_extract_title`, `_fetch_with_authenticated_browser`, `_raise_from_session`, `_raise_if_blocked_legacy`, `_slug_of`, `_parse_directory`, `_parse_company_card`, `_parse_job_rows`, `_directory_sighting`, `parse_company_page`, `parse_company_record`, `_job_from_raw`, `close`
- `DiscoveryResult` (line 1029) — Result of a full interactive discovery run.

## Functions

- `collect_sightings(*args: Any, **kwargs: Any)` (line 63) — Lazy, patchable entry point for company discovery.
- `persist_discovery_results(*args: Any, **kwargs: Any)` (line 70) — Lazy, patchable entry point for discovery persistence.
- `_num_or_none(value: Any)` (line 1005)
- `_jobs_for_slug(jobs_by_slug: dict[str, list[JobSighting]], slug: str)` (line 1017)
- `run_interactive_discovery(*, limit: int | None=None, company_details: bool=False, ingest_jobs: bool=False, dry_run: bool=False, headless: bool=False, auth_timeout_s: int=300, cdp_url: str | None=None)` (line 1038) — Run a complete interactive WaaS discovery. 1. Run interactive login (if needed). 2. If successful, create adapter with authenticated browser. 3. Run sync_from_adapter to persist results. 4. Return ou…

## Imports (first-party)

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__company_intel__sources__parsing|apps/company_intel/sources/parsing.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_algolia|apps/company_intel/sources/waas_algolia.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__sources__init|apps/company_intel/sources/__init__.py]] — evidence: `static_import`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `test_reference`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

