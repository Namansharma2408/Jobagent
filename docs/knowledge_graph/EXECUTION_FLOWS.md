---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Execution flows

The runtime sequences, as the current code performs them. Each step links
to the module that implements it.

JobAgent has **two independent discovery flows** and **three application
flows**. They do not share a persistence path — see [[docs/knowledge_graph/DATA_MODEL]].

---

## Flow 1 — Source-driven ATS discovery (no browser)

Trigger:

```bash
python manage.py discovery_run --provider greenhouse
python manage.py job_pipeline --query "backend" --remote --max-results 50
python manage.py source_registry discover --query "engineer" --write --max-results 50
python manage.py ats_discover run
```

### Steps

1. **Build the request.** `SearchRequest` (`apps/discovery/sources/search.py`)
   carries query, locations, countries, remote, employment types,
   departments, keywords and `max_results`. It is provider-agnostic.
2. **Select sources.** `select_sources()` in
   `apps/discovery/sources/registry.py`. Hard filters: `enabled = False`,
   `health_status = disabled`, provider not in the provider registry,
   country mismatch (only when both sides declare countries). Ordering:
   `priority` ascending, then `name`.
   *`degraded` and `failing` do **not** exclude a source* — a struggling
   source must not hide healthy ones, and skipping it forever would
   prevent recovery detection.
3. **Fetch.** `DiscoveryEngine.execute()`
   (`apps/discovery/sources/engine.py`) → `_run_source` → `_fetch_one` →
   `provider.discover_jobs(company, identifier)`.
   The provider acquires a per-provider token bucket, checks the circuit
   breaker and retries only `ATSTransientError` with `Retry-After`
   precedence.
4. **Normalize.** The provider returns `NormalizedJob`
   (`apps/discovery/providers/base.py`). `NormalizedJob` is the existing
   shared model — there is no second job schema.
5. **Match.** `matches_search(job, search)` applies the search post-hoc.
   Missing fields never exclude a job; only positive mismatches do.
6. **Deduplicate and persist.** `upsert_job(normalized, company, run_id)`
   inside `transaction.atomic()` — one transaction per source, so a crash
   rolls back that source only. The unique key is
   `(provider, external_job_id)` with a canonical-URL fallback;
   `job_content_hash` decides insert vs. update vs. unchanged.
7. **Record provenance.** `_record_provenance()` writes
   `JobDiscoverySource` and `JobSnapshot` rows.
8. **Queue backpressure.** When `queue_depth() >= settings.max_queued`,
   passing jobs are held at `DISCOVERED` instead of growing the
   application queue without bound.
9. **Update source health.** `_record_source_success` / `_record_source_failure`:
   success resets failures; failure increments (`1-2 → degraded`,
   `≥3 → failing`).
10. **Report.** `validate_report(run, report)` asserts the metric
    invariants (e.g. `sum(jobs_found) == run.candidates`). The command
    prints per-provider metrics, per-source outcomes and skipped sources.

### Failure isolation

A single source failing (bad identifier, outage, rate limit) is recorded,
counted, health-recorded and **skipped**. The remaining
sources/providers always continue. `dry_run=True` (the CLI default for
`source_registry discover` without `--write`) fetches and matches but
writes nothing and touches no health state.

---

## Flow 2 — Browser board discovery (LinkedIn, Glassdoor, Wellfound, Naukri)

Trigger:

```bash
python main.py --boards linkedin --limit 5
python main.py --discover-only
python main.py --boards linkedin --discover-only --enrich --limit 5
python main.py --career-pages --limit 5
python main.py --monitor --scan-only
```

### Steps

1. **Resolve configuration.** `apps/configs/runtime.py:get_runtime_config()`
   returns the `JobAgentConfig` singleton as the dictionary `main.py`
   expects. `main.py` also accepts a JSON search config via `load_json`.
2. **Decide submission permission.** `_resolve_auto_submit(args, search_config)`
   (`main.py:536`): `--dry-run` always wins and forces dry-run mode even
   when `--auto-submit` or the config asks for submission.
3. **Drop blocked boards.** `_drop_blocked_boards` (`main.py:554`) removes
   `indeed` unless `JOBAGENT_INDEED_AUTHORIZED_BROWSER` is set.
4. **Start the browser.** `apps.browser.manager.shared_browser_context()`
   launches the fixed profile and verifies the required Google account before yielding it.
5. **Authenticate.** `board.login()`; `apps.authagent.auth.LinkedInAuth`
   for LinkedIn, `auth_universal` as the fallback.
6. **Stream jobs.** `board.stream_jobs(...)` →
   `apps/jobboards/search.py:stream_jobs` for LinkedIn
   (`_collect_candidates` → `_accept_candidate` → `JobCard`).
   `SourceRateLimiter` (`apps/jobboards/rate_limit.py`) persists per-source
   backoff and a 429 response feeds `Retry-After` back into the limiter.
