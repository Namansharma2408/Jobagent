# Canonical Job Lifecycle (production-grade, crash-safe, duplicate-safe)

One lifecycle, one job model (`DiscoveredJob`), one state machine
(`ApplicationState` in `apps/pacing/state_machine.py`), one database.
Discovery owns discovery-stage fields; the application worker owns
everything after. This document covers items 1–24 of the lifecycle spec;
provider/registry details live in `source_registry.md`, ATS endpoint
details in `ats_discovery.md`.

```text
DISCOVERED -> FILTERED -> QUEUED -> PREPARING -> READY -> ... -> SUBMITTED
     \_________/              (READY_TO_APPLY == QUEUED; no such literal)
```

## 1. Source Registry / 2. Provider Registry / 3. SearchRequest / 4. Engine

See `source_registry.md`. Addition: `DiscoveryEngine.execute(..., max_workers=N)`
fetches concurrently (per-provider semaphore budgets from
`JobSource.concurrency_limit`, default `settings.discovery_concurrency=2`)
but **persists strictly sequentially** in selection order. Default
(`max_workers=None`) is sequential. A 429/slowness on one provider holds
only its own semaphore slots; unrelated providers keep flowing.

## 5. Lifecycle states

Existing `ApplicationState` only — no new names. Discovery moves jobs
within `{DISCOVERED, FILTERED, QUEUED}` and QUEUED **is** READY_TO_APPLY.
`_TRANSITIONS`/`can_transition()` is the single source of truth; e.g.
`QUEUED -> DISCOVERED` and `QUEUED -> FILTERED` are illegal and refused,
`UNKNOWN_SUBMISSION_STATE -> {SUBMITTED, REQUIRES_HUMAN, FAILED}` only
(never back to QUEUED: no auto-resubmit, ever).

## 6. Persistence semantics

DRY-RUN: fetch → normalize → dedup (in-memory) → match → report intent
via `jobs_would_persist`. **Zero database rows** — not even a
`DiscoveryRun` row (`test_dry_run_creates_no_database_rows`).

WRITE: fetch → match → per-source `transaction.atomic()` persist →
health/stats. A persist crash rolls back that source only (in-memory
counters restored via snapshot + `refresh_from_db`); other sources
continue.

Report vocabulary is now strict (`validate_report()` asserts it):

```text
candidates == sum(found) >= sum(matched) >= sum(persisted)
inserted + duplicates == persisted;  updated + unchanged == duplicates
dry-run: persisted == 0 always, intent in jobs_would_persist
```

## 7. Deduplication

Source-level: `(provider, external_job_id)`, fallback
`(provider, canonical_url)` (canonicalized: tracking params stripped,
host lowercased). Title is never identity. `IntegrityError` on concurrent
insert → refetch → duplicate.

Cross-source (ATS vs board vs career site): conservative and traceable.
Same canonical URL from another provider keeps **both rows** with own
status/provenance and records `source_metadata["cross_source"] =
{duplicate_of, provider, reason: canonical_url_match,
confidence: high|candidate, at}` on the later row (`high` = company also
matches). Title similarity alone never links. Counts surface as
`cross_source_links`.

## 8. Provenance

`JobDiscoverySource(job, run_id, provider, source_id -> JobSource,
query)` per sighting (never deleted by dedup) + immutable `JobSnapshot`
debug rows. Source registry id links every sighting to its config row.

## 9. Filtering / scoring

Post-hoc `matches_search()` on `NormalizedJob` (missing data keeps —
never drops), then `evaluate_filters()` → `score_job()` (threshold
`settings.ready_score_threshold`, default 75). Geography is a *match*
concern, never a *selection* concern (the old source-level bug stays
fixed).

## 10. READY_TO_APPLY

A job is ready iff: status mutable, passes filters, score meets
threshold, application URL (or usable job URL) present, no conflicting
application state, idempotency clean. The transition is an explicit
conditional `UPDATE ... WHERE pk AND status` to QUEUED. Backpressure
(`queue_depth() >= settings.max_queued`, default 500): passing jobs are
**held at DISCOVERED** (`backpressure_holds`) — discovery/persistence
continue, the queue never grows unbounded.

## 11–12. Durable queue + atomic claiming

`apps/discovery/queue.py` on `DiscoveredJob` rows (crash/restart-safe):
`claim_next` (priority `-score, first_seen_at`, conditional
QUEUED→PREPARING + lease, `submission_unknown` veto, `OperationalError:
locked` retries), `claim_specific(job_id, ...)` for targeted work,
`renew_lease` (owner-only), `release(..., claimed_by=...)` (owner-guarded),
`recover_expired_claims` (expired PREPARING → QUEUED, unknown vetoed),
`queue_depth`. Only the claim holder's conditional update succeeds —
two workers can never hold the same job.

## 13. Retries

`apps/pacing/errors.py` is the only matrix. Engine fetch failures are
classified with ATS-type short-circuits (`ATSConfigurationError →
PROVIDER_RESTRICTION`, `ATSRateLimited → RATE_LIMIT`, `ATSTransientError →
TRANSIENT_NETWORK`, else text match). Fatal classes escalate a source to
FAILING immediately; transient/unknown keep the 1-2 degraded / 3+
failing progression. `error_class` is recorded per outcome.

## 14–15. Application dry-run

