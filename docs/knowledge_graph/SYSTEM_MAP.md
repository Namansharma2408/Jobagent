---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System map

The JobAgent system as it exists in the current source tree. Every claim
below is `verified_from_source` unless stated otherwise; the module that
implements each part is linked.

## Layers

```text
┌─────────────────────────────────────────────────────────────────┐
│ Entry points                                                     │
│  main.py  supervisor.py  manage.py  scripts/*                    │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Control / configuration                                          │
│  apps.configs (Django models, runtime config)                    │
│  apps.core.config  apps.pacing.config (config/automation.yaml)  │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Sources & discovery                                               │
│  apps.discovery.sources.registry  → JobSource rows (control)     │
│  apps.discovery.ats.registry     → ATSProvider implementations   │
│  apps.jobboards.boards.*         → browser board adapters        │
│  apps.jobboards.career_pages / page_monitor                      │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Browser / auth                                                    │
│  apps.browser.manager  (two isolated persistent profiles)       │
│  apps.browser.dom / detector / validator                         │
│  apps.authagent.auth  / auth_universal                           │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Application lifecycle                                             │
│  apps.applications.application  (DeterministicApplicationAgent)  │
│  apps.applications.easy_apply / readiness / worker / harvest     │
│  apps.forms (scanner, engine, resolver, executor, validator)     │
│  apps.applications.patterns / intelligence                       │
│  apps.external_applications (durable queue + Google Forms)       │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Knowledge & answers                                              │
│  apps.knowledge (facts, rules, truth_resolver, resolution)       │
│  apps.questions (question bank)  apps.graph (candidate graph)    │
│  apps.profile (DB-backed facts)  apps.llm (providers)            │
└───────────────┬─────────────────────────────────────────────────┘
                │
┌───────────────▼─────────────────────────────────────────────────┐
│ Persistence & operations                                          │
│  SQLite: applied_jobs_tracking, discovered_jobs, idempotency     │
│  Django ORM: discovery / applications / notifications / configs  │
│  apps.pacing (buckets, breakers, backoff, idempotency)           │
│  apps.observability  apps.core.queue_health / resource_monitor   │
│  apps.notifications (Telegram HITL)                              │
└─────────────────────────────────────────────────────────────────┘
```

## Subsystems and their connections

### Command-line entry points

| Entry point | Purpose | Notes |
| --- | --- | --- |
| [[docs/knowledge_graph/generated/modules/main]] (`main.py`) | Primary runner: boards, career pages, discovery-only, outreach, people outreach, auth, Wellfound DOM | `parse_args` at `main.py:62`; `main()` at `main.py:2691` |
| [[docs/knowledge_graph/generated/modules/supervisor]] (`supervisor.py`) | 5-hour continuous loop; hardcoded `hours=5, batch_limit=15` (`supervisor.py:312`) | shells out to `main.py` |
| [[docs/knowledge_graph/generated/modules/manage]] (`manage.py`) | Django entry point; exposes every management command | `DJANGO_SETTINGS_MODULE=jobagent_django.settings` |
| `scripts/*` | One-off tooling: dataset builders, fixture generators, live Wellfound runners, migration utilities | 34 indexed scripts |

### Configuration

- `apps.configs` holds the Django-managed runtime configuration
  (`JobAgentConfig` singleton, `SearchKeyword`, `AgentRun`,
  `CareerPage`, `ProcessedJob`, `AgentError`).
  `apps/configs/runtime.py:get_runtime_config()` returns the dictionary
  shape that `main.py` expects.
- `apps.pacing.config` loads `config/automation.yaml` (path overridable
  with `AUTOMATION_CONFIG_PATH`) and overlays environment overrides.
  Provider policies (requests/minute, burst, concurrency, autonomy) live
  there — no business logic hardcodes them.
- `apps.core.config.Settings` holds environment-driven settings.

### Source registration (two distinct registries)

| Registry | Kind | Key | Purpose |
| --- | --- | --- | --- |
| `JobSource` rows (`apps.discovery.models`) | Data | `(provider, identifier)` | *What* sources exist, whether they are enabled, their health |
| `ATSProviderRegistry` (`apps.discovery.ats.base`) | Code | provider name | *How* to fetch a source's jobs |

`apps.discovery.sources.registry.select_sources()` maps one onto the other
with no `if/elif` chains. Detail: [[docs/knowledge_graph/SOURCE_REGISTRY]].

### Job discovery — two independent paths

**Path A — source-driven ATS discovery** (no browser, HTTP only):
`apps.discovery.sources.engine.DiscoveryEngine.execute()` →
`select_sources()` → `provider.discover_jobs()` →
`matches_search()` (post-hoc filter) → `upsert_job()` → `DiscoveredJob`.

**Path B — browser board discovery**: `apps.jobboards.search.stream_jobs()`
and the per-board `stream_jobs()` implementations (LinkedIn, Glassdoor,
Wellfound, Naukri, Indeed-disabled) yield `JobCard` objects; `main.py`
records them.

