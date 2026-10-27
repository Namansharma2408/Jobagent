---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Data model

Every store JobAgent writes to, who owns it, and how job identity and
deduplication actually work.

## The three store families

### 1. Django ORM — `data/jobagent.db`

Configured in `jobagent_django/settings.py` (`DATABASES.default`,
SQLite, `timeout=20` for concurrent SQLAlchemy writers).

| Table | Model | Module |
| --- | --- | --- |
| `discovered_jobs` | `DiscoveredJob` | `apps/discovery/models.py` |
| `job_snapshots` | `JobSnapshot` | `apps/discovery/models.py` |
| `discovery_runs` | `DiscoveryRun` | `apps/discovery/models.py` |
| `job_discovery_sources` | `JobDiscoverySource` | `apps/discovery/models.py` |
| `ats_companies` | `ATSCompany` | `apps/discovery/models.py` |
| `job_sources` | `JobSource` | `apps/discovery/models.py` |
| `applications` | `Application` | `apps/applications/models.py` |
| `application_questions` | `ApplicationQuestion` | `apps/applications/models.py` |
| `user_questions` | `UserQuestion` | `apps/applications/models.py` |
| `notifications_pending_user_question` | `PendingUserQuestion` | `apps/notifications/models.py` |
| `notifications_telegram_identity` | `TelegramBotIdentity` | `apps/notifications/models.py` |
| `notifications_telegram_update` | `TelegramUpdate` | `apps/notifications/models.py` |
| `candidate_entities` | `CandidateEntity` | `apps/graph/models.py` |
| `candidate_facts` | `CandidateFact` | `apps/graph/models.py` |
| `candidate_relationships` | `CandidateRelationship` | `apps/graph/models.py` |
| `questions`, `question_aliases`, `question_keywords` | `Question`, `QuestionAlias`, `QuestionKeyword` | `apps/questions/models.py` (`managed = False`, pinned to the legacy SQLAlchemy tables) |
| `profile_applicantfact` (+ history, conflict, question status, document) | `apps/profile/models.py` | `apps/profile/models.py` |
| `llm_runs`, `audit_log`, `system_settings` | `apps/observability/models.py` | `apps/observability/models.py` |
| `external_applications` | `ExternalApplication` | `apps/external_applications/models.py` |
| `jobagentconfig`, `searchkeyword`, `agentrun`, `searchrunstat`, `processedjob`, `agenterror`, `careerpage` | `apps/configs/models.py` | `apps/configs/models.py` |

### 2. SQLAlchemy knowledge database — `apps/knowledge/db/models.py`

Separate engine (`apps/knowledge/db/engine.py`). Tables: `Question`,
`QuestionAlias`, `CandidateEntity`, `CandidateFact`,
`CandidateRelationship`, `Application`, `ApplicationQuestion`,
`UserQuestion`, `LLMRun`, `AuditLog`, `SystemSetting`, `QuestionKeyword`.
The Django models in `apps/graph` and `apps/questions` are a *port* of
this schema so both layers can share `data/jobagent.db` without either
rewriting it.

### 3. Standalone SQLite files (one concern per file)

| Table | Owner module | Purpose |
| --- | --- | --- |
| `applied_jobs_tracking` | `apps/applications/sqlite_logger.py` | Browser-board job tracking (the classic path) |
| `application_submissions` | `apps/pacing/idempotency.py` | Idempotency ledger |
| `application_queue` | `apps/pacing/scheduler.py` | Persistent application scheduler |
| `source_rate_limits` | `apps/jobboards/rate_limit.py` | Per-source backoff state |
| `pages`, `seen_jobs`, `meta` | `apps/jobboards/page_store.py` | Career-page registry and seen-job snapshot |
| `linkedin_people_candidates`, `people_exploration_lock`, `people_schema_migrations` | `apps/outreach` | People-outreach queue |
| `answer_log`, `questions`, `question_story_map`, `stories` | `apps/knowledge` / `apps/interview_bank` | Answer and question history |

## The two discovery persistence pathways

These are **not** unified. This is the single most important data-model
fact in the repository.

### Pathway A — browser boards → `applied_jobs_tracking`

Owner: `apps/applications/sqlite_logger.py:SQLiteAppliedJobsLogger`.

Schema (created and migrated in `_init_db`):

```sql
CREATE TABLE IF NOT EXISTS applied_jobs_tracking (
    job_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    company TEXT,
    status TEXT NOT NULL,
    note TEXT,
    application_type TEXT,
    application_url TEXT,
    canonical_url TEXT NOT NULL DEFAULT '',
    identity_fingerprint TEXT NOT NULL DEFAULT '',
    remote INTEGER NOT NULL DEFAULT 0,
    remote_region TEXT NOT NULL DEFAULT '',
    search_keyword TEXT,
    location TEXT,
    salary_text TEXT,
    job_description TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
```

