---
kind: source-module
source_path: apps/discovery/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 354eae8f2cbb7cc1a7cdd2cd72f3320dd549e77d51b85f15f684a1c829c8c6d0
---

# apps/discovery/models.py

> Discovery domain models: the database contract consumed by the application worker.

Generated structural note. Source file is authoritative: `apps/discovery/models.py` (sha256 `354eae8f2cbb7cc1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/models.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11835 bytes |
| Source sha256 | `354eae8f2cbb7cc1a7cdd2cd72f3320dd549e77d51b85f15f684a1c829c8c6d0` |

## Entry points

- `DiscoveredJob` (public_class, line 13)
- `JobSnapshot` (public_class, line 80)
- `DiscoveryRun` (public_class, line 102)
- `JobDiscoverySource` (public_class, line 121)
- `ATSCompany` (public_class, line 149)
- `JobSource` (public_class, line 185)

## Classes

- `DiscoveredJob` (line 13) — inherits models.Model — Canonical job record. Written by discovery, claimed by the application worker.
  - methods: `__str__`
- `JobSnapshot` (line 80) — inherits models.Model — Immutable raw discovery snapshot for debugging.
- `DiscoveryRun` (line 102) — inherits models.Model
- `JobDiscoverySource` (line 121) — inherits models.Model — Provenance: which query/run discovered this job.
- `ATSCompany` (line 149) — inherits models.Model — Which ATS a company uses. Consumed by the ATS discovery worker. ``ats_provider`` is a registry name (``greenhouse`` / ``lever`` / ``ashby``); ``ats_identifier`` is the provider's board identifier (bo…
  - methods: `__str__`
- `JobSource` (line 185) — inherits models.Model — Centralized source registry: metadata/configuration, never scraping. One row = one discoverable source. Company ATS boards (``source_type="ats_company"``, ``provider="greenhouse"``, ``identifier=<boa…
  - methods: `__str__`

## Functions

- None.

## Data model

- `DiscoveredJob` — django model, table `discovered_jobs`
- `JobSnapshot` — django model, table `job_snapshots`
- `DiscoveryRun` — django model, table `discovery_runs`
- `JobDiscoverySource` — django model, table `job_discovery_sources`
- `ATSCompany` — django model, table `ats_companies`
- `JobSource` — django model, table `job_sources`

## Imports (first-party)

- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__discovery__admin|apps/discovery/admin.py]] — evidence: `static_import`
- [[apps__discovery__ats__companies|apps/discovery/ats/companies.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__source_registry|apps/discovery/management/commands/source_registry.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `static_import`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `static_import`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `static_import`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `static_import`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `test_reference`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `test_reference`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `test_reference`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `test_reference`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