These two paths persist to **different stores** — see [[docs/knowledge_graph/DATA_MODEL]] and
[[docs/knowledge_graph/decisions/ADR-0002]].

### Browser management

`apps.browser.manager` keeps two physically separate persistent Chrome
profiles: a *discovery* profile (search/extract only, no application
session) and an *application* profile (the operator's authenticated
session). `JOBAGENT_BROWSER_USER_DATA_DIR` redirects the application
profile to a browser user-data root. Detail: [[docs/knowledge_graph/systems/Browser]].

### Authentication

- `apps.authagent.auth.LinkedInAuth` — the LinkedIn-specific flow used by
  `main.py --auth-login` and by the board adapters.
- `apps.authagent.auth_universal.UniversalAuth` — a generic login/signup
  engine driven by `EMAIL`/`PASSWORD` or `<SITE>_EMAIL`/`<SITE>_PASSWORD`,
  used as a fallback by board adapters via `universal_login_fallback()`.
- Challenges are **detected, never bypassed** — see
  [[docs/knowledge_graph/SAFETY_AND_POLICIES]].

### Job-board adapters

`apps.jobboards.boards.base.JobBoard` is the contract
(`login` / `stream_jobs` / `apply_to_job` / `stop`), with
`register_board` / `get_board` for the registry.

| Adapter | File | State |
| --- | --- | --- |
| LinkedIn | `apps/jobboards/boards/linkedin_board.py` | Enabled |
| Glassdoor | `apps/jobboards/boards/glassdoor.py` | Enabled |
| Wellfound | `apps/jobboards/boards/wellfound.py` | Enabled |
| Naukri | `apps/jobboards/boards/naukri.py` | Enabled |
| ATS | `apps/jobboards/boards/ats_board.py` | Enabled (delegates to the HTTP ATS path) |
| Indeed | `apps/jobboards/boards/indeed.py` | **Disabled, fail-closed** — see [[docs/knowledge_graph/sources/Indeed]] |

### Generic ATS providers

`ATSProvider` subclasses (`greenhouse`, `lever`, `ashby`, `indeed-ats`)
implement `discover_jobs()` + `normalize_posting()` over plain HTTP.
They share the existing `NormalizedJob` model — there is no second job
schema. Detail: [[docs/knowledge_graph/sources/ATS-Providers]].

### Job normalization and identity

`apps.discovery.identity` provides `canonicalize_url()`,
`job_identity()` (sha256 of `provider:external_job_id`, 32 hex chars),
`content_hash()` and `job_content_hash()` (hash over mutable discovery
fields only). The browser path has its own identity rules in
`apps.applications.sqlite_logger` — see [[docs/knowledge_graph/DATA_MODEL]].

### Matching, eligibility and scoring

- `apps.discovery.filtering.evaluate_filters` — hard filters evaluated
  before a job reaches `READY`.
- `apps.discovery.scoring.score_job` — deterministic, LLM-free scoring
  (title match, skills, remote, salary, employment type, description
  quality; default threshold 75.0).
- `apps.jobboards.remote_filter` — the remote-only policy gate, applied to
  jobs *and* to individual form questions.
- `apps.discovery.sources.search.matches_search` — post-hoc search match;
  **missing data never excludes a job**, only positive mismatches do.

### Database persistence

Three distinct stores, described in full in [[docs/knowledge_graph/DATA_MODEL]]:

1. Django ORM on `data/jobagent.db` — discovery, applications,
   notifications, configurations, knowledge graph tables.
2. A separate SQLAlchemy knowledge database
   (`apps/knowledge/db/models.py`) for the question bank and candidate
   graph.
3. Standalone SQLite files used for specific subsystems:
   `applied_jobs_tracking` (`apps.applications.sqlite_logger`),
   the idempotency store (`apps.pacing.idempotency`),
   the application scheduler (`apps.pacing.scheduler`),
   source rate-limit state (`apps.jobboards.rate_limit`) and the career
   page snapshot store (`apps.jobboards.page_store`).

### Lead discovery (people, not jobs)

A separate subsystem that finds hiring decision-makers rather than
jobs — described in full in
[[docs/knowledge_graph/systems/Lead-Discovery]]:

- `apps.leadgen.queries` builds the global matrix of narrow queries
  (persona × country × title family) with native platform filters.
- `apps.leadgen.sources` holds the adapters: `csv_import` (manual
  import of an operator-authorized export) and `licensed_api` (a
  documented provider API). There is no profile-scraping adapter.
- `apps.leadgen.validation`, `apps.leadgen.personas`,
  `apps.leadgen.companies`, `apps.leadgen.dedup` and
  `apps.leadgen.scoring` produce a validated, deduplicated, ranked
  contact; `apps.leadgen.service` owns the write path and
  `apps.leadgen.exports` produces the CSV/XLSX outputs.
- `apps.leadgen.outreach` only *prepares* drafts for manual sending.

### Application queues

- `DiscoveredJob.status` carries the queue state, driven by
  `apps.discovery.queue` (`claim_next`, `claim_specific`, `release`,
  `renew_lease`, `recover_expired_claims`) and the explicit transition
  table in `apps.pacing.state_machine`.
