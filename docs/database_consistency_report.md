# Database Consistency Report (Phase 14)

Date: 2026-10-09. All counts from the live database unless noted. No raw
sensitive values are printed in this report.

## A. Database inventory
- Active database (Django `default`, `jobagent_django/settings.py:111-122`):
  `/home/naman/CodeFiles/Jobagent/data/jobagent.db` (28M). Single alias, no routers.
- Fixed split-brain: `apps/knowledge/db/engine.py` `ROOT` was `parents[2]`
  (=`apps/`, fork `apps/data/jobagent.db`, 212K, 0 questions) → now `parents[3]`
  (repo root, same file Django uses). Stale fork left on disk, no longer read.
- Tables: 49 objects. Key counts: `discovered_jobs` 1636, `job_snapshots` 1636,
  `job_discovery_sources` 1636, `applications` 386, `questions` 490 (258 answered /
  232 unanswered), `question_aliases` 352, `question_keywords` 2211,
  `candidate_entities` 84, `candidate_facts` 119, `candidate_relationships` 92,
  `notifications_pending_user_question` 114 (89 answered / 25 pending),
  `profile_applicantfact` **416**, `profile_factconflict` 19 pending (+6 resolved
  same-value), `profile_questionstatus` 19, `profile_document` 1.
- New managed tables (migration `profile/0001_initial.py`): `profile_applicantfact`
  (unique `applicant_id+canonical_key+context`), `profile_applicantfacthistory`
  (append-only), `profile_factconflict`, `profile_questionstatus`
  (unique `applicant_id+question_id`), `profile_document`.

## B. Dashboard data sources and write paths
- Before: `PUT /api/config/profile` → `config/profile.json` only;
  `PUT /api/config/knowledge` → `config/knowledge.json` only; resolver read the files.
- After (dual-write, verified): `put_profile` writes the file (rollback input)
  **and** upserts canonical facts (`provenance=dashboard`,
  `allow_overwrite_verified=True`); `upsert_knowledge` same. `get_profile`
  overlays canonical DB values (`_canonical_overlay`) so edits are immediately
  visible. Live check: GET 200 with overlay; PUT 200
  (`written=54, skipped=[contact.portfolio, contact.personal_website]`
  empty-optional correctly skipped, `errors=[]`); DB `sourcing.job_source`
  reads back `LinkedIn` through the fact service.

## C. Canonical fact architecture
- `ApplicantFact`: `applicant_id, canonical_key, value_text/value_json,
  value_type, context, provenance, confidence, verification_status, verified_at,
  verified_by, version, dependencies, source_reference, valid_from/valid_to,
  status, created_at/updated_at`. One row per concept
  (`uq_applicant_fact_key_context`, DB-enforced).
- Aliases (`apps/profile/aliases.py`): e.g. `personal.full_name→identity.full_name`,
  `dob→personal.date_of_birth`, `job_source→sourcing.job_source`; 45 aliases
  observed at import. History/conflicts/question-status are separate tables,
  never runtime truth.

## D. Models/tables reused
- Reused unchanged: `questions/question_aliases/question_keywords`,
  `candidate_*`, `application_questions`, `user_questions`,
  `notifications_pending_user_question`, `discovered_jobs/job_*`, `applications`,
  `configs_*`, `external_applications`. Documented drift (Django mirrors missing
  live `answer_mode/canonical_fact_keys/context/status/escalation_reason`) in
  audit §1.3; left untouched (managed=False pins) to keep this migration small.

## E. Files created and modified
- Created: `apps/profile/__init__.py, apps.py, models.py, aliases.py,
  validation.py, services.py, adapter.py, fact_questions.py, importer.py`,
  `apps/profile/management/commands/profile_facts.py`,
  `apps/profile/migrations/0001_initial.py`,
  `scripts/complete_profile_facts.py`, `tests/test_profile_facts.py`,
  `docs/database_consistency_audit.md`, this report.
- Modified: `jobagent_django/settings.py` (+`apps.profile`),
  `apps/knowledge/db/engine.py` (split-brain fix), `apps/forms/resolver.py`
  (DB-first `_profile_value`, no stale fallback when DB reachable),
  `apps/forms/dynamic.py` (canonical overlay at init), `apps/configs/views.py`
  (dual-write + overlay).
