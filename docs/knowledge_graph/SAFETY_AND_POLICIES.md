---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Safety and policies

The rules that protect the operator's account, the applicant's data and
the target site's terms. Each rule below names the **enforcing code**
and, where one exists, the **test** that proves it.

A rule that is only written down is marked `documented_not_recently_verified`.
A rule that is enforced in code is marked `verified_from_source`. A rule
with a named automated test is marked `verified_by_test`.

---

## S1 — Final submission is opt-in

**Status:** `verified_from_source`

The README says *"Keep `"auto_submit": false` until you have inspected
the agent's behavior."* The **current code does not default to false**,
and this is a real discrepancy — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K1.

What the code does:

| Layer | Default | Enforcement |
| --- | --- | --- |
| CLI | `--auto-submit` must be passed | `main.py:_resolve_auto_submit` (`main.py:536`) — `--dry-run` always wins and forces dry-run even when `--auto-submit` or the config asks for submission |
| Board adapters | `BoardContext.auto_submit = False` (`apps/jobboards/boards/base.py:25`) | Every adapter checks `self.ctx.auto_submit` before the final click: `glassdoor.py:679`, `naukri.py:683`, `indeed.py:1756`, `wellfound.py:997` |
| Application agent | `auto_submit: bool = False` (`apps/applications/application.py:81`) | `application.py:2109` — `if not self.auto_submit:` stops at `ready_to_submit` |
| Easy Apply | `submit_application(page, auto_submit=False)` (`apps/applications/easy_apply.py:2020`) | With `auto_submit=False` the flow stops at the review stage |
| Browser executor | `auto_submit: bool = False` (`apps/browser/browser.py:48`) | `browser.py:204` refuses to submit and says *"Set auto_submit=true after …"* |
| Django config | `JobAgentConfig.auto_submit = models.BooleanField(default=True)` (`apps/configs/models.py:91`) | Read through `apps/configs/runtime.py:90` |
| Management command | dry-run by default | `manage.py application_submit` requires `--submit` **and** an approval **and** `JOBAGENT_ALLOW_SUBMIT=1` |

**Consequence for an agent:** never assume `auto_submit` is off. Check
where the value comes from for the code path you touch.

---

## S2 — Submission needs four independent things

**Status:** `verified_from_source` (command) / `verified_by_test` (worker)

`manage.py application_submit` performs a submission only when **all**
of these hold:

1. `--submit` is on the command line,
2. the exact job id has an approval in `data/review_approvals.jsonl`
   (`apps/applications/readiness.py:is_approved`),
3. `JOBAGENT_ALLOW_SUBMIT=1` is in the environment
   (`apps/applications/management/commands/application_submit.py:160`),
4. the readiness gate passes.

`ApplicationWorker.process_job` (`apps/applications/worker.py:44`)
enforces (2) independently: without an approval the job is moved to
`AWAITING_HUMAN_REVIEW` and the worker returns immediately.

---

## S3 — The readiness gate blocks on any unknown

**Status:** `verified_from_source`

`apps/applications/readiness.py:readiness_gate(data)` evaluates explicit
checks and appends a blocker for each failure. **Any unknown blocks.**
The gate checks, among others:

- the application URL matches the queued job,
- no required field is unresolved,
- required fields are *verified* against live state, not merely filled,
- documents that are required are attached,
- no validation errors,
- the job was not already submitted,
- the submission state is not unknown,
- the idempotency ledger is clear,
- the claim is held by the requesting worker.

`render_review(job, readiness, extra)` produces the human-readable
evidence bundle an approver reads before approving.

---

## S4 — Approval is per job, never "all"

**Status:** `verified_from_source` + `verified_by_test`

`apps/applications/readiness.py:approve(job_id, approver, ledger)`
raises `ValueError` when `job_id` is a string or one of `"all"`, `"*"`,
`0`, `"0"`. `is_approved(job_id, ledger)` returns `True` only for that
exact integer id.

Ledger: `data/review_approvals.jsonl`, one JSON object per line:
`{"job_id": <int>, "approver": "<str>", "at": <epoch float>}`.

**The ledger is a safety artifact.** An approval in it authorises one
real submission, so its location and its contents are protected:

| Property | Where | Status |
| --- | --- | --- |
| The path is absolute and rooted at the repository, so it never depends on the working directory | `apps/applications/readiness.py:APPROVAL_LEDGER` | `verified_from_source` |
| The default is resolved **at call time** (`resolve_ledger()`), so a caller can redirect it — a captured function default argument would make that impossible | `apps/applications/readiness.py` | `verified_by_test` (`tests/test_approval_ledger_isolation.py`) |
| The test suite can never read or write it: an autouse fixture rebinds the default to a temp file and hashes the operator's file before and after every test | `tests/conftest.py:_isolated_approval_ledger` | `verified_by_test` |
| An authorization can be cancelled **without deleting the record** (`revoke()` appends a revocation; the latest record for a job id wins) | `apps/applications/readiness.py` | `verified_by_test` |
| The operator can audit, revoke or prune the ledger explicitly; `prune` needs `--apply` and writes a timestamped backup first | `manage.py approval_ledger` | `verified_from_source` |

