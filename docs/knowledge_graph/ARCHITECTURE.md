---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Architecture

How the JobAgent code is layered, what each layer is allowed to depend
on, and where the contracts live.

## Layering rules (as implemented)

1. **Entry points** (`main.py`, `supervisor.py`, `manage.py`, `scripts/`)
   orchestrate. They contain no reusable logic.
2. **Subsystems** under `apps/` own their behaviour and are imported by
   other subsystems only through their public names.
3. **Shared infrastructure** lives in `apps.core`, `apps.pacing`,
   `apps.configs` and `apps.observability`. Business logic must not
   hardcode pacing, retry or configuration values — it imports
   `get_automation_config()`, `get_pacing_controller()`,
   `get_circuit_breaker()` or `get_runtime_config()`.
4. **Persistence is owned by the subsystem that writes it.** The browser
   board path and the ATS discovery path do not share a table.

## Module contracts

### Discovery provider contract — `apps.discovery.providers.base`

`DiscoveryProvider` exposes `search`, `fetch_job`, `normalize`.
`NormalizedJob` is the single canonical normalized job record used by the
ATS path.

### ATS provider contract — `apps.discovery.ats.base.ATSProvider`

Two abstract methods:

- `discover_jobs(company, identifier) -> list[NormalizedJob]` — must not
  raise for a single malformed posting; skip it and continue. May raise
  `ATSError` for board-level failures.
- `normalize_posting(posting, *, company, identifier) -> NormalizedJob | None`.

Providers also declare a `capabilities` frozenset. The engine never
requires a capability it was not told about — **missing data is kept,
never dropped** (`apps.discovery.sources.search.matches_search`).

The base class also owns the shared transport behaviour: per-provider
token bucket (`_wait_for_slot`), circuit breaker (`_check_circuit`),
`fetch_with_retry` (retries only `ATSTransientError`, honours
`Retry-After`, never retries `ATSConfigurationError`) and a metrics
snapshot.

### Job-board contract — `apps.jobboards.boards.base.JobBoard`

```
board = GlassdoorBoard(ctx)
board.login()
for job in board.stream_jobs(...):
    ...
board.apply_to_job(job)
board.stop()
```

`BoardContext` carries the shared persistent browser context, the profile,
the search configuration, `headless`, `auto_submit`, `max_agent_steps` and
`dry_run`. `register_board` / `get_board` are the registry.

### Application provider contract — `apps.applications.providers.base`

`ApplicationProvider` is a `Protocol` with `revalidate(job)` and
`apply(job)`. `revalidate` returns `"expired"`, `"auth_required"`,
`"challenge"`, `"changed"`, `"unknown"` or a pass-through value. `apply`
returns an `ApplicationOutcome`; `ApplicationUnknownOutcome` is raised
when the outcome cannot be verified.

### Form engine contract — `apps.forms.engine.FormEngine`

`FormEngine.process(page)` runs the scan → resolve → validate → execute →
rescan loop and returns an `EngineResult`. It is the *only* facade the
application layer uses; `apps.applications.form`,
`apps.applications.form_resolver` and `apps.applications.form_parser`
are the older, LinkedIn-specific implementations.

### Knowledge contract — `apps.knowledge.truth_resolver.resolve_truth`

The documented pipeline (contract §21):

1. Normalize the question.
2. Classify the question type (`AnswerMode`).
3. Retrieve semantic question matches.
4. Retrieve candidate facts.
5. Retrieve application/job context.
6. Apply deterministic rules.
7. Generate a candidate answer.
8. Run the contradiction validator.
9. Run the confidence validator.
10. Apply the answer-mode policy.

The resolver **never invents personal facts**. `apps.knowledge.answering_policy`
decides whether an answer may be used automatically.

## Entry points in detail

### `main.py`

| Function | Line | Role |
| --- | --- | --- |
| `parse_args` | 57 | CLI surface |
| `_resolve_auto_submit` | 512 | Decides whether submission is permitted; `--dry-run` always wins |
| `_drop_blocked_boards` | 530 | Removes `indeed` unless authorized-browser mode is on |
| `run_board` | 616 | Applies to jobs from one board |
| `run_career_pages` | 1236 | Career-page applications |
| `run_discovery_only` | 1439 | Discovery without applying; never calls `apply_to_job` |
| `run_outreach` | 1726 | HR outreach |
| `run_people_outreach` | 1768 | People-outreach workflow |
| `run_wellfound_dom_command` | 2379 | Offline Wellfound DOM runner |
| `run_auth` | 2492 | Standalone auth |
| `main` | 2535 | Dispatch |