- Not created: no new SQLite database (verified: only `data/jobagent.db` written).

## F. Database migrations
- `profile/0001_initial.py` applied to `data/jobagent.db` (5 tables). No legacy
  tables rewritten. Backup before migration:
  `/tmp/jobagent.pre_profile_migration.20261009_091602.db` (28M); post-migration
  copy `/tmp/jobagent.post_migration.db` verified readable (416 facts).

## G. Data imported and reconciled
- Inputs (explicit paths, not runtime deps): `config/profile.json` (92 keys),
  `config/facts.json` (107 facts), `config/knowledge.json` (412 answers;
  ollama conf<0.9 skipped, never silently verified).
- `reconcile --dry-run` (no writes): examined 496, new 491, aliases 45,
  invalid 1, needs_review 4.
- `reconcile --apply` (transactional, idempotent): created 416, then reruns
  `created=0, unchanged=461` (no duplicates). Secrets (`generated_credentials`)
  excluded by key filter. Empty strings never stored as verified.

## H. Duplicate/conflict report
- 19 pending conflicts (one row each, no duplicates), all import-vs-canonical with
  genuinely differing values/types, e.g.: `contact.phone_country_code`
  (`+91` vs `India (+91)`), `location.current_country` (`India` vs
  `Bhilai, Chhattisgarh, India`), `education.education` (full vs `B.Tech`
  abbreviation), `education.graduation_year` (int 2027 vs string `2027`),
  `education.cgpa` (float vs string), CTC `0.0` unset-vs-claim, notice-period
  representations. 6 same-value pseudo-conflicts (type-label only) resolved as
  `system-normalization`. Nothing auto-overwritten; verified canonical kept.

## I. Invalid or quarantined records
- `skills.experience_years` in `facts.json`: declared `list`, value is a flat
  string → quarantined as invalid (matches audit §5). Canonical fact holds the
  profile `dict` version instead. `contact.portfolio=""` with
  `status=active/verified` in source → refused (empty ≠ verified), stays
  unresolved. `validate` now: 416 facts, 0 invalid.

## J. Fact-file runtime dependencies removed
- Resolver deterministic path: DB hit wins; when DB reachable and fact missing →
  unresolved (`None`), stale `profile.json` values ignored
  (rollback only via `JOBAGENT_PROFILE_LEGACY_FALLBACK=1`). `DynamicFormRunner`
  overlays canonical DB onto the passed dict at init. No `sqlite3.connect()` to
  guessed paths in any new/changed code (grep verified).
- Remaining transitional debt (files still written, no longer authoritative):
  `config/profile.json`, `config/facts.json`, `config/knowledge.json` dual-write
  targets + rollback inputs; `config/knowledge.json` still feeds the legacy
  `KnowledgeStore.retrieve` lower-priority path and `config/answer_cache.json`
  remains a derived cache (versioned, invalidated on fact writes via
  `invalidate_dependent_cache`). Full knowledge-file retirement is follow-up work.

## K. Dashboard integration results
- PUT profile dual-write verified (§B). Knowledge upsert dual-write implemented.
  Old file-only changes no longer affect runtime: resolver test proves a stale
  file value (`first_name=Stale`) loses to DB (`Canonical`), and a stale-only
  key (`pin_code=999999`) stays unresolved.

## L. Questionnaire implementation
- `scripts/complete_profile_facts.py` (Django-backed, no guessed paths):
  `--list`, `--interactive` (shows id/fact_key/why/current/type/choices;
  skip keeps unresolved; explicit-empty only where catalog allows; per-type
  validation incl. boolean strictness; staged review → confirm → single
  transaction → verify persisted), `--apply-json` for scripted runs. Writes
  `provenance=questionnaire`, `allow_overwrite_verified=True`, invalidates
  caches. Safe to rerun (verified facts disappear).

## M. Total outstanding questions
- 14 outstanding via `--list` (portfolio, personal_website, referral_source,
  security_clearance, non_compete, employment_restrictions, background_check,
  gender, pronouns, cover_letter, expected_graduation, salary_expectation,
  consent_policies, pin_code). 5 catalog items auto-resolved by existing
  verified facts (job_source, resume_confirm, work_auth, sponsorship,
  decline_demographic).

