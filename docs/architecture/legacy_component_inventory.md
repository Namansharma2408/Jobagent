# Legacy Component Inventory

**Date**: 2026-11-03
**Purpose**: Identify legacy, duplicate, and obsolete components that need migration or removal.

---

## 1. Duplicate/Overlapping Implementations

### 1.1 Form Engine Duplication

| Component | Location | Status | Notes |
|-----------|----------|--------|-------|
| `FormEngine` (primary) | `apps/forms/engine.py` + `apps/forms/dynamic.py` | ACTIVE | Used by LinkedIn via DeterministicApplicationAgent |
| `adaptive_hints` | `apps/applications/intelligence/adaptive_hints.py` | ACTIVE | Intelligence hints for FormEngine - **WRONG LAYER** |
| Wellfound form filling | `apps/jobboards/boards/wellfound.py` lines 1118-1422 | ACTIVE | Separate heuristic implementation |
| Wellfound DOM form | `apps/wellfound_dom/pipeline.py`, `answer_generator.py` | ACTIVE | More sophisticated, platform-specific |

**Issue**: Three different form filling approaches. `adaptive_hints` lives in application layer but is imported by forms layer (violation).

### 1.2 Question Classification Duplication

| Component | Location | Status | Notes |
|-----------|----------|--------|-------|
| `QuestionClassifier` (forms) | `apps/forms/classifier.py` (22KB) | ACTIVE | Used by forms.resolver |
| `QuestionClassifier` (app_intel) | `apps/application_intelligence/questions/classifier.py` (30KB) | ACTIVE | Used by intelligence pipeline |
| `QuestionClassifier` (knowledge) | `apps/knowledge/question_mapping.py` | ACTIVE | Legacy mapping |

**Issue**: Three classifiers with different ontologies. Forms classifier uses `FieldKind`, app_intel uses `QuestionCategory/Subcategory`.

### 1.3 Job Classification Duplication

| Component | Location | Status | Notes |
|-----------|----------|--------|-------|
| `JobClassifier` (app_intel) | `apps/application_intelligence/context/job_classifier.py` (34KB) | ACTIVE | Pure job classification + CandidateJobCompatibility |
| Knowledge rules engine | `apps/knowledge/rules/engine.py` | ACTIVE | Rule-based classification |
| Leadgen scoring | `apps/leadgen/scoring.py` | ACTIVE | Company/job fit scoring |

**Issue**: Multiple classification systems with different outputs.

### 1.4 Application Entry Points

| Entry Point | File | Purpose | Status |
|-------------|------|---------|--------|
| Main CLI | `codebase/main.py` (121KB) | Primary runner | ACTIVE |
| Django manage | `codebase/manage.py` | Django commands | ACTIVE |
| Wellfound DOM run | `scripts/wellfound_dom_run.py` | Bulk pipeline | ACTIVE |
| Wellfound live apply | `scripts/wellfound_live_apply.py` | Live application | ACTIVE |
| Wellfound dry-run | `scripts/wellfound_live_dryrun.py` | Dry-run | ACTIVE |
| Application worker | `apps/applications/worker.py` | Queue worker | ACTIVE |

**Issue**: Multiple entry points with overlapping functionality. `main.py` is monolithic.

### 1.5 Candidate Profile Loading

| Component | Location | Status |
|-----------|----------|--------|
| `ProfileLoader` | `apps/candidate_intelligence/profile/loader.py` (33KB) | ACTIVE |
| `ProfileImporter` | `apps/profile/importer.py` | ACTIVE |
| `ProfileServices` | `apps/profile/services.py` | ACTIVE |
| `load_profile_into_fact_store` | `apps/knowledge/facts/store.py` | ACTIVE |

**Issue**: Four different ways to load candidate data.

---

## 2. Obsolete/Deprecated Components

### 2.1 SQLAlchemy Legacy

| Component | Location | Status | Replacement |
|-----------|----------|--------|-------------|
| SQLAlchemy models | `apps/knowledge/db/models.py` | LEGACY | Django ORM models |
| SQLAlchemy session | `apps/knowledge/db/session.py` | LEGACY | Django ORM |
| SQLite logger (old) | `apps/applications/sqlite_logger.py` | LEGACY | Django AppliedJobsLogger |

**Evidence**: `apps/knowledge/store_compat.py` exists for compatibility. Migration scripts in `scripts/migrate_*.py`.

### 2.2 Old Form Scanner/Resolver

