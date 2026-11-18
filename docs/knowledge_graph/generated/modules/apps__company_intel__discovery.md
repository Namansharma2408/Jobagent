---
kind: source-module
source_path: apps/company_intel/discovery.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: ff6b14f22ae460374e8dea236f36d793dcc87472736bc5a52ce119f74645e628
---

# apps/company_intel/discovery.py

> Sighting → persistence for discovered companies. Pure-ish service module: adapters yield sightings, this module resolves them to the canonical ``leadgen.Company`` and writes provenance records. Transaction-heavy orchestration lives here (never in adapters) so that dry-run and failure handling are testable without a browser. Execution boundary (see ``apps.company_intel.async_boundary``): * :func:`…

Generated structural note. Source file is authoritative: `apps/company_intel/discovery.py` (sha256 `ff6b14f22ae46037…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/discovery.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17882 bytes |
| Source sha256 | `ff6b14f22ae460374e8dea236f36d793dcc87472736bc5a52ce119f74645e628` |

## Entry points

- `SyncStats` (public_class, line 54) — via `dataclass`
- `DiscoveryCollection` (public_class, line 78) — via `dataclass`
- `collect_sightings` (public_function, line 93)
- `collect_in_thread` (public_function, line 128)
- `resolve_company` (public_function, line 160)
- `record_sighting` (public_function, line 245)
- `persist_discovery_results` (public_function, line 284)
- `sync_from_adapter` (public_function, line 422)
- `async_sync_from_adapter` (public_function, line 447)
- `record_source_failure` (public_function, line 472)

## Classes

- `SyncStats` (line 54)
  - methods: `to_dict`
- `DiscoveryCollection` (line 78) — Plain, ORM-free result of the source phase. Safe to pass across threads: sightings and page metadata are dataclasses and plain Python values only — never querysets, model instances or other lazy data…

## Functions

- `collect_sightings(adapter: CompanySourceAdapter, *, limit: int | None=None, fetch_details: bool=False)` (line 93) — Fetch and parse sightings from one adapter. Never touches the ORM.
- `collect_in_thread(factory: Callable[[], T])` (line 128) — Run a browser-bound factory in a fresh worker thread. Playwright's sync façade cannot switch greenlets across threads, and it marks its own thread with a running-loop TLS marker that blocks Django's…
- `resolve_company(sighting: CompanySighting, *, write: bool=True)` (line 160) — Find-or-create the canonical company for a sighting. Identity: domain of the Waas website when we have it (detail pages), else the directory ``website_display`` chip as a domain hint, else the normal…
- `_payload_hash(sighting: CompanySighting)` (line 230)
- `record_sighting(sighting: CompanySighting, *, source: CompanySource, company: Company)` (line 245)
- `persist_discovery_results(*, source: CompanySource, collection: DiscoveryCollection, dry_run: bool=False, ingest_jobs: bool=False)` (line 284) — Persist one collection of sightings. All ORM work lives here. Wrapped in :func:`run_orm_safely` so callers in a loop-marked thread get a dedicated worker thread; callers in a plain synchronous thread…
- `_persist_discovery_results(*, source: CompanySource, collection: DiscoveryCollection, dry_run: bool, ingest_jobs: bool)` (line 308)
- `sync_from_adapter(adapter: CompanySourceAdapter, *, source: CompanySource, limit: int | None=None, dry_run: bool=False, fetch_details: bool=False, ingest_jobs: bool=False)` (line 422) — Sync one directory source into leadgen.Company + provenance rows. Idempotent: re-running updates the same rows (keyed on ``(source, source_record_id)``). Safe from both plain synchronous threads and…
- `async async_sync_from_adapter(adapter: CompanySourceAdapter, *, source: CompanySource, limit: int | None=None, dry_run: bool=False, fetch_details: bool=False, ingest_jobs: bool=False)` (line 447) — Async entry point for async orchestration contexts. Runs the whole sync pipeline (collection + persistence) in asgiref's sync thread via ``sync_to_async`` so the event-loop thread is never blocked by…
- `record_source_failure(source: CompanySource, exc: Exception)` (line 472)
- `_record_source_failure(source: CompanySource, exc: Exception)` (line 476)

## Imports (first-party)

- [[apps__company_intel__async_boundary|apps/company_intel/async_boundary.py]] — evidence: `static_import`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `static_import`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `test_reference`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

