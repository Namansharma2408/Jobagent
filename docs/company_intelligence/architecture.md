---
kind: architecture
status: maintained
evidence_type: verified_from_source
---

# Company Intelligence Architecture — Phase 0 Proposal

## 1. Current architecture summary (verified from source)

JobAgent is a Django + Playwright system. Layers (see `docs/knowledge_graph/SYSTEM_MAP.md`):

- **Entry points:** `main.py`, `supervisor.py`, `manage.py`, `scripts/*`.
- **Config:** `apps.configs` (DB-backed `JobAgentConfig`), `apps.pacing.config`
  (`config/automation.yaml`), `apps.core.config`.
- **Discovery (Path A, HTTP):** `DiscoveryEngine` (`apps/discovery/sources/engine.py`) reads
  enabled `JobSource` rows → `ATSProviderRegistry` (greenhouse/lever/ashby/indeed) →
  `upsert_job()` (`apps/discovery/ats/worker.py`) → `DiscoveredJob` (Django ORM, SQLite).
- **Discovery (Path B, browser boards):** `apps/jobboards/boards/*` → `applied_jobs_tracking`
  (standalone SQLite).
- **Application lifecycle:** `DiscoveredJob.status` via `apps/discovery/queue.py`
  (`claim_next`, leases) and the `ApplicationState` machine in `apps/pacing/state_machine.py`.
  `ApplicationWorker` → `DeterministicApplicationAgent` → `apps/forms/*`.
- **People discovery:** `apps/outreach/people_workflow.py` (`CompanyPeopleWorkflow`) drives a
  Playwright page over LinkedIn company pages — fetch people list, parse
  (`people_parser.py`), classify (`classification.py`), rank (`ranking.py`), persist
  (`people_store.py`), with `assert_linkedin_allowed()` protection and pacing via
  `apps.pacing`. CLI: `main.py --people-outreach` (isolated command).
- **Lead/contact intelligence:** `apps/leadgen/*` — `Company` /
  `Contact` / `ContactSourceRecord` / `SearchQueryRecord` / `DiscoveryLedgerEntry` /
  `ReviewItem` Django models (`leadgen_companies`, `leadgen_contacts`, …). Sources:
  `csv_import`, `licensed_api`, `web_discovery` (public business data). Scoring, dedup,
  personas, exports. **The leadgen `Company` is the existing canonical company entity.**
- **Outreach:** `apps/outreach/*` — LinkedIn connection requests, classification, ranking,
  drafting (`local_model.py`, `zero_shot_classifier.py`). Sending is human-approved /
  dry-run by default; Telegram HITL via `apps/notifications`.
- **Pacing/reliability:** token buckets, circuit breakers, backoff, idempotency store,
  persistent scheduler (`apps/pacing/*`).
- **Dashboard:** Django admin + custom `templates/admin/index.html` dashboard with JSON APIs
  under `/admin/api/` (`apps/configs/admin_api`, `apps/configs/admin_views`). No SPA, no
  React frontend. `apps/dashboard` is an empty placeholder app.
- **Persistence:** Django ORM on `data/jobagent.db` (migrated, all migrations applied);
  standalone SQLite for pacing/scheduler/jobboards/idempotency.

## 2. Existing modules that can be reused