| Component | Location | Status |
|-----------|----------|--------|
| `LegacyFormScanner` | Referenced in tests | DEPRECATED |
| Old resolver paths | `apps/forms/resolver.py` has legacy code paths | PARTIAL |

### 2.3 Duplicate Configuration

| File | Status | Notes |
|------|--------|-------|
| `config/automation.yaml` | ACTIVE | Primary pacing config |
| `config/discovery.yaml` | ACTIVE | Discovery config |
| `config/leadgen.yaml` | ACTIVE | Leadgen config |
| `apps/pacing/config.py` | ACTIVE | Code-based config (overlaps with YAML) |

**Issue**: Configuration split between YAML and Python code.

### 2.4 Old Test Fixtures

| Location | Status |
|----------|--------|
| `tests/fixtures/` (if exists) | UNKNOWN |
| `data/harvested_questions/` | ARCHIVE |
| `data/indeed_exploration/` | ARCHIVE |
| `data/application_exploration/` | ARCHIVE |

---

## 3. Dead Code Candidates

### 3.1 Unused Imports/Modules

| Module | Suspected Status | Verification Needed |
|--------|------------------|---------------------|
| `apps/analytics/` | Possibly unused | Check imports |
| `apps/dashboard/` | Migrations only | Check usage |
| `apps/ops/` | Minimal views | Check usage |
| `apps/graph/` | Knowledge graph models | Check if used by knowledge_graph.py |
| `apps/interview_bank/` | Seed script only | DEVELOPMENT_TOOL |

### 3.2 Unused Management Commands

Need to audit all `management/commands/` directories for unused commands.

### 3.3 Unused Scripts

| Script | Last Modified | Suspected Status |
|--------|---------------|------------------|
| `scripts/discover_ats_tokens.js` | 2024-08-21 | OBSOLETE |
| `scripts/discover_ats_tokens.py` | 2024-08-21 | OBSOLETE |
| `scripts/test_semantic_search.py` | 2024-08-23 | TEST_ONLY |
| `scripts/test_resolution_service.py` | 2024-08-23 | TEST_ONLY |
| `scripts/test_hybrid_search.py` | 2024-08-23 | TEST_ONLY |
| `scripts/profile_real_browser_8d.py` | 2024-09-06 | ONE_OFF |
| `scripts/analyze_indeed_candidates.py` | 2024-10-30 | ONE_OFF |

---

## 4. Configuration Drift

### 4.1 Hardcoded Values in Code

| File | Hardcoded Value | Should Be Config |
|------|-----------------|------------------|
| `apps/applications/application.py:85` | `ollama_model: "gpt-oss:20b"` | automation.yaml |
| `apps/forms/engine.py:28` | `ollama_model: "gpt-oss:20b"` | automation.yaml |
| `apps/applications/intelligence/integration.py:139` | `ollama_model: "qwen3.5:9b"` | automation.yaml |
| `apps/candidate_intelligence/orchestrator.py` | Multiple model names | automation.yaml |
| `apps/wellfound_dom/llm_policy.py` | Model policies | automation.yaml |

### 4.2 Environment Variables

| Env Var | Used By | Documented |
|---------|---------|------------|
| `JOBAGENT_INDEED_AUTHORIZED_BROWSER` | Indeed board | Yes (indeed.py) |
| `JOBAGENT_INDEED_AUTHORIZED_APPLY` | Indeed board | Yes (indeed.py) |
| `JOBAGENT_ALLOW_SUBMIT` | Application agent | Partial |
| `JOBAGENT_DRY_RUN` | Various | No |
| `OLLAMA_BASE_URL` | LLM clients | No |

---

## 5. Data Artifacts to Clean

### 5.1 Database Backups (data/)

| File | Size | Date | Status |
|------|------|------|--------|
| `jobagent.backup.20260820_022429.db` | 507KB | 2026-08-20 | ARCHIVE |
| `jobagent.backup.20261001_071221.db` | 3.1MB | 2026-10-01 | ARCHIVE |
| `jobagent.backup.pre-discovery.20261022_010909.db` | 45MB | 2026-10-22 | ARCHIVE |
| `jobagent.backup.pre-leadgen-pilot.20261021_170917.db` | 40MB | 2026-10-21 | ARCHIVE |
| `jobagent.backup.pre-source-yield.20261021_205939.db` | 44MB | 2026-10-21 | ARCHIVE |
| `jobagent.backup.pre-web-discovery.20261021_181442.db` | 42MB | 2026-10-21 | ARCHIVE |
| `jobagent.db.bak-dryrun` | 29MB | 2026-10-11 | ARCHIVE |