7. **Apply the local filters.** `_accept_candidate` applies dedup, salary,
   remote and company-cap filters. `apps.jobboards.remote_filter`
   additionally enforces the remote-only policy.
8. **Record or apply.**
   - Apply path (`run_board`, `main.py:641`): `board.apply_to_job(job)` →
     `DeterministicApplicationAgent`, then
     `AppliedJobsLogger.record(...)` into `applied_jobs_tracking`.
   - Discovery-only path (`run_discovery_only`, `main.py:1540`): records
     each job with `status='discovered'` in `applied_jobs_tracking`
     (dedup via `ever_seen`), reads the originating search keyword and
     honours the same remote-eligibility gates. It **never** calls
     `apply_to_job` and never takes a queue claim.
9. **Report.** A batch report with status counts, company counts,
   durations and queue-health data.

### Safety invariants of discovery-only

- `--discover-only` rejects `--auto-submit`.
- `--enrich` is impossible without `--discover-only`.
- Checkpoints, auth walls and 429s raise `LinkedInProtectionError` and
  stop the run — detection only, never a bypass.
- `--allow-retry` is what ever re-attempts a `discovered` row; a plain or
  unseen-only run skips it.

---

## Flow 3 — ATS/board application through the application agent

Trigger: `main.py --boards ats`, or the ATS board's own `apply_to_job`
(`apps/jobboards/boards/ats_board.py`), which constructs a
`DeterministicApplicationAgent`.

### Steps

1. `DeterministicApplicationAgent.run()`
   (`apps/applications/application.py`) walks
   `JOB_DETAILS → EASY_APPLY → APPLICATION_FORM → … → REVIEW → SUBMIT`.
2. `application_method.detect_application_method(page)` classifies the
   apply path *before* committing: `EASY_APPLY`, `EXTERNAL_APPLY`,
   `NO_APPLY_BUTTON`, `JOB_UNAVAILABLE`, `AUTH_REQUIRED`, `CHECKPOINT`.
3. Form handling delegates to `apps.forms.engine.FormEngine`:
   scan → resolve → validate → execute → rescan.
   `apps.applications.intelligence` observes each transition and supplies
   adaptive hints from learned patterns.
4. Unresolved questions go through the HITL path (Flow 5).
5. At the review stage, `if not self.auto_submit:` the agent stops at
   `ready_to_submit` (`apps/applications/application.py:2109`).
6. When submission is allowed, `apps.applications.easy_apply.submit_application`
   clicks the final control and then **verifies** the outcome
   (`_wait_for_submission_confirmation`).

---

## Flow 4 — Queue-driven application worker (approval-gated)

Trigger:

```bash
python manage.py application_worker --limit 10
python manage.py application_submit --job-id <ID>
python manage.py application_submit --job-id <ID> --submit
```

### Steps

1. **Claim.** `apps.discovery.queue.claim_next(worker_id)` atomically
   claims `QUEUED` jobs and writes `claimed_by`, `claimed_at` and
   `claim_expires_at`. `claim_specific(job_id, worker_id)` does the same
   for one job.
2. **Idempotency check.**
   `IdempotencyStore.already_submitted(provider, job_id, applicant_id)` —
   if the job was already submitted, the worker sets `SUBMITTED` and stops.
3. **Provider lookup.** An unknown provider sets `FAILED` and stops.
4. **Approval gate (optional since 2026-11-29,
   `applications.require_per_job_approval`).** `is_approved(job.id)`
   (`apps/applications/readiness.py`) — when required, no approval means
   `AWAITING_HUMAN_REVIEW` and a hard stop. The approval ledger is
   `data/review_approvals.jsonl`; approval is per job id, never "all".
5. **Record the start.** `IdempotencyStore.record_submission_started(...)`.
6. **Revalidate.** `provider.revalidate(job)`:
   `expired` → `EXPIRED`; `auth_required` / `challenge` / `changed` /
   `unknown` → `REQUIRES_HUMAN`.
7. **Apply.** `provider.apply(job)`.
   - `ApplicationUnknownOutcome` → `UNKNOWN_SUBMISSION_STATE` plus
     `submission_unknown=True` on the row. Never resubmitted.
   - Any other exception → `FAILED`.
8. **Verify.** An outcome that claims `SUBMITTED` but is not `verified`
   is downgraded to `UNKNOWN_SUBMISSION_STATE` — a click is never treated
   as proof.
9. **Persist.** `IdempotencyStore.mark_submitted(...)` and
   `queue.set_status(job.id, ...)`.
10. **Release.** The claim lease is released; `recover_expired_claims`
    returns abandoned `PREPARING` jobs to `QUEUED` unless their
    submission state is unknown.