**Provenance rule:** only an operator approval may live in the ledger.
A record written by a test is a defect, not a harmless artifact — the
e2e suite once wrote 110 `{"job_id": 1, "approver": "test"}` records
into the operator's file (2026-10-17 → 2026-10-20). They were removed
on 2026-10-19 with the operator's approval; two byte-identical backups
remain (`data/backups/review_approvals.backup.20261019T194238Z.jsonl`
and `data/review_approvals.jsonl.backup.20261019T203628Z`).

---

## S5 — A click is never treated as success

**Status:** `verified_from_source`

- `apps/applications/easy_apply.py:_wait_for_submission_confirmation`
  polls for a real confirmation. `_collect_confirmation_evidence` returns
  structured evidence identifiers — **never raw page text**.
  `_confirmation_result_from_evidence` maps evidence to
  `CONFIRMED` / `NEEDS_REVIEW` / `FAILED`.
- `apps/applications/worker.py:process_job` downgrades an unverified
  `SUBMITTED` outcome to `UNKNOWN_SUBMISSION_STATE` and sets
  `submission_unknown=True` on the row.
- `manage.py application_submit` checks
  `is_confirmation_text(text)` / `is_confirmation_url(url)` before
  recording a success; otherwise it records
  `UNKNOWN_SUBMISSION_STATE`.

---

## S6 — Unknown submission states are never auto-resubmitted

**Status:** `verified_from_source`

- `apps/pacing/state_machine.py` — `UNKNOWN_SUBMISSION_STATE` can only
  transition to `SUBMITTED`, `REQUIRES_HUMAN` or `FAILED`. There is **no**
  edge back to `QUEUED`.
- `apps/discovery/queue.py:recover_expired_claims` returns expired
  `PREPARING` jobs to `QUEUED` **except** jobs whose submission state is
  unknown.
- `apps/pacing/idempotency.py:mark_unknown` records the outcome in the
  `application_submissions` ledger so `already_submitted` can see it.

---

## S7 — Idempotency

**Status:** `verified_from_source`

`apps/pacing/idempotency.py`:

- `build_idempotency_key(provider, job_id, applicant_id)`,
- `IdempotencyStore.already_submitted(...)` — checked **before** any
  provider work starts,
- `record_submission_started(...)` before the attempt,
- `mark_submitted(...)` / `mark_unknown(...)` afterwards,
- `duplicate_prevention_count()` for reporting.

The transport-level twin is `notifications_telegram_update`: one row per
inbound Telegram `update_id`, so a retried webhook delivery cannot
answer the same question twice.

---

## S8 — Discovery-only cannot apply

**Status:** `verified_from_source`

`main.py:run_discovery_only` (`main.py:1540`) constructs the board
context with `auto_submit=False` and `dry_run=True`, and **never calls
`apply_to_job`** and never takes a queue claim. The module docstring
states this explicitly.

CLI guards:

- `--discover-only` rejects `--auto-submit`.
- `--enrich` is impossible without `--discover-only`.
- `--allow-retry` is the only thing that re-attempts a `discovered` row;
  a plain or unseen-only run skips it.

Browser-board discovery additionally never takes a queue claim: the
tracking row is written with `status='discovered'` through
`AppliedJobsLogger.record()`, and `claim()` is only reached from the
apply pipeline.

---

## S8b — The authorized Indeed browser mode is discovery-only

**Status:** `verified_by_test`

`apps/jobboards/boards/indeed.py` has **two independent** switches:

| Guard | Switch | Default |
| --- | --- | --- |
| Discovery | `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1` | off |
| Submission | `JOBAGENT_INDEED_AUTHORIZED_APPLY=1` | off |

`assert_indeed_apply_authorized()` requires **both**, so enabling browser
discovery never enables automated Indeed Apply (which Indeed's Terms of
Service prohibit separately). The adapter also **never types credentials**
into a login form: a missing session is reported and the operator signs in
manually (`python main.py --browser-login`).

A checkpoint, access denial or HTTP 429 stops the source for that run
(`IndeedSessionBlocked` / `SourceRateLimited`); there is no bypass, no
stealth and no proxy evasion — see [[docs/knowledge_graph/KNOWN_ISSUES]] #K17.

---

## S9 — Browser profiles are physically separate

**Status:** `verified_from_source`

`apps/browser/manager.py` maintains two separate persistent profiles:

- **discovery** — search and extract only, no application session,
- **application** — the operator's authenticated profile, no discovery
  search.

