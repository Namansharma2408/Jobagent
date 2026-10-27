---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Persistence

Every store, who owns it, and the rules for writing to it. The full
field-level reference is in [[docs/knowledge_graph/DATA_MODEL]]; this note is the ownership
map.

## Ownership rule

**A subsystem owns the tables it writes.** JobAgent currently has three
families of storage and no cross-family transaction. Anything that reads
one store and writes another does so explicitly, and that boundary is
usually where the interesting bugs live.

## 1. Django ORM — `data/jobagent.db`

Configured in `jobagent_django/settings.py`:

```python
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": BASE_DIR / "data" / "jobagent.db",
    "OPTIONS": {"timeout": 20},
}}
```

The `timeout: 20` exists because the SQLAlchemy knowledge layer still
writes from other threads and processes; the SQLite backend waits
instead of failing immediately on a locked database.

**Owners**

| App | Tables |
| --- | --- |
| `apps.discovery` | `discovered_jobs`, `job_snapshots`, `discovery_runs`, `job_discovery_sources`, `ats_companies`, `job_sources` |
| `apps.applications` | `applications`, `application_questions`, `user_questions` |
| `apps.notifications` | `notifications_pending_user_question`, `notifications_telegram_identity`, `notifications_telegram_update` |
| `apps.graph` | `candidate_entities`, `candidate_facts`, `candidate_relationships` |
| `apps.questions` | `questions`, `question_aliases`, `question_keywords` (`managed = False` — pinned to the legacy SQLAlchemy tables) |
| `apps.profile` | `profile_applicantfact` + history / conflict / question status / document |
| `apps.observability` | `llm_runs`, `audit_log`, `system_settings` |
| `apps.external_applications` | `external_applications` |
| `apps.configs` | `jobagentconfig`, `searchkeyword`, `agentrun`, `searchrunstat`, `processedjob`, `agenterror`, `careerpage` |

Migrations live under `apps/<app>/migrations/`.

## 2. SQLAlchemy knowledge database

`apps/knowledge/db/engine.py` + `apps/knowledge/db/models.py`.
Tables: `Question`, `QuestionAlias`, `CandidateEntity`, `CandidateFact`,
`CandidateRelationship`, `Application`, `ApplicationQuestion`,
`UserQuestion`, `LLMRun`, `AuditLog`, `SystemSetting`, `QuestionKeyword`.

`apps/graph/models.py` and `apps/questions/models.py` are a **Django port
of this schema**, deliberately `managed = False` where the legacy tables
must not be rewritten. The two layers share one SQLite file.

`apps/knowledge/db/repository.py` holds the repository classes:
`QuestionRepository`, `GraphRepository`, `ApplicationRepository`,
`UserQuestionRepository`, `LLMRunRepository`, `AuditLogRepository`,
`SystemSettingRepository`.

## 3. Standalone SQLite files

One concern per file, each with its own owner module.

| Table | Owner | Lifetime |
| --- | --- | --- |
| `applied_jobs_tracking` | `apps/applications/sqlite_logger.py` | The browser board path's job record |
| `application_submissions` | `apps/pacing/idempotency.py` | The idempotency ledger |
| `application_queue` | `apps/pacing/scheduler.py` | The persistent scheduler |
| `source_rate_limits` | `apps/jobboards/rate_limit.py` | Per-source backoff state |
| `pages`, `seen_jobs`, `meta` | `apps/jobboards/page_store.py` | Career-page registry and snapshot |
| `linkedin_people_candidates`, `people_exploration_lock`, `people_schema_migrations` | `apps/outreach` | People-outreach queue |
| `answer_log`, `questions`, `question_story_map`, `stories` | `apps/knowledge`, `apps/interview_bank` | Answer and question history |

`apps/applications/sqlite_logger.py:_init_db` creates the
`applied_jobs_tracking` table and **migrates it in place** — it adds
`canonical_url`, `identity_fingerprint`, `remote` and `remote_region`
columns when they are missing and backfills the identity columns for
legacy rows. That is a live schema migration running at logger
construction. The nullable `job_description` column was added the same
way on 2026-10-20.

### `applied_jobs_tracking` write contract

`SQLiteAppliedJobsLogger.record()` writes with a **sparse merge**: an
empty incoming value never erases a stored one (`company`, `location`,
`salary_text`, `note`, `remote_region`, `search_keyword`,
`job_description`), so a later, thinner observation cannot destroy data
that was observed earlier. The status is always the latest observed
status — status transitions are meaningful, fields are not.

`update_observed_fields()` fills only the still-empty fields and never
touches the status; it is what a repeated discovery run uses to add an
enriched description to a row that already existed.

## Configuration storage

`apps/configs` is a **managed** Django app that replaced the JSON file
configuration. `apps/configs/services.py` states the rule plainly:
the Django database is the single source of truth for runtime
configuration, and the legacy JSON configuration exists only for
migration.

- `JobAgentConfig.get_config()` — the singleton.
- `get_runtime_config()` — the dictionary shape `main.py` expects.
- `load_legacy_search_config()` / `migrate_from_json()` — migration only.

The `config/` directory still holds `profile.json`, `facts.json`,
`knowledge.json`, `answer_cache.json`, `semantic_index.json` and
`people_campaign.yaml`. These are **applicant data and runtime state**,
not architecture. They are deliberately excluded from the knowledge-graph
index — see the indexer's configuration allowlist.

## Secrets

`.env` holds secrets and runtime settings. It is git-ignored (though it
is currently tracked in this working tree — see [[docs/knowledge_graph/KNOWN_ISSUES]]). It is
never read by the knowledge-graph tooling.

Environment variables are enumerated in [[docs/knowledge_graph/generated/CONFIG_INDEX]].

## Write discipline

| Store | Transaction discipline |
| --- | --- |
| `discovered_jobs` | One `transaction.atomic()` **per source** — a crash mid-batch rolls back that source only; other sources continue |
| `applied_jobs_tracking` | Individual `sqlite3` connections with an explicit `commit()` |
| `application_submissions` | Per-statement commit; `mark_unknown` and `mark_submitted` are separate durable writes |
| `external_applications` | `enqueue` / `claim_pending` are atomic |
| `profile_applicantfact` | `set_fact` returns `created` / `updated` / `unchanged` / `conflict_queued` and never silently overwrites a conflicting value |

## Related

- [[docs/knowledge_graph/DATA_MODEL]] — the full field-level model.
- [[docs/knowledge_graph/systems/Discovery]] — which path writes where.
- [[docs/knowledge_graph/systems/Knowledge-and-Answers]] — the knowledge stores.
- [[docs/knowledge_graph/systems/Pacing-and-Retries]] — the scheduler and idempotency stores.