## N. Commands to answer the outstanding questions
- `python manage.py profile_facts audit` — canonical counts.
- `python manage.py profile_facts reconcile --dry-run` — preview (no writes).
- `python manage.py profile_facts reconcile --apply` — transactional apply.
- `python manage.py profile_facts questions` — machine-readable outstanding list.
- `python scripts/complete_profile_facts.py --interactive` — answer them.
- `python manage.py profile_facts validate` — type/empty-string audit.
- `python manage.py profile_facts health` — facts/verified/conflicts snapshot.
- Every write command prints `active database:` first and never switches files.

## O. Sample question prompts (no sensitive answers)
- `[profile.portfolio] What is your portfolio URL? (leave explicitly empty only
  if you have none) | fact_key: contact.portfolio | type: url | required: False`
- `[profile.job_source] Where did you find this job? | allowed: [LinkedIn,
  Company website, Referral, Other]` (already resolved to LinkedIn; shown only
  if invalidated).
- `[profile.decline_demographic] Should optional demographic questions be
  answered with decline/prefer-not-to-say when offered? | type: boolean`
- Legal items stay skipped until explicitly answered; skip leaves unresolved.

## P. Database integrity test results
- New `tests/test_profile_facts.py`: **16 passed** (identity uniqueness, alias
  dedup, conflict quarantine, dry-run no-writes, idempotency, type-mismatch
  detection, empty/boolean strictness, False/0 as real values, no-fallback,
  DB-beats-stale, legal-blocked, history consistency, explicit-path import).
- Regression: `test_profile_facts + test_form_engine_fixes +
  test_application_worker + test_database_graph`: **62 passed**.
  Earlier: `test_form_engine_fixes + test_form_readiness + test_django_models`:
  46 passed. Pre-existing unrelated failures (`test_people_cli`,
  `test_people_store`) untouched.

## Q. Application resolver integration results
- `_profile_value` DB-first: canonical `first_name=Canonical` beats stale file;
  file-only `pin_code` unresolved when DB reachable. `DynamicFormRunner` init
  overlays canonical dict. Questionnaire-written values flow to resolver with no
  code change (same service). Readiness/legal gates untouched (unknown legal
  still `None`/blocked; consent answers per-policy only).

## R. Backup/restore validation
- Pre-migration backup `/tmp/jobagent.pre_profile_migration.20261009_091602.db`
  (28M, `cp` of the active file). Post-migration copy `/tmp/jobagent.post_migration.db`
  opened with `sqlite3`, `profile_applicantfact=416`. Rollback: stop writers,
  `cp` backup over `data/jobagent.db`, restart; legacy files (`config/*.json`,
  `config/backups/`) retained as rollback inputs and not deleted.

## S. Remaining unresolved decisions (need operator)
1. 19 pending `FactConflict` rows (normalization/type/granularity) — resolve via
   questionnaire/review, not auto-pick. 2. 14 outstanding catalog questions (§M),
   incl. portfolio-vs-none, referral-vs-job_source wording, per-policy consent
   answers with real policy text, cover-letter provisioning, PIN code. 3. CTC
   `0.0`/salary-expectation semantics (unset vs real zero). 4. `ARCHIVED`: whether
   to backfill `verified_by/verified_at` for pre-existing `questions` rows.

## T. Remaining technical debt
1. Retire `config/knowledge.json` as resolver lower-priority source (migrate
   `KnowledgeStore.retrieve` to DB service). 2. Replace file `answer_cache.json`
   with DB-versioned cache entirely (invalidation hook exists). 3. Add missing
   columns to Django mirrors (`answer_mode`, `canonical_fact_keys`, `context`,
   `status`, `escalation_reason`) or document permanent drift. 4. Delete stale
   fork `apps/data/jobagent.db` after a release cycle. 5. Unify dual HITL queues
   (`notifications_pending_user_question` vs `user_questions` vs
   `pending_questions.jsonl`). 6. Migrate remaining direct `profile.json`
   readers (`daily_runner`, `main.py`, `google_forms/worker.py`) to
   `apps.profile.adapter`. 7. DB uniqueness/concurrency tests under Postgres
   when cloud migration happens (portable ORM patterns used; no SQLite-only SQL).