### Django management commands

Registered by file name under `apps/*/management/commands/`:

| Command | Purpose |
| --- | --- |
| `discovery_run` | Run source-driven discovery |
| `job_pipeline` | Search → discover → persist |
| `ats_discover` | ATS provider discovery |
| `source_registry` | Manage `JobSource` rows (`add/list/enable/disable/update/health/discover/seed`) |
| `application_dry_run` | Fill + validate an application without submitting |
| `application_submit` | Approval-gated submit for one `QUEUED` job |
| `application_worker` | Drive queued applications |
| `explore_applications` | Read-only form exploration |
| `harvest_needs_review` | Harvest unresolved questions |
| `run_google_forms_worker` | External application queue worker |
| `profile_facts` | `audit/reconcile/questions/validate/health` |
| `telegram_poll`, `check_telegram`, `send_test_telegram`, `configure_telegram_webhook`, `telegram_webhook_status`, `delete_telegram_webhook` | Telegram HITL transport |
| `jobagent_health` | Health check |

### `supervisor.py`

`JobagentSupervisor(hours=5, batch_limit=15, cooldown_s=30)`
(`supervisor.py:15`, hardcoded at `supervisor.py:312`). It shells out to
`main.py` in two phases (board applications, then outreach).

## Cross-cutting contracts

### Failure classification — `apps.core.failure`

`classify_failure(exc, reason, message, context)` returns a `FailureInfo`
with a `FailureClass` and a `FailureReason`. `RetryPolicy` turns that into
bounded retries with exponential backoff. `apps.core.failure` also owns
`is_browser_failure`, `is_session_failure` and `is_submission_uncertain`.

`apps.discovery.ats.types` provides the ATS-specific split:
`ATSConfigurationError` (never retried, never trips a breaker) versus
`ATSTransientError` (retried with backoff).

### Pacing — `apps.pacing.controller`

`PacingController` is the single place where meaningful waits happen.
`provider_bucket(name)` returns a token bucket; `acquire()` takes a
concurrency/submission slot and returns a `ReleaseHandle`.

### Idempotency — `apps.pacing.idempotency`

`build_idempotency_key(provider, job_id, applicant_id)`;
`IdempotencyStore` persists `application_submissions` rows with
`record_submission_started`, `mark_submitted`, `mark_unknown`,
`already_submitted`. `mark_unknown` is what prevents a second attempt
after an unverifiable submission.

### State machines

Two separate state vocabularies exist and are both live:

| Machine | Module | Used by |
| --- | --- | --- |
| `ApplicationState` | `apps/pacing/state_machine.py` | The `DiscoveredJob` queue (`apps.discovery.queue`, `apps.applications.worker`) |
| `ApplicationStatus` | `apps/core/constants.py` | **Defined but not referenced anywhere in the current tree** — see [[docs/knowledge_graph/KNOWN_ISSUES]] |
| `ApplicationWorkflowState` | `apps/applications/intelligence/workflow_state.py` | The in-run workflow history inside the application agent |

`ApplicationState` has an explicit `_TRANSITIONS` table. `SUBMITTED`,
`BLOCKED` and `DUPLICATE` are terminal. `UNKNOWN_SUBMISSION_STATE` can
only move to `SUBMITTED`, `REQUIRES_HUMAN` or `FAILED` — never back to
`QUEUED`, which is what prevents automatic resubmission.

## Design decisions that constrain the code

See [[docs/knowledge_graph/decisions/INDEX]] for the full list with rationale and evidence.

- [[docs/knowledge_graph/decisions/ADR-0001]] — source-driven discovery with a data registry
  and a code registry, kept separate.
- [[docs/knowledge_graph/decisions/ADR-0002]] — two persistence pathways, deliberately not
  unified.
- [[docs/knowledge_graph/decisions/ADR-0003]] — Telegram is the only HITL transport.
- [[docs/knowledge_graph/decisions/ADR-0004]] — submission requires a readiness gate, a
  per-job approval, an environment flag and verified confirmation
  (per-job approval made optional on 2026-11-29).
- [[docs/knowledge_graph/decisions/ADR-0005]] — Indeed is fail-closed.
- [[docs/knowledge_graph/decisions/ADR-0006]] — the knowledge graph lives in the repository
  root vault and is regenerated explicitly.