### The `application_submit` command

`apps/applications/management/commands/application_submit.py` is
dry-run by default. Real submission requires **all** of:

- `--submit` on the command line,
- an explicit per-job approval in the review ledger (only when
  `applications.require_per_job_approval` is true),
- `JOBAGENT_ALLOW_SUBMIT=1` in the environment,
- a passing readiness gate,
- a recognised submit control.

When the click cannot be reconciled with a confirmation, the job is
recorded as `UNKNOWN_SUBMISSION_STATE` and `submission_unknown` is set.

---

## Flow 5 — Human-in-the-loop question round trip

Trigger: the application agent cannot resolve a required field.

1. **Ask.** `apps/applications/services.request_user_answer(...)` (or
   `request_user_answer_auto_token`) creates a `PendingUserQuestion`
   with a collision-safe token and marks the application
   `WAITING_FOR_USER`.
2. **Checkpoint.** `apps/applications/services.ResumeCheckpoint` holds
   the serializable state needed to resume. **Live Playwright objects are
   never serialized.**
3. **Notify.** `apps/applications/application.py:_send_telegram_hitl_question`
   sends the question to the authorized Telegram chat.
4. **Answer.** The operator replies. The answer arrives at
   `POST /api/webhooks/telegram/` (`apps/notifications/webhook.py`) or
   through the long-poll command (`manage.py telegram_poll`).
5. **Validate.** The webhook verifies the Telegram secret token, the
   sender identity (`TELEGRAM_ALLOWED_USER_ID` or the database binding)
   and the answer against the question's answer type and options.
6. **Record.** `apps/notifications/models.py:TelegramUpdate` stores one
   row per inbound Telegram `update_id` — this is the transport-level
   idempotency key.
7. **Resume.** `handle_user_answer(...)` persists the answer and marks
   the application `READY_TO_RESUME`; the run resumes from the
   checkpoint.

---

## Flow 6 — External application queue (Google Forms)

Trigger:

```bash
python manage.py run_google_forms_worker --once
python manage.py run_google_forms_worker --workers 4
```

1. **Enqueue.** `apps/external_applications/queue.enqueue_external_application()`
   dedupes on the normalized URL. An item that was queued, processed,
   submitted, failed or skipped is not re-inserted.
2. **Detect.** `apps/external_applications/detector.detect_application_provider(url)`
   classifies the URL as `GOOGLE_FORMS`, `UNKNOWN` (a real external URL
   with no worker) or `NONE`. All provider-specific hostnames live in
   that one module.
3. **Claim.** `claim_pending(provider)` atomically claims up to `limit`
   pending items, increments `attempts` and records `started_at`.
4. **Process.** `apps/external_applications/google_forms/worker.process_item`
   extracts the form structure in one browser round trip
   (`extractor.extract_fields`), resolves answers through the *existing*
   `apps.forms.resolver.FormResolver` (no parallel profile system),
   fills and validates them, then submits.
5. **Verify.** `submitter.verify_submission(page)` inspects the page
   after submission; `is_confirmation_text` / `is_confirmation_url`
   decide whether the submission is confirmed.
6. **Record.** `mark_submitted`, `mark_failed` (requeue with exponential
   backoff while retries remain) or `mark_skipped`.

The LinkedIn workflow never waits on this worker.

---

## Flow 7 — Outreach (people)

Trigger:

```bash
python main.py --people-outreach
python main.py --people-queue-status
python main.py --people-review
```

`apps/outreach/people_workflow.py:CompanyPeopleWorkflow` runs
company → people page → extraction → classification → ranking →
persistence → review → connection requests. All LinkedIn DOM specifics
live behind `apps/outreach/people_parser` and `apps/outreach/connect`;
all pacing goes through `apps.pacing`; protection detection raises
`LinkedInProtectionError` and halts the run.

Connection requests are sent **without a note** by default, and only
when the visible UI state is unambiguously `NOT_CONNECTED`
(`apps/outreach/connect.py`). Ambiguity results in `UNKNOWN` and no
action.

---

## Flow 8 — Daily career-page monitor

Trigger:

```bash
python main.py --monitor --scan-only
python main.py --monitor --limit 5
```

`apps/jobboards/daily_runner.py:run_daily_monitor()`:

1. Sync the page registry from `config/career_pages.txt`
   (`page_store.sync_registry`).
2. Visit every enabled page and extract the postings using the same
   discovery logic as the application agent.
3. Fingerprint each posting (`page_store.job_fingerprint`) and diff
   against the SQLite snapshot to find new openings.
4. Apply to new openings under the caps and the remote-only gate,
   skipping already-applied postings.
5. Write a JSON report under `data/reports/`.
