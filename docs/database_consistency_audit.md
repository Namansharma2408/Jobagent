# Database Consistency Audit (Phase 0)
/
Date: 2026-10-09. Active DB verified by inspection, not assumed.

## 1. Database inventory

### 1.1 Active database and aliases
- Django `jobagent_django/settings.py:111-122`: single alias `default`, ENGINE `django.db.backends.sqlite3`, NAME `BASE_DIR / "data" / "jobagent.db"` = `/home/naman/CodeFiles/Jobagent/data/jobagent.db` (28M). No routers, no second alias.
- SQLAlchemy `apps/knowledge/db/engine.py:9-11`: `ROOT = Path(__file__).resolve().parents[2]` resolves to `apps/` (not repo root), so `DATABASE_PATH = apps/data/jobagent.db` (212K). **This is a split-brain bug**: Django writes/reads `data/jobagent.db`; any code using `apps.knowledge.db.engine.get_session()` writes/reads `apps/data/jobagent.db` (17 tables, `questions=0`, `candidate_facts=0`). Must be fixed to repo-root `data/jobagent.db` (Phase 1).
- Other SQLite files (not runtime truth): repo-root `db.sqlite3` (0 bytes, unused stub), `data/pages.db` (`meta/pages/seen_jobs`, all 0 rows), `data/interview_bank.sqlite3` (`questions=100`, logs empty), backups `data/jobagent.backup.20260820_022429.db` (496K), `data/jobagent.backup.20261001_071221.db` (3.0M).
- No new database will be created by this project (non-negotiable §2.2).

### 1.2 Tables in `data/jobagent.db` (49 objects) and purpose
| Table | Rows | Purpose / owner |
|---|---|---|
| `discovered_jobs` | 1636 | Job records (discovery owner) |
| `job_snapshots` | 1636 | Job provenance snapshots |
| `job_discovery_sources` | 1636 | Per-job source registry |
| `job_sources` | 13 | Source registry |
| `applications` | 386 | Application/submission records |
| `applied_jobs_tracking` | 559 | Legacy raw-SQL tracking, no Django model |
| `application_questions` | 0 | Per-application field Q&A (runtime, currently empty) |
| `application_submissions` | 0 | Submission ledger (empty) |
| `questions` | 490 | Canonical question bank (`apps/questions`, SQLAlchemy-owned) |
| `question_aliases` | 352 | Alias → question |
| `question_keywords` | 2211 | Keywords → question |
| `questions_fts*` | 490 (+shadow) | FTS5 index (`apps/knowledge/db/fts.py`) |
| `candidate_entities` | 84 | Graph entities |
| `candidate_facts` | 119 | Graph triples (skill-heavy: `has_skill`=58) |
| `candidate_relationships` | 92 | Graph edges |
| `user_questions` | 0 | Unresolved/escalated questions (SQLAlchemy-owned) |
| `notifications_pending_user_question` | 114 (89 answered, 25 pending) | HITL queue |
| `linkedin_people_candidates` | 279 | Legacy raw-SQL outreach, no Django model |
| `configs_agentrun` | 86 | Agent run history |
| `configs_jobagentconfig` | 1 | Singleton operational config (non-factual) |
| `configs_searchkeyword` | 38 | Search keywords |
| `ats_companies`, `configs_careerpage`, `configs_processedjob`, `configs_searchrunstat`, `configs_agenterror` | 0 | Empty operational tables |
| `discovery_runs` | 3 | Discovery runs |
| `external_applications` | 1 | External queue |
| `source_rate_limits` | 1 | Legacy raw-SQL |
| `llm_runs`, `audit_log`, `system_settings` | 0 | Empty telemetry/settings |
| Django contrib (`auth_*`, `django_*`) | auth_user=3, migrations=35, admin_log=82, sessions=23 | Framework only |

### 1.3 Schema drift (Django mirror missing live columns)
Live `ALTER TABLE` added columns that Django mirrors lack:
- `questions`: SQLAlchemy adds `answer_mode` (§6 contract), `canonical_fact_keys` (§3/§15); `apps/questions/models.py` lacks both.
- `candidate_facts`: live has `context` (default `''`), `status` (default `'active'`); `apps/graph/models.py:41` lacks both.
- `application_questions`: live has `answer_mode`; `apps/applications/models.py:32` lacks it.
- `user_questions`: live has `escalation_reason` (`missing_fact/ambiguous/legal/dynamic/low_confidence/company_specific`); Django `apps/applications/models.py:80` lacks it.
Risk: Django ORM reads/writes silently drop these columns. Phase 1 adds them to Django models (still `managed=False`).

