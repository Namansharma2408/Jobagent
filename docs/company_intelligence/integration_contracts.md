---
kind: integration_contracts
status: maintained
evidence_type: verified_from_source
---

# Integration contracts

How the company-intelligence layer calls existing systems. Every call goes
through the public interface below — never by copying internals.

| Existing system | Interface used | Direction | Status |
| --- | --- | --- | --- |
| `apps.leadgen.companies` | `company_key`, `domain_of`, `normalize_company_name`, `size_band_for` (pure functions) | intel → leadgen | ✅ used in `discovery.resolve_company` |
| `apps.leadgen.models.Company` | ORM find-or-create | intel → leadgen | ✅ |
| `apps.leadgen.service.resolve_company` | NOT used (contact-record shaped) — intel has its own sighting resolver, same identity rules | — | documented divergence |
| `apps.discovery.ats.worker.upsert_job` | job persistence from Waas sightings | intel → discovery | ✅ done Phase 2 |
| `apps.discovery.models.{DiscoveredJob, JobSource, ATSCompany}` | ORM rows for Waas provider | intel → discovery | ✅ done Phase 2 (JobSource auto-registered on ATS detection) |
| `apps.discovery.sources.engine.DiscoveryEngine` | run per-company ATS boards | intel → discovery | ⬜ wired in Phase 5 orchestration |
| `apps.outreach.people_workflow.CompanyPeopleWorkflow` | company → people page → classify → rank | intel → outreach | ⬜ Phase 4 |
| `apps.outreach.people_store.PeopleCandidateStore` | persist ranked people | intel → outreach | ⬜ Phase 4 |
| `apps.leadgen.models.Contact` | people promoted to leadgen contacts (via existing pipeline) | intel → leadgen | ⬜ Phase 4 |
| `apps.pacing.controller.get_pacing_controller` | provider bucket `workatastartup` | intel → pacing | ✅ (browser fetcher) |
| `apps.pacing.circuit_breaker` | `get_circuit_breaker("workatastartup")` | intel → pacing | ⬜ wire in Phase 2 fetch loop |
| `apps.browser.manager.discovery_context` | Waas page fetch | intel → browser | ✅ |
| `apps.browser.manager.install_dialog_guard` | dialog auto-dismiss | intel → browser | ✅ |
| `apps.notifications` | operator HITL for blocked runs (e.g. Waas sign-in required) | intel → notifications | ⬜ Phase 5 |
| `apps/discovery/queue.py` (`claim_next`, `claim_specific`) | application routing | intel → discovery | ⬜ Phase 5 |

## Adapter contract (company sources)

`apps/company_intel/sources/base.py::CompanySourceAdapter`:

- `list_directory(cursor=None, limit=None) -> DirectoryPage`
- `get_company_details(source_record_id) -> CompanySighting`
- `discover_company_jobs(source_record_id) -> list[JobSighting]`
- `source_metadata() -> dict` · `validate_source_access() -> bool`

Adapters are pure fetch+parse: no DB writes, no pacing side effects beyond
the injected fetcher. Persistence lives in `apps/company_intel/discovery.py`.

## Dependency direction

`company_intel` imports `leadgen`, `discovery`, `outreach`, `pacing`,
`browser`, `notifications`. None of them import `company_intel`. No cycles.