`python manage.py application_dry_run --job-id N` (`--max-passes`):
refuses non-QUEUED jobs, `claim_specific`, MAIN profile
(`data/browser_profile` — the only profile), loads
`application_url || canonical_url`, `FormEngine.process()` (scan +
knowledge/answer + fill, which has no submit path), prints the
JOB/STATE/APPLICATION/ANSWERS report (never values, cookies, tokens),
releases the claim to QUEUED. `submitted` is always False; the module
contains no `auto_submit=` and no `.click(` (guarded by test).

## 16–18. Submission safety, idempotency, verification

Unchanged and re-verified by tests: no `--submit` on the worker command;
`DeterministicApplicationAgent(auto_submit=False)` default with
`--dry-run` always winning in `main.py`. `ApplicationWorker` checks
`IdempotencyStore.already_submitted(provider, job_id, applicant_id)` first,
`revalidate()`s (expired/auth/changed → EXPIRED/REQUIRES_HUMAN), records
start, and on `ApplicationUnknownOutcome` — or any unverified SUBMITTED —
sets `submission_unknown=True` + `UNKNOWN_SUBMISSION_STATE`, which can
never return to QUEUED. Verified SUBMITTED only on `outcome.verified`.

## 19–20. Concurrency

See §4 above. Budgets: `min(max_workers, max(source.concurrency_limit
or settings.discovery_concurrency))` per provider. No
unbounded `asyncio.gather`, no hardcoded aggression.

## 21–22. Incremental discovery + content hashing

ATS boards expose no cursors — strategy is controlled full refresh +
`job_content_hash()` (title/description/location/remote/type/salary/
currency/apply-URL/workplace/department; no volatile timestamps).
Hash-equal rediscovery touches `last_seen_at` only (no field rewrites).
Per-source `last_success_at` + `source_metadata["last_run"] = {at,
jobs_found, matched, persisted, latency_ms}` drive scheduling insight.

## 23. Source health

`healthy / degraded / failing / disabled` + `consecutive_failures` +
last success/failure timestamps + per-run stats (see §22). Fatal errors
fast-fail; transient errors degrade gradually; `disabled` rows are never
selected. Newly-FAILING sources emit a `source_failing` notification.

## 24. Telemetry

`DiscoveryRun` (candidates/unique/duplicates/filtered/ready/failures) +
per-source outcome dicts + per-provider HTTP counters +
`job_pipeline` PERFORMANCE section (duration, jobs/min, requests/min,
avg latency). `validate_report()` runs on every CLI invocation.

## 25. Fallback behavior

ATS success → use results. Transient failure → retry matrix (30s+ backoff
observed live on Ashby connection resets) → degrade, continue others.
Permanent (bad board) → FAILING fast, continue others. No application
URL → job URL only (worker `revalidate` decides). Unsupported form /
unresolved required question → manual-review states, never blind fill.
Ambiguous submission → UNKNOWN, never resubmit. Safe failure always beats
duplicate/incorrect application.

## 26. Notifications

`apps/notifications/sinks.py`: `NotificationSink` protocol,
`LogNotificationSink` (default), `TelegramNotificationSink` (optional,
wraps existing client, needs explicit chat id). `notify_safely` swallows
all sink errors — a dead sink can never break discovery (tested). Engine
emits `source_failing`; the DB/state machine stays authoritative.

## 27–28. Prioritization / backpressure

Priority is persisted (`score`, `first_seen_at`; claim order
`-score, first_seen_at`; index on `(status, score)`). Backpressure: §10.

## 29. Stale jobs

`mark_stale_jobs(provider, identifier, seen_ids, grace_hours =
settings.stale_job_hours default 168)`: postings absent from the feed
past the grace period get `source_metadata.source_status = "stale"`
(+ `stale_since`). Never deleted; status/score/claim/application fields
untouched — a stale SUBMITTED job keeps its record.

## 30. Restart recovery

Claim + crash + `recover_expired_claims()` returns the job to QUEUED for
another worker; `submission_unknown` rows are vetoed everywhere
(claim, recovery). Tested end-to-end (test_worker_crash_recovery...).

## 38. Future providers (Workday check)

Verified by construction: all engine/provider tests drive
`DiscoveryEngine` through `ATSProviderRegistry.get()` with stub
providers — including two-provider, cross-source, concurrent, and
classification scenarios — without any engine change. Adding Workday is:
provider class + normalization + tests + `@register_ats_provider` +
source rows. No engine/queue/persistence/worker/state-machine change.

## 39. Legacy code analysis (no deletion performed)

- KEEP: `apps/jobboards/boards/*` adapters + `BoardContext` (application
  path for LinkedIn/Indeed/...), `DeterministicApplicationAgent`,
  `dryrun_job.py`, `apps/browser/*` (authenticated application profile),
  `apps/external_applications/*`, `apps/pacing/scheduler.py`.
- FUTURE FALLBACK: `apps/jobboards/boards/ats.py::stream_ats_jobs`
  (pre-DB fetchers) + `ats_board.py` — superseded by engine for G/L/A,
  keep until generic company-site fallback exists.
- APPLICATION ONLY: everything under `apps/applications/`,
  `apps/forms/`, `apps/knowledge/` — untouched by design.
- UNUSED/suspect (verify before touching): `apps/discovery/service.py`
  old `run_discovery` (fake-provider path) + `discovery_run` command —
  candidates for removal only after `ats_discover run` is retired.