## 2. Factual-data files discovered
- `config/profile.json` (92 keys, 7.5K): applicant PII + preferences. Key areas: identity, contact, locations (current/college/permanent/birth), education (IIT Bhilai, 2027, 7.46), employment (Ecera Systems, July 2026), skills list (~50) + `skill_experience_years` (27 entries, **all values strings e.g. `"2"`**), work prefs, `application_preferences` (`job_source=LinkedIn`, `decline_demographic_questions=false`, ...), `legal` (`work_authorized_in_india=true`, `security_clearance=null`, `non_compete=null`), `personal_information` (all null), `referral_source=""`, `consent_policies={}`, `portfolio=""`, `generated_credentials.policy=synthetic-only` (must never log secret).
- `config/facts.json` (107 facts, v1): `FactStore` namespaces `personal/contact/location/education/experience/authorization/availability/preferences/compensation/skills/identity/employment/...`. Each: `value, value_type, provenance{source,confidence,verified_at,editable}, version, context, source_reference, valid_from/valid_to, status`.
- `config/knowledge.json` (412 answers v2 + 139 `unknown_questions`, 443K): `answers[canonical]={canonical,question,answer,source(profile/user/manual/ollama),confidence,metadata{kind,options,aliases,category},semantic_key,semantic_terms[],answer_status}`. Plus backups: `knowledge.beforemerge.json`, `knowledge.backup.*`, `knowledge.json.backup`, `knowledge_backups/`, `backups/knowledge.json.*.bak`, `snapshots/snapshot_*.json`, `question_bank_merge_report.json`.
- `config/answer_cache.json` (7.8K): mixed v1 `{question,canonical,answer,confidence,provider}` + v2 `{v:2,...,kind,employer}`. Derived optimization, currently file-persisted.
- `config/profile.example.json`, `config/profile.backup.20261001_071221.json` (rollback inputs only).
- `config/search_config.json`, `ats_config.json`, `automation.yaml`, `people_campaign.yaml`, `semantic_index.json`, `top_companies_seed.json`, `career_pages.txt` — operational/non-factual, remain as code/config.
- `data/pending_questions.jsonl` (MAX 5000, `apps/forms/dynamic.py:102`), `data/review_approvals.jsonl` (per-job approval ledger), `data/question_bank/questions.json`, `data/browser_profile*`, `data/people_outreach_dashboard.json`, `data/applied_jobs.json`, `data/outreach_log.json`.
- Python constants with facts: `apps/knowledge/canonical_seed.py:12 CANONICAL_FACTS` (~60 tuples), `apps/knowledge/truth_resolver.py:35 CANONICAL_ANSWERS`, `apps/knowledge/facts/store.py:516 fact_mappings` + `:605 load_profile_into_fact_store`, `apps/knowledge/entities` defaults, `apps/forms/resolver.py:61 ALIASES`, `apps/knowledge/answering_policy.py` (location facts, tech lists, thresholds), `apps/core/constants.py:81 DEFAULT_CONFIG`, `apps/configs/models.py:406 DEFAULT_*`.

## 3. Dashboard write paths (actual)
- `apps/dashboard/*` is vestigial (only `__pycache__`, no source). Real dashboard = Django admin + `/api/*` (`jobagent_django/urls.py:11-29`).
- Factual writes today go to **files, not DB**:
  - `apps/configs/views.py:187 put_profile` → `config/profile.json` (requires `email`).
  - `apps/configs/views.py:343 upsert_knowledge` → `config/knowledge.json` (`source=manual`, `confidence=1.0`, `answer_status=answered`); `:380 delete_knowledge`.
  - `apps/questions/hitl.py:182 answer_pending_question` → `KnowledgeStore.save(source=user, conf=1.0)` + `answer_status=answered`; `:272 dismiss`; over `KNOWLEDGE_PATH`.
  - `apps/knowledge/db/repository.py:159 update_answer(source=dashboard)` exists but no dashboard view calls it — dead integration.