`job_description` was added on 2026-10-20 (backward-compatible
`ALTER TABLE`, nullable) so a discovery-only run can persist the
description it actually observed on a listing's detail page.

**Sparse-merge contract:** when a row already exists, an *empty* incoming
value never erases a stored one (`company`, `location`, `salary_text`,
`note`, `remote_region`, `search_keyword`, `job_description`). The status
is always the latest observed status — status transitions are meaningful,
fields are not. `update_observed_fields()` fills only the fields that are
still empty and never touches the status; it is what a repeated
discovery run uses to add an enriched description to a row that already
existed.

Identity rules:

- `job_id` — the primary key. For LinkedIn this is the board job id.
- `canonical_url` — `_canonical_url()` lowercases scheme and host,
  strips trailing `/`, drops `utm_*`/`trk`/`ref`/`source`/`trackingid`
  query parameters and sorts the remaining query.
- `identity_fingerprint` — `_identity_fingerprint(company, title, location)`
  = sha256 of the three casefolded, whitespace-collapsed values joined by
  `|`. Empty when any of the three is missing.

Status values used by this path include `discovered` (written by
`main.py:run_discovery_only`), `processing`, `applied`,
`needs_review`, `failed` and `skipped` — see `SQLiteAppliedJobsLogger.record`
and `get_job_status`.

This table is what `main.py --discover-only` writes to
(`run_discovery_only`, `main.py:1540`), and it is what
`ever_seen`/`already_processed`/`was_applied_successfully` consult.

### Pathway B — source-driven ATS discovery → `discovered_jobs`

Owner: `apps/discovery/models.py:DiscoveredJob` (Django ORM).

Key fields: `provider`, `external_job_id`, `canonical_url`, `title`,
`company`, `description`, `location`, `remote`, `employment_type`,
`salary_min`, `salary_max`, `currency`, `skills` (JSON), `score`,
`status`, `application_url`, `application_provider`, `source_metadata`
(JSON), `content_hash`, `parser_version`, `schema_version`, `claimed_by`,
`claimed_at`, `claim_expires_at`, `submission_unknown`, `first_seen_at`,
`last_seen_at`, `last_fetched_at`, `last_verified_at`.

Indexes: `(status, score)`, `(provider, external_job_id)`,
`(claim_expires_at)`, `(first_seen_at)`. Two unique constraints
(`provider` + `external_job_id`, and the canonical-URL fallback).

Identity rules — `apps/discovery/identity.py`:

- `canonicalize_url(url)` — drops the tracking parameters in
  `TRACKING_PARAMS` (`utm_*`, `fbclid`, `gclid`), lowercases scheme and
  host, keeps non-default ports, strips a trailing `/`, sorts the query,
  and drops the fragment.
- `job_identity(provider, external_job_id, canonical_url)` —
  `sha256(f"{provider}:{external_job_id or canonical_url}")[:32]`.
  The provider is always part of the key: two providers may legitimately
  publish the same posting id.
- `content_hash(text)` — sha256 of the stripped text.
- `job_content_hash(normalized)` — sha256 over the *mutable discovery
  fields only* (title, description, location, remote, employment type,
  salary min/max, currency, application URL, workplace type, department),
  joined with `\x1f`. Timestamps and scores are excluded on purpose, so
  an unchanged posting produces no write.

Provenance: `DiscoveryRun` (one per engine run),
`JobDiscoverySource` (one per job per run) and `JobSnapshot` (one per
observed raw posting).

### Consequence

A job found by LinkedIn browser discovery and the same job found by an
ATS provider are **different rows in different databases** with different
identity rules. The application worker consumes pathway B; `main.py`
consumes pathway A. They are not reconciled by any code in the current
tree. Treat cross-pathway deduplication as an open design question, not
an implemented feature — see [[docs/knowledge_graph/decisions/ADR-0002]] and [[docs/knowledge_graph/KNOWN_ISSUES]].

## Application tracking states

Two vocabularies again.

### `ApplicationState` — `apps/pacing/state_machine.py`

The queue vocabulary used by `apps.discovery.queue` and
`apps.applications.worker`:

`DISCOVERED`, `FILTERED`, `QUEUED`, `PREPARING`, `READY`,
`AWAITING_HUMAN_REVIEW`, `SUBMITTING`, `VERIFYING`, `SUBMITTED`, `FAILED`,
`BLOCKED`, `RATE_LIMITED`, `REQUIRES_VERIFICATION`, `REQUIRES_HUMAN`,
`DUPLICATE`, `UNKNOWN_SUBMISSION_STATE`, `EXPIRED`.