| Capability needed | Existing implementation | Reuse strategy |
| --- | --- | --- |
| Company identity & dedup | `apps/leadgen/models.py::Company` (`key` = normalized name+domain), `apps/leadgen/companies.py` (resolution, `size_eligibility`) | **Adopt as canonical company entity.** New ecosystems attach provenance via new `CompanySourceRecord`, never a parallel company table. |
| People per company (LinkedIn) | `apps/outreach/people_workflow.py::CompanyPeopleWorkflow`, `people_parser`, `classification`, `ranking`, `people_store.PeopleCandidateStore` | Orchestrator calls with `(company_name, linkedin_url)`; results linked to companies via new `CompanyEmployment`. |
| People/contact discovery (non-LinkedIn) | `apps/leadgen/sources/*` (csv_import, licensed_api, web_discovery), `apps/leadgen/discovery.py` | Same models; company association via leadgen `Contact.company` FK. |
| Contact provenance | `leadgen.ContactSourceRecord` | Extend usage; add company link + employment windows in `CompanyEmployment`. |
| ATS job discovery | `apps/discovery/ats/*` (greenhouse/lever/ashby) + `JobSource` registry + `DiscoveryEngine` + `upsert_job` | Register one `JobSource` row per (company, ats) with `source_type=ats_company`; reuse engine verbatim. |
| Job normalization/dedup/scoring | `apps/discovery/ats/worker.py::upsert_job`, `apps/discovery/identity.py`, `apps/discovery/scoring.py` | Waas jobs enter as `DiscoveredJob(provider="workatastartup")`. |
| Job matching/eligibility | `apps/discovery/scoring.py::score_job`, `apps/discovery/filtering.py`, `apps/jobboards/remote_filter.py` | Unchanged. |
| Application routing | `apps/discovery/queue.py`, `apps/applications/worker.py`, `DeterministicApplicationAgent`, forms pipeline | Unchanged; `provider="workatastartup"` jobs need an execution route only once the Waas apply destination is verified (see Risks). |
| ATS company routing | `apps/discovery/models.py::ATSCompany` + `JobSource` | Populate from enrichment (careers page → ATS detection) instead of the static dataset. |
| Pacing / retries / breakers | `apps/pacing/*` | New workflows take `get_pacing_controller()`, `get_circuit_breaker("workatastartup")`, `IdempotencyStore`. |
| HITL / approvals | `apps/notifications` (Telegram), `apps/applications/readiness.py`, `data/review_approvals.jsonl` | Unchanged; company outreach uses same approval gate. |
| Dashboard | Django admin + `templates/admin/index.html` + `/admin/api/*` | New admin models + new dashboard section reusing `.panel`/`.stat-card` CSS and JSON endpoints. |
| Observability | `apps/observability` (events, AuditLog), `apps/core.logging` | Structured events with `company_id`, `source`, `operation`, `run_id`. |

## 3. Database entities to reuse vs. create

**Reuse unchanged:** `leadgen_companies`, `leadgen_contacts`, `leadgen_contact_sources`,
`discovered_jobs`, `job_snapshots`, `job_discovery_sources`, `ats_companies`, `job_sources`,
`applied_jobs_tracking`, `JobAgentConfig`.

**New app:** `apps/company_intel/` (Django app, own migrations). New tables:

1. `CompanySource` — company-source registry (provider, enabled, health, pacing overrides,
   checkpoint cursor for incremental discovery). Analog of `JobSource` but for company sources.
2. `CompanySourceRecord` — provenance sighting of a company on a source (source FK,
   source_record_id, company FK, yc slug/batch/url denormalized, observed_at, raw payload
   hash). Unique `(source, source_record_id)`.
3. `CompanyEnrichment` — per-company enrichment result: website, careers_url, ats_provider,
   ats_identifier, social URLs, per-page fetch status JSON, freshness timestamps, status
   (PENDING/RUNNING/SUCCEEDED/FAILED/PARTIAL), error.
4. `CompanySignal` — time-bound hiring signals (e.g. `waas_is_hiring`, `open_positions`,
   `careers_page_seen`, `job_posted`) with source + confidence + observed_at.
5. `CompanyJobOpportunity` — canonical opportunity: company FK, normalized fingerprint,
   `canonical_fingerprint` unique, title/location/remote/employment_type/salary, status
   (ACTIVE/EXPIRED/CLOSED/UNKNOWN), first/last seen.
6. `JobSourceReference` — opportunity → source sighting (DiscoveredJob FK nullable, provider,
   external_job_id, url, discovered_at). Unique `(opportunity, provider, external_job_id)`.
7. `CompanyQualification` — score, status (PRIORITY_A/B/REVIEW_REQUIRED/REJECTED), breakdown
   JSON, weights snapshot, rejection reasons, created_at (history via `CompanyScoreHistory`).
8. `CompanyScoreHistory` — append-only score rows (score, status, trigger).
9. `CompanyEmployment` — person↔company association: contact FK, company FK, role category,
   source, confidence, observed_at, employment_start/end (nullable), is_current. Prevents
   stale-assumption bug: associations are time-bound.
10. `CompanyTargetingRun` — orchestration run: company FK, lifecycle state (see §5), status,
    current_step, checkpoint JSON, idempotency key (unique), started/finished, error.
11. `CompanyTargetingEvent` — append-only event log for a run (state transitions, evidence).
12. `OutreachCompanyAssociation` — company ↔ contact ↔ opportunity ↔ outreach strategy +
    status; links to `leadgen.Contact.outreach_status` for the actual send state.

**leadgen `Company` is not modified.** All YC identity lives in `CompanySourceRecord`; all
workflow state in the new tables. No duplicate Company/Job/Contact tables.

## 4. DOM evidence analysis

See `docs/company_intelligence/dom_evidence_report.md`. Summary: Waas pages embed full
Inertia `data-page` JSON — stable extraction surface. Directory page server-renders cards
(8 companies / 14 jobs in capture). Apply flow requires YC auth. Founders' public LinkedIn
URLs are embedded. No evidence of public pagination mechanism — marked unverified.