- Non-factual: `put_search_config`, `put_ats_config`, career pages editor, `apps/configs/services.py` (`get_search_config` = DB truth for search; `load_legacy_search_config`/`migrate_from_json` pattern to reuse).

## 4. Runtime fact read paths (actual)
- `apps/forms/resolver.py:2007 FormResolver(profile:dict, knowledge)`: `_profile_value:1034` (+`default_answers` fallback) → deterministic branches (FILE/resume_path, phone, email, names, education, linkedin/github, confirm/marketing, notice, skill_years, auth/sponsorship, EEO decline, consent_policies, referral→job_source, generic ALIASES loop, `_default_answer`) → `knowledge.retrieve` (thresholds 60.0/75.0) → unknown. **Reads `profile` dict + `knowledge.json`; never reads DB canonical applicant facts.**
- `apps/forms/engine.py:21 FormEngine(profile, knowledge_path)` → `DynamicFormRunner(profile, knowledge_path)`: levels 0a verified file cache → 0b LLM cache → 1 country resolver (profile) → 2-4 resolver → 5 LLM (required only) → optional NONE. Writes: `validator → executor → verifier → _store_verified_answer → knowledge.save(OLLAMA)`, `record_unknown` + `data/pending_questions.jsonl`.
- `apps/knowledge/*`: `KnowledgeStore(config/knowledge.json)` atomic tmp-write; `KnowledgeBase` same path; `KnowledgeCore(facts_path, knowledge_path, profile_path)` loads `profile.json→FactStore` when empty; `FactStore(config/facts.json)` with `SOURCE_PRIORITY` (`user 100 > cv 95 > verified_profile 90 > ... > unknown 0`), context-collapse refusal, version bump, `supersede()` (never delete); `ResolutionService` + file `AnswerCache(config/answer_cache.json`, `CACHE_VERSION=2`, sensitive-gated, `conf>=0.9`).
- Application/readiness: `ApplicationWorker` delegates to provider (no direct profile read); `readiness.py` (`ReadinessInput`, `readiness_gate`, per-job ledger `data/review_approvals.jsonl`); `exploration/runner.py:117(profile, knowledge_path)`; `google_forms/worker.py:34 _load_profile(config/profile.json)`; `daily_runner.py:55`, `main.py:1692,1753,1807`, `dryrun_job.py:16`, `explore_applications.py:116`, `application_dry_run.py:242` all load `config/profile.json`.
- Trace result: **dashboard input → file → resolver/engine read file. DB `questions`/`candidate_facts` are written by migration/learning scripts but never read by the resolver.** A fact can be saved via `update_answer(source=dashboard)` yet never reach a form; a newer DB value is ignored while the stale file wins.

## 5. Duplicates, conflicts, type mismatches, missing, stale
- Duplicate concepts (same fact, ≥3 keys): `personal.full_name` (facts) vs `identity.full_name` (facts) vs `full_name` (knowledge) vs `name`/`first_name`+`last_name` (profile) — all `Naman Sharma` today but independently editable. `personal.date_of_birth` vs `dob` vs `date_of_birth_formatted`; `contact.email/phone` vs top-level; `location.*` vs `current_city/...`; `referral_source ("")` vs `application_preferences.job_source (LinkedIn)` — distinct-or-duplicate unresolved (Phase 7 asks).
- Conflicts requiring review (not auto-resolved): none with differing non-empty values among verified sources today, but structural conflicts exist: empty-vs-unanswered (`portfolio=""`, `referral_source=""`, `consent_policies={}`, `expected_graduation=""`) — intentionally-empty vs missing is indistinguishable; `current_ctc/expected_ctc="0.0"` (string zero = unset or real zero?); 5 `questions` rows `unanswered` with non-empty `answer` (status/answer disagree); 25 `pending_user_question=pending` vs `user_questions=0` (two HITL representations).
- Type mismatches: `skill_experience_years.*` strings (`"2"`, `"0.5"`) where numeric expected; `compensation.current_ctc` declared string holding `"0.0"`; `experience.total_years` integer `1` vs profile int `1` OK but knowledge `experience_years` answer text; `notice_period_days` int `0` vs `"No"` serving string; empty string `""` used as verified answer for optional URL (`contact.portfolio` status `active` — must be quarantined, empty ≠ verified).
- Missing/unresolved: 232/490 `questions=unanswered` (incl. `pin_code`, coding profiles, system-design, goals, motivation); 139 `knowledge.unknown_questions`; `cover_letter` config missing (no schema key); `security_clearance/non_compete/employment_restrictions/gender/pronouns/ethnicity/race/religion/veteran/disability` null; `consent_policies` empty (no per-policy answers); `portfolio/personal_website/referral_source` empty.
- Stale/unverifiable: `apps/data/jobagent.db` entire copy (0 questions) — stale fork from engine-path bug; `answer_cache.json` v1 entries (e.g. `current_ctc`, `cover_letter`) without context scoping; `knowledge` ollama-sourced answers with conf<0.9 must not become verified facts; `candidate_facts` 119 rows lack applicant binding (subject = graph entities, not applicant) — cannot serve as applicant truth without new owner.
- Provenance today: files carry `source/confidence/verified_at/version/context/source_reference/status`; DB carries `confidence/source/source_reference/answer_source/mode/context/status/valid_*//metadata/audit_log/llm_runs`. History: `FactStore.supersede` + `ProvenanceTracker` (in-memory only) + `job_snapshots` + `review_approvals.jsonl`. No `verified_by/verified_at` columns on DB question/fact rows — added in Phase 1 model.