- Terminal: `SUBMITTED`, `BLOCKED`, `DUPLICATE`.
- `FAILED → QUEUED` is allowed only for a bounded retry, enforced by the
  caller.
- `EXPIRED → QUEUED` is allowed only via explicit human action.
- `UNKNOWN_SUBMISSION_STATE` never returns to `QUEUED`.

### `ApplicationWorkflowState` — `apps/applications/intelligence/workflow_state.py`

The in-run vocabulary: `DISCOVERED`, `QUEUED`, `OPENING_JOB`, `OPENED`,
`EASY_APPLY_DETECTED`, `APPLICATION_OPENING`, `FORM_DETECTED`,
`FORM_PROCESSING`, `NEXT_TRANSITION`, `REVIEW`, `SUBMIT_READY`,
`SUBMISSION_ATTEMPTED`, `CONFIRMING`, `CONFIRMED`, `NEEDS_REVIEW`,
`SKIPPED`, `BLOCKED`, `FAILED`, `SUBMISSION_UNCERTAIN`,
`EXTERNAL_APPLICATION`, `AUTH_REQUIRED`, `SECURITY_CHALLENGE`,
`JOB_UNAVAILABLE`, `NO_APPLY_PATH`.

Sets exported by the module: `TERMINAL_STATES`, `SUCCESS_STATES`
(`CONFIRMED`), `REVIEW_REQUIRED_STATES` (`NEEDS_REVIEW`,
`SUBMISSION_UNCERTAIN`), `FAILURE_STATES`, `SKIP_STATES`.

## Queue transitions and claim leases

`apps/discovery/queue.py`:

- `mark_ready(job, threshold)` — moves a discovered job to `QUEUED` when
  it passes the score gate.
- `claim_next(worker_id)` / `claim_specific(job_id, worker_id)` — atomic
  claim; a job must be `QUEUED` and non-ambiguous.
- `renew_lease(job_id, worker_id)` — only the owning worker in `PREPARING`
  may renew.
- `release(job_id, status)` — when `claimed_by` is given, the release
  only applies if that worker still holds the claim; a stale worker can
  never release someone else's claim.
- `recover_expired_claims(now)` — returns expired `PREPARING` jobs to
  `QUEUED` **except** jobs whose submission state is unknown; those stay
  in `UNKNOWN_SUBMISSION_STATE` and are never auto-resubmitted.

## Approval records

| Record | Where | Shape |
| --- | --- | --- |
| Per-job submission approval | `data/review_approvals.jsonl` | One JSON object per line: `{"job_id": int, "approver": str, "at": float}` |
| Per-job approval revocation | `data/review_approvals.jsonl` | Same file, append-only: `{"job_id": int, "approver": str, "revoked": true, "reason": str, "at": float}`. The **latest** record for a job id decides, so a revocation cancels an earlier approval without deleting it |
| Pending HITL question | `notifications_pending_user_question` | Django model `PendingUserQuestion` (Telegram-only) |
| Application-level question | `application_questions` | Django model `ApplicationQuestion` |
| Answered question | `user_questions` | Django model `UserQuestion` |
| Inbound Telegram idempotency | `notifications_telegram_update` | One row per Telegram `update_id` |

`apps.applications.readiness.approve(job_id, approver, ledger)` refuses a
string job id and the values `"all"`, `"*"` and `0` — approval is always
for one specific job.

## Enrichment fields

`DiscoveredJob.source_metadata` (JSON) holds provider-specific extras;
`JobSnapshot.raw_metadata` holds the raw provider payload for a posting;
`JobDiscoverySource.source_metadata` records which source produced a job
in a run. `JobAgentConfig` and `SearchKeyword` carry per-keyword
telemetry (`unique_job_ratio`, `time_since_last_used`).

## Retry and terminal-state semantics

- `apps.core.failure.RetryPolicy` — bounded retries, exponential
  backoff, per-failure-class maxima and initial backoff.
- `apps.pacing.backoff.compute_backoff_ms` — precedence:
  provider `Retry-After` > provider config > local exponential default.
  Jitter only avoids synchronised worker bursts; it is never used to
  evade a provider's protections.
- `apps.pacing.circuit_breaker` — per provider: CLOSED → OPEN after the
  failure threshold, OPEN → HALF_OPEN after the cooldown, HALF_OPEN →
  CLOSED on success, HALF_OPEN → OPEN on failure.
- `apps.pacing.scheduler.recover_interrupted` — `RUNNING` entries found at
  startup are demoted to `UNKNOWN`, so submission state is verified
  externally before any resume decision.