## 5. Proposed integration architecture

```
                 ┌──────────────────────────────┐
                 │  CompanySourceAdapter (ABC)  │  apps/company_intel/sources/base.py
                 │  discover_companies/page()   │  contract for ALL ecosystems
                 │  get_company_details()       │
                 │  discover_company_jobs()     │
                 └──────────────┬───────────────┘
                                │ implement
                 ┌──────────────▼───────────────┐
                 │ WorkAtAStartupAdapter        │  apps/company_intel/sources/workatastartup.py
                 │ (YC/Waas; Inertia data-page) │  + parsers: directory/company/job
                 └──────────────┬───────────────┘
                                │ normalized CompanySighting / JobSighting
┌─────────┐   ┌────────────────▼─────────────────────────┐
│Browser  │──▶│ Discovery service (Phase 1)              │──▶ leadgen.Company (resolve/create)
│manager  │   │ apps/company_intel/discovery.py           │    CompanySourceRecord (provenance)
└─────────┘   │ checkpoint/resume, dedup, bulk sync       │
              └───────┬───────────────────┬──────────────┘
                      │                   │
              ┌───────▼────────┐  ┌───────▼─────────────┐
              │ Enrichment     │  │ Waas job → DiscoveredJob│ (provider="workatastartup",
              │ (Phase 2)      │  │ upsert via existing     │  external_job_id=waas id)
              │ website/careers│  │ upsert_job()            │
              │ /ATS detect    │  └───────┬─────────────┘
              └───────┬────────┘          │
                      │            ┌──────▼──────────────────┐
                      │            │ ATSCompany + JobSource  │→ DiscoveryEngine → DiscoveredJob
                      │            │ rows created per board  │
                      │            └──────┬──────────────────┘
              ┌───────▼───────────────────▼─────────────┐
              │ Canonical opportunity resolver            │ apps/company_intel/opportunities.py
              │ fingerprint = sha256(company_id | norm   │→ CompanyJobOpportunity +
              │   title | norm location | external id?)  │  JobSourceReference (per source)
              └───────┬───────────────────┬─────────────┘
                      │                   │
              ┌───────▼────────┐  ┌───────▼─────────────────┐
              │ Qualification  │  │ People orchestration     │ calls CompanyPeopleWorkflow
              │ (Phase 3)      │  │ (Phase 4)                │ (LinkedIn) + leadgen sources
              │ scoring+gates  │  │ CompanyEmployment        │ → leadgen.Contact
              └───────┬────────┘  └───────┬─────────────────┘
                      │                   │
              ┌───────▼───────────────────▼─────────────┐
              │ Targeting orchestrator (Phase 5)          │ CompanyTargetingRun/Event,
              │ lifecycle DISCOVERED→…→MONITORING        │ idempotent resume, budgets
              │ → application queue (existing)            │ → DiscoveryEngine queue only,
              │ → outreach association (existing)         │   never direct submits
              └──────────────────────────────────────────┘
```

New Django app `apps/company_intel` owns: source adapters, sighting normalizers,
discovery/enrichment/qualification/orchestration services, models, management commands,
admin. It **imports** discovery/leadgen/outreach/pacing/browser; none of them import it
(dependency direction is one-way; no cycles).

## 6. Files/modules to create

```
apps/company_intel/
  __init__.py            apps.py            admin.py           migrations/
  models.py              (§3 tables)
  sources/base.py        CompanySourceAdapter ABC + sighting dataclasses
  sources/workatastartup.py   Waas adapter (directory/company/job/apply detection)
  sources/parsing.py     data-page JSON extraction + HTML fallback helpers
  discovery.py           sighting → leadgen.Company resolution + upsert + checkpoint
  enrichment.py          website/careers/ATS detection (reuse apps.browser + requests)
  opportunities.py       canonical fingerprint + multi-source references
  qualification.py       configurable scoring (weights in automation.yaml) + hard gates
  orchestration.py       lifecycle state machine + CompanyTargetingRun/Event
  people.py              company-aware people discovery invocation + CompanyEmployment
  outreach.py            OutreachCompanyAssociation + strategy selection (no sending)
  management/commands/company_intel.py   (or split: discover_companies, enrich_companies,
                         qualify_companies, run_targeting, company_status)
  jinja2 or admin views → Phase 6 (Django admin first, reuse /admin/ pattern)
tests/fixtures/company_intel/  sanitized captures (tokens stripped) + unit tests
tests/test_company_intel_*.py
docs/company_intelligence/     this file + reports listed in spec §19
```