- `ExternalApplication` (`apps.external_applications.models`) is a
  separate durable queue for non-LinkedIn (e.g. Google Forms)
  applications.

### Form scanning and answers

`apps.forms.scanner.FormScanner` → `apps.forms.resolver.FormResolver`
(deterministic) → `apps.forms.executor.FormExecutor` (writes to the live
DOM) → `apps.forms.validator.FormValidator` → `apps.forms.verifier`
(re-reads live state). `apps.forms.dynamic.DynamicFormRunner` drives the
scan → resolve → validate → execute → rescan loop.
`apps.forms.engine.FormEngine` is the public facade over that loop.

### Human approvals

Two separate approval mechanisms exist and must not be confused:

| Mechanism | Where | Scope |
| --- | --- | --- |
| Readiness gate + per-job approval ledger | `apps/applications/readiness.py` (`data/review_approvals.jsonl`) | One specific job id; no "submit all" |
| HITL question/answer round trip | `apps/applications/services.py` + `apps/notifications` | A single unanswered form question, answered via Telegram |

### Application execution

`apps.applications.application.DeterministicApplicationAgent` is the
workflow controller (`JOB_DETAILS → EASY_APPLY → APPLICATION_FORM →
… → REVIEW → SUBMIT`). `apps.applications.easy_apply` owns the LinkedIn
dialog interaction and the *submission confirmation* logic.
`apps.applications.worker.ApplicationWorker` drives provider-based
applications from the queue.

### Submission verification

A click is never treated as success. `apps.applications.easy_apply`
collects structured confirmation evidence
(`_collect_confirmation_evidence`, `_confirmation_result_from_evidence`)
and classifies it as CONFIRMED / NEEDS_REVIEW / FAILED. When the outcome
cannot be verified the job is recorded as `UNKNOWN_SUBMISSION_STATE` and
is never auto-resubmitted.

### Pacing and retry infrastructure

`apps.pacing.controller.PacingController` (per-provider token buckets and
global caps), `apps.pacing.circuit_breaker` (per-provider CLOSED → OPEN →
HALF_OPEN), `apps.pacing.backoff` (exponential backoff with Retry-After
precedence), `apps.pacing.idempotency.IdempotencyStore`,
`apps.pacing.scheduler.ApplicationScheduler`.
Detail: [[docs/knowledge_graph/systems/Pacing-and-Retries]].

### Tests and observability

- Tests: `tests/` with cost-separated marker profiles — [[docs/knowledge_graph/TESTING_MAP]].
- Observability: `apps.observability` (events, metrics, field traces, PII
  scrubbing, health), `apps.core.queue_health.QueueHealthTracker`,
  `apps.core.resource_monitor.ResourceMonitor`.

## Relationship diagram

```mermaid
flowchart TD
    CLI["main.py / supervisor.py / manage.py"] --> CFG["apps.configs + apps.pacing.config"]
    CLI --> DISCOVERY
    CLI --> BROWSER

    subgraph DISCOVERY["Discovery"]
        REG["JobSource registry"] --> ENGINE["DiscoveryEngine"]
        PROV["ATSProvider registry"] --> ENGINE
        ENGINE --> DJ["DiscoveredJob (Django ORM)"]
        BOARDS["apps.jobboards.boards.*"] --> TRACK["applied_jobs_tracking (SQLite)"]
    end

    BROWSER["apps.browser.manager"] --> AUTH["apps.authagent"]
    BROWSER --> BOARD

    DJ --> QUEUE["apps.discovery.queue"]
    QUEUE --> WORKER["apps.applications.worker"]
    WORKER --> APP["DeterministicApplicationAgent"]
    APP --> FORMS["apps.forms"]
    FORMS --> KNOW["apps.knowledge"]
    KNOW --> HITL["apps.notifications (Telegram)"]
    HITL --> READY["READY_TO_RESUME"]
    READY --> APP

    APP --> PACE["apps.pacing"]
    ENGINE --> PACE
    PACE --> IDEM["IdempotencyStore"]
    APP --> OBS["apps.observability"]
```

## Where the graph edges come from

Generated edges are `static_import` unless noted:

- **Module imports module** — `static_import`, from the AST.
- **CLI entry point dispatches to a worker** — `registered_entry_point`
  (Django management commands are registered by file name; Django
  `AppConfig`s by `INSTALLED_APPS`).
- **Provider implements a registry interface** — `registered_entry_point`
  via the `@register_ats_provider` decorator; board adapters via
  `@register_board`.
- **Test exercises a module** — `test_reference`, from the test file's
  imports.
- **Configuration controls a capability** — `static_import` of the config
  module plus the environment variables the module reads.
- **Architecture decision constrains an implementation** — a curated link
  from the subsystem note to the ADR.

No edge in this graph asserts that a function was executed. See
[[docs/knowledge_graph/generated/DEPENDENCIES]] for the raw edge list and [[docs/knowledge_graph/FAILURE_MODES]] for
the parts that are deliberately handled dynamically.