`JOBAGENT_BROWSER_USER_DATA_DIR` points the application profile at a
browser user-data root instead of the isolated JobAgent directory.
`manager._clear_stale_lock()` removes a `SingletonLock` left by a crashed
browser, and `_chrome_profile_in_use()` refuses to touch a profile whose
lock points at a live process.

One bounded exception exists: the **operator-enabled authorized Indeed
browser mode** runs board discovery on the application-role context,
because that mode is defined as "a real, visible, operator-driven Chrome
session". The operator's everyday Chrome profile is still never used
(Chrome 136+ blocks remote debugging against the default user-data
directory, and the manager refuses it explicitly); the profile used is a
dedicated automation copy. See [[docs/knowledge_graph/KNOWN_ISSUES]] #K16.

The profile directory is `data/browser_profile/`, which is git-ignored.
Credentials never go into `config/profile.json`.

Detail: [[docs/knowledge_graph/systems/Browser]] and `docs/browser_profile.md`.

---

## S10 — Anti-bot protection is detected, never bypassed

**Status:** `verified_from_source`

- `apps/browser/detector.is_security_challenge(page)` validates *actual
  challenge content*, not just URL markers.
- `apps/applications/easy_apply.security_check(page)` is deliberately
  conservative: it refuses to interact with a page that may need manual
  help.
- `apps/applications/application_method.detect_application_method` returns
  `AUTH_REQUIRED` or `CHECKPOINT` instead of acting.
- `apps/jobboards/search.py` and the outreach workflow raise
  `LinkedInProtectionError` and halt the run.
- `apps/authagent/auth_universal` raises `AuthChallengeRequired` and
  pauses for a human.

There is no CAPTCHA-solving code in this repository, and adding one
would violate the project's stated safety rules.

---

## S11 — Pacing and rate limits

**Status:** `verified_from_source`

`apps.pacing.controller.PacingController` is the single place where
meaningful waits happen. `config/automation.yaml` defines the delay
ranges per stage (`filters`, `jobDetails`, `applicationStart`,
`formTransition`, `uploadCompletion`, `postSubmit`) and per-provider
policies.

`config/automation.yaml` also records an autonomy flag per provider:
`linkedin.autonomousSubmissionAllowed: false` and
`wellfound.autonomousSubmissionAllowed: false`; `greenhouse`, `lever`,
`ashby`, `workday` and `google_forms` are `true`.

Jitter exists only to avoid synchronised worker bursts
(`apps/pacing/backoff.py`) — it is explicitly **not** used to evade a
provider's protections.

---

## S12 — Remote-only policy

**Status:** `verified_from_source`

`apps/jobboards/remote_filter.py`:

- `check_job_remote(title, location, description, source, enabled)` is
  the gatekeeper for postings; it raises `RemoteOnlyRejection` when
  remote-only mode is enabled and the job is not verifiably remote.
- `check_question_remote(question)` is the equivalent gate for individual
  form questions, with two tiers: strong onsite-demand phrasings and
  weaker preference phrasings.
- `remote_region_is_eligible(remote_region, authorized_countries)`
  requires a *known* region compatible with explicit work-authorisation
  facts. A bare "Remote" label leaves the region `unspecified` and does
  not by itself satisfy the policy.

---

## S13 — Source failure isolation

**Status:** `verified_from_source`

A failing source never stops the engine. `_run_source` records the
failure, updates the source health, increments the run's failure counter
and returns; the loop continues with the next source. ATS configuration
errors (`ATSConfigurationError`) are never retried and never trip a
circuit breaker; only `ATSTransientError` is retried.

---

## S14 — Personal data handling

**Status:** `verified_from_source`

- `apps/applications/harvest.py` reads unresolved questions only from
  applications in `needs_review`; it is read-only with respect to the
  application record.
- `apps/observability/pii.py` scrubs personal data from observability
  payloads.
- `apps/applications/timing.py` records only durations and stage names —
  never applicant answers, secrets or page content.
- `apps/applications/exploration/redact.py` redacts exploration
  artifacts.
- `apps/notifications/webhook.py` validates the sender identity
  (`TELEGRAM_ALLOWED_USER_ID` or the database binding) before acting on
  an inbound message.
- `apps/authagent/auth_universal.resolve_credentials(site)` reads
  credentials from the environment only. The browser profile holds the
  session.

---

## S15 — The knowledge-graph tooling itself is safe to run

**Status:** `verified_from_source`

`scripts/knowledge_graph.py` performs **static analysis only**. It:

- never imports Django, never opens a browser, never launches Playwright,
- never submits an application,
- never reads `.env`, `config/profile.json`, `config/facts.json`,
  `config/knowledge.json` or the browser profile,
- never touches the network,
- writes only under `docs/knowledge_graph/generated/`,
- refuses to write outside that directory (an explicit guard, not a
  convention).

`tests/test_knowledge_graph.py` asserts these properties.