## 7. Existing files to modify (minimal, additive)

| File | Change |
| --- | --- |
| `jobagent_django/settings.py` | add `apps.company_intel` to `INSTALLED_APPS` |
| `jobagent_django/urls.py` | (Phase 6) mount admin/API extensions if needed — admin needs no URL change |
| `config/automation.yaml` | add `companyIntel:` section (weights, pacing for `workatastartup`, limits) |
| `Makefile`, `pytest.ini` | new test markers NOT added; reuse existing profiles |
| `README.md`, `COMMANDS.md` | document new commands after Phase 1 |
| `docs/knowledge_graph/*` | rebuild generated graph after changes |
| `apps/leadgen/models.py` | **unchanged** |
| `apps/discovery/*` | **unchanged** (jobs enter via public `upsert_job`) |
| `apps/outreach/*` | **unchanged** (invoked via existing public classes/functions) |
| `apps/pacing/*` | **unchanged** (consumers only) |

## 8. Database migration plan

Phase 1: `company_intel.0001_initial` — `CompanySource`, `CompanySourceRecord` (+ indexes,
unique constraints; no data migration). No other app's migrations are touched.
Phase 2: `0002_enrichment` — `CompanyEnrichment`, `CompanySignal`.
Phase 2/3: `0003_opportunities` — `CompanyJobOpportunity`, `JobSourceReference`.
Phase 3: `0004_qualification` — `CompanyQualification`, `CompanyScoreHistory`.
Phase 4: `0005_employment` — `CompanyEmployment`.
Phase 5: `0006_targeting` — `CompanyTargetingRun`, `CompanyTargetingEvent`,
`OutreachCompanyAssociation`.
All additive; `python manage.py migrate` verified each phase; `manage.py check` clean.

## 9. Implementation sequence

Phase 0 (this audit) → **Phase 1**: Waas source contract + parsers + `company_intel` app +
`CompanySource(Record)` + `discover_companies` command + fixture tests → **Phase 2**:
enrichment (website/careers/ATS) + job ingestion via existing engine + canonical opportunity
dedup → **Phase 3**: qualification scoring + hard rejection gates + priority queue →
**Phase 4**: people orchestration (LinkedIn workflow invocation + CompanyEmployment +
provenance) → **Phase 5**: targeting orchestrator (lifecycle, resume, application-queue and
outreach association — no direct submission) → **Phase 6**: admin/dashboard views (Django
admin + existing JSON API pattern) → **Phase 7**: hardening, regression (`make test-fast`,
`make test-contract`, `make test-integration`), docs, knowledge-graph rebuild.

## 10. Risks and unresolved questions

1. **Waas auth requirement.** Captures are signed-in; anonymous access unverified. Phase 1
   discovery will use the **fixed, account-verified browser profile** for live runs. Pure-HTTP fetch is
   only viable with an operator-supplied session cookie; default to browser.
2. **Waas pagination** unknown (no links in capture). Implementation: record `--max-pages`
   checkpointing; start with the server-rendered page; live-validate infinite scroll before
   claiming completeness. Directory may be finite per filter — the capture shows only 8
   companies, likely a filtered ("isRestrictedRegion") view.
3. **Waas apply destination.** `applyUrl` → YC authenticate; whether Waas-hosted applications
   exist (vs redirect to external ATS) is unverified. Until verified, Waas jobs are ingested
   for **discovery/matching only**; application routing for them requires verification and
   explicit operator approval (never auto-submit through an unverified route).
4. **`is_hiring` is a badge**, not verification — hiring status must be derived from
   `visible` jobs + freshness, per spec §4.
5. **Founder LinkedIn URLs in `rawCompany.founders[]`** are the highest-value people signal;
   feeding them into `CompanyPeopleWorkflow` requires the LinkedIn session (existing infra) —
   rate limits and ToS apply; orchestration must respect `assert_linkedin_allowed`.
6. **Personal data:** `profile` props in captures contain operator data — fixtures must be
   sanitized; never log `profile`.
7. **CSRF/session tokens** in captures — stripped from fixtures.
8. **Company→ATS detection accuracy** — many YC startups use custom forms; enrichment must
   mark `ats_provider="unknown"` rather than guess.
9. **Scale:** full YC directory ≈ thousands of companies; pacing and checkpointing mandatory;
   default `--limit` on live runs.
10. **`ycombinator.com/companies` not captured** — the spec's "YC company directory" adapter
    is implemented as Waas adapter + contract; a `YCombinatorCompaniesAdapter` (public
    directory) needs separate DOM evidence before implementation.