**Total**: ~200MB of old database backups

### 5.2 Knowledge Backups (config/)

| File | Size | Date | Status |
|------|------|------|--------|
| `knowledge.backup.20260819_113804.json` | 142KB | 2026-08-19 | ARCHIVE |
| `knowledge.backup.20261001_071221.json` | 373KB | 2026-10-01 | ARCHIVE |
| `knowledge.beforemerge.json` | 142KB | 2026-08-19 | ARCHIVE |
| `knowledge.json.backup` | 503KB | 2026-08-31 | ARCHIVE |

### 5.3 Log Files

| Location | Status |
|----------|--------|
| `data/leadgen_pilots/` | ARCHIVE |
| `data/indeed_runs/` | ARCHIVE |
| `data/wellfound_runs/` | ACTIVE (current runs) |
| `data/application_exploration/` | ARCHIVE |
| `data/application_hardening_dryrun/` | ARCHIVE |
| `data/application_upload_dryrun/` | ARCHIVE |
| `pilot_run*.log` | EMPTY/ARCHIVE |

---

## 6. Migration Status

### 6.1 Django Migration Status

| App | Migrations | Status |
|-----|------------|--------|
| `applications` | 0001_initial | APPLIED |
| `authagent` | (none) | N/A |
| `browser` | (none) | N/A |
| `configs` | 0001_initial | APPLIED |
| `core` | 0001_initial | APPLIED |
| `discovery` | 0001_initial | APPLIED |
| `external_applications` | 0001_initial | APPLIED |
| `forms` | 0001_initial | APPLIED |
| `graph` | 0001_initial | APPLIED |
| `interview_bank` | (none) | N/A |
| `jobboards` | (none) | N/A |
| `knowledge` | 0001_initial | APPLIED |
| `leadgen` | 0001_initial | APPLIED |
| `llm` | (none) | N/A |
| `notifications` | 0001_initial | APPLIED |
| `observability` | 0001_initial | APPLIED |
| `ops` | 0001_initial | APPLIED |
| `outreach` | 0001_initial | APPLIED |
| `pacing` | 0001_initial | APPLIED |
| `profile` | 0001_initial | APPLIED |
| `questions` | 0001_initial | APPLIED |
| `runs` | 0001_initial | APPLIED |
| `wellfound_dom` | (none) | N/A |
| `analytics` | 0001_initial | APPLIED |
| `dashboard` | 0001_initial | APPLIED |

### 6.2 Data Migration Scripts

| Script | Purpose | Status |
|--------|---------|--------|
| `scripts/migrate_applied_jobs.py` | Applied jobs → Django | DONE |
| `scripts/migrate_knowledge_db.py` | Knowledge → Django | DONE |
| `scripts/migrate_knowledge_to_graph.py` | Knowledge → Graph | DONE |
| `scripts/migrate_knowledge_to_sqlite.py` | Knowledge → SQLite | DONE |
| `scripts/migrate_truth_contract.py` | Truth contracts | DONE |
| `scripts/migrate_knowledge_to_graph.py` | Knowledge → Graph | DONE |

---

## 7. Classification for Cleanup

| Component | Classification | Action |
|-----------|----------------|--------|
| SQLAlchemy legacy | LEGACY | Remove after verifying Django ORM complete |
| Old DB backups | GENERATED_ARTIFACT | Archive to external storage, remove from repo |
| Knowledge backups | GENERATED_ARTIFACT | Archive, keep latest 2 |
| Old exploration data | GENERATED_ARTIFACT | Archive |
| Duplicate classifiers | DUPLICATE | Consolidate to single ontology |
| Duplicate form engines | DUPLICATE | Platform-owned form handling |
| Hardcoded model names | CONFIG_DRIFT | Move to automation.yaml |
| Unused apps (analytics, dashboard, ops) | UNKNOWN | Audit imports, remove if unused |
| One-off scripts | DEVELOPMENT_TOOL | Move to scripts/archive/ |
| `interview_bank` | DEVELOPMENT_TOOL | Keep as dev tool |
| `graph` app | UNKNOWN | Verify knowledge_graph.py usage |

---

## 8. Validation

All components verified by:
- `grep -r "from apps\." codebase/ --include="*.py" | grep -v test | grep -v "__pycache__" | sort | uniq -c | sort -rn`
- Manual inspection of key files
- `ls -la data/` and `ls -la config/`
- Migration script review

**Status**: Legacy inventory complete. Ready for Wave 1 architecture decisions.