## 6. Recommended canonical ownership
| Data category | Canonical owner (one DB) | Notes |
|---|---|---|
| Applicant key-value facts (identity/contact/education/employment/auth/availability/compensation/skills) | NEW `profile_applicantfact` (managed, unique `applicant_id+canonical_key+context`) + `profile_applicantfacthistory` + `profile_factconflict` | Reuses `FactStore` semantics (priority, version, supersede, context); file `facts.json` becomes import input only |
| Question bank Q&A + aliases/keywords | Existing `questions/question_aliases/question_keywords` (SQLAlchemy-owned, Django `managed=False` + missing columns added) | `answer_status/source/confidence/answer_mode/canonical_fact_keys` remain; no competing copy |
| Graph entities/triples | Existing `candidate_*` (unchanged) | Not applicant truth; referenced via `graph_fact_ids_json` only |
| Per-application field answers | Existing `application_questions` + `user_questions` | Runtime per-job state, not profile truth |
| HITL queue | `notifications_pending_user_question` canonical; `user_questions` escalations link to it | Resolve dual-queue ambiguity; `pending_questions.jsonl` becomes export only |
| Search/discovery/queue/jobs | `configs_*`, `discovered_jobs/job_*`, `applications`, `external_applications` | Unchanged |
| Operational config (thresholds, timeouts, boards) | `configs_jobagentconfig` + code constants | Non-factual, stays code/config |
| Answer cache | DB-or-memory derived cache with version/invalidation | Never source of truth; file cache retired |
| Document metadata (resume/cover-letter) | `profile_document` (managed): stable id, path/storage ref, filename, sha256, bytes, mime, validation status | File bytes stay in existing storage path; DB owns metadata |

## 7. Migration risks
1. Split-brain DB path (`apps/data/jobagent.db` fork) — fix first, else migration lands in wrong file (§16 violation). 2. Overwriting verified dashboard/file data with older CV/inferred imports — precedence + conflict quarantine required. 3. Empty-string-as-answer (`portfolio`, `referral_source`, `0.0` CTC) silently becoming verified — must stay unresolved until explicit. 4. Dual HITL queues + dual profile representations diverging during transition — need dual-write + read-back verification. 5. Resolver fallback chains masking missing data — strict mode + readiness gate must fail clearly. 6. Legal/EEO/consent auto-answers — safety gate + `unknown remains blocked` tests. 7. Secret in `profile.json:generated_credentials` — never import/log; quarantine. 8. Large `knowledge.json` import (412 answers) duplicating `questions` (490) — alias/canonical dedup needed.

## 8. Files that can eventually become obsolete (after verified migration; backups retained)
`config/profile.json` (runtime reads), `config/facts.json` (runtime reads), `config/knowledge.json` (runtime reads; dashboard writes move to DB), `config/answer_cache.json` (replaced by versioned cache), `apps/data/jobagent.db` (deleted fork after engine fix + verification), `db.sqlite3` stub, Python fact constants (`canonical_seed.py`, `truth_resolver.CANONICAL_ANSWERS`) as runtime sources (remain as test fixtures only). Non-obsolete: migrations, question definitions, schemas, ontology/normalization, commands, env config, operational settings.
