# Repository Inventory

**Date**: 2026-11-03
**Purpose**: Complete inventory of the JobAgent codebase for architectural refactoring.

---

## 1. Repository Root Structure

```
JobAgent/
├── codebase/                    # Main Django application
│   ├── apps/                    # 30 Django apps
│   ├── scripts/                 # 50+ utility scripts
│   ├── main.py                  # Primary CLI entry point (121KB)
│   ├── manage.py                # Django management
│   ├── requirements.txt         # Python dependencies
│   └── README.md
├── data/                        # User data, databases, profiles (248MB)
│   ├── *.db                     # SQLite databases
│   ├── browser_profile_*        # Playwright profiles
│   ├── *.json / *.jsonl         # Application data
│   └── *.log                    # Log files
├── config/                      # Configuration files
│   ├── *.json / *.yaml          # Profile, knowledge, automation config
│   └── backups/                 # Config backups
├── docs/                        # Documentation (668 Markdown files)
│   ├── architecture/            # Architecture docs (this location)
│   ├── application_intelligence/ # Phase 2B integration docs
│   ├── knowledge_graph/         # Persistent knowledge graph
│   └── ...
├── tests/                       # 119 test modules, 2479 collected tests
└── venv/                        # Virtual environment
```

---

## 2. Django Apps Inventory (30 apps)

### 2.1 Core Infrastructure Apps

| App | Purpose | Key Files | Classification |
|-----|---------|-----------|----------------|
| `core/` | Core utilities, config, logging, errors | `config.py`, `logging.py`, `errors.py`, `failure.py`, `queue_health.py`, `resource_monitor.py` | INFRASTRUCTURE |
| `configs/` | Django admin configuration | `admin.py`, `models.py`, `services.py`, `runtime.py` | INFRASTRUCTURE |
| `browser/` | Playwright browser management | `manager.py`, `browser.py`, `detector.py`, `dom.py`, `state.py`, `validator.py` | INFRASTRUCTURE |
| `pacing/` | Rate limiting, circuit breakers, backoff | `controller.py`, `config.py`, `backoff.py`, `circuit_breaker.py`, `scheduler.py`, `state_machine.py` | INFRASTRUCTURE |
| `observability/` | Metrics, health, events, logging | `metrics.py`, `health.py`, `events.py`, `buffer.py`, `output.py`, `summary.py` | INFRASTRUCTURE |
| `notifications/` | Telegram, webhooks | `telegram_client.py`, `webhook.py`, `sinks.py`, `models.py` | INFRASTRUCTURE |

### 2.2 Data & Domain Apps

| App | Purpose | Key Files | Classification |
|-----|---------|-----------|----------------|
| `profile/` | Candidate profile, facts, validation | `models.py`, `services.py`, `importer.py`, `loader.py`, `schemas.py`, `adapter.py` | DATA |
| `knowledge/` | Canonical facts, rules, resolution index | `core.py`, `store.py`, `answering_policy.py`, `facts/`, `rules/`, `mappings/`, `indexes/`, `learning/` | DATA / INTELLIGENCE |
| `graph/` | Knowledge graph models | `models.py`, `admin.py` | DATA |
| `questions/` | HITL question management | `models.py`, `hitl.py`, `api.py` | DATA / APPLICATION |
| `runs/` | Application run tracking | `models.py`, `views.py` | DATA / APPLICATION |

### 2.3 Discovery & Job Boards

| App | Purpose | Key Files | Classification |
|-----|---------|-----------|----------------|
| `discovery/` | Job discovery, queue, providers | `models.py`, `service.py`, `queue.py`, `planner.py`, `providers/`, `ats/`, `sources/` | PLATFORM_SPECIFIC / APPLICATION |
| `jobboards/` | Job board adapters (LinkedIn, Wellfound, Indeed, Glassdoor, Naukri) | `boards/linkedin_board.py`, `boards/wellfound.py`, `boards/indeed.py`, `search.py`, `career_pages.py`, `rate_limit.py` | PLATFORM_SPECIFIC |
| `leadgen/` | Company discovery, outreach | `acquisition.py`, `service.py`, `discovery.py`, `companies.py`, `outreach.py`, `queries.py` | PLATFORM_SPECIFIC |
| `external_applications/` | Google Forms, external ATS | `detector.py`, `queue.py`, `google_forms/` | PLATFORM_SPECIFIC / ATS |

### 2.4 Application & Forms

| App | Purpose | Key Files | Classification |
|-----|---------|-----------|----------------|
| `applications/` | Main application agent, forms, intelligence | `application.py` (73KB), `easy_apply.py`, `form_parser.py`, `form_resolver.py`, `harvest.py`, `intelligence/`, `providers/`, `services.py`, `worker.py` | APPLICATION |
| `forms/` | Form scanning, resolution, execution | `scanner.py` (75KB), `resolver.py` (68KB), `executor.py` (50KB), `dynamic.py` (60KB), `engine.py`, `validator.py`, `verifier.py`, `classifier.py` | APPLICATION / SHARED_UTILITY |
| `application_intelligence/` | Job/Question intelligence (WS1) | `context/`, `questions/`, `resume/` | INTELLIGENCE |
| `candidate_intelligence/` | Candidate evidence, answering (WS2) | `orchestrator.py`, `answering/`, `retrieval/`, `evidence/`, `validation/`, `profile/`, `experience/`, `memory/` | INTELLIGENCE |

### 2.5 Platform-Specific DOM

| App | Purpose | Key Files | Classification |
|-----|---------|-----------|----------------|
| `wellfound_dom/` | Wellfound-specific DOM automation | `orchestrator.py`, `pipeline.py`, `answer_generator.py`, `dom_parser.py`, `guardrails.py`, `job_context.py`, `company_linkedin.py` | PLATFORM_SPECIFIC |
| `authagent/` | Universal authentication | `auth.py`, `auth_universal.py` | INFRASTRUCTURE / PLATFORM_SPECIFIC |

### 2.6 Other Apps

| App | Purpose | Classification |
|-----|---------|----------------|
| `analytics/` | Analytics views | INFRASTRUCTURE |
| `dashboard/` | Dashboard migrations | INFRASTRUCTURE |
| `data/` | SQLite database file location | GENERATED_ARTIFACT |
| `interview_bank/` | Interview question seeding | DEVELOPMENT_TOOL |
| `llm/` | LLM providers (Mistral, OpenRouter, OpenCode) | INFRASTRUCTURE |
| `ops/` | Operations views | INFRASTRUCTURE |
| `outreach/` | LinkedIn people outreach | PLATFORM_SPECIFIC |

---

## 3. Key Entry Points

### 3.1 CLI Entry Points

| File | Purpose |
|------|---------|
| `codebase/main.py` | Primary runner: boards, career pages, `--discover-only`, outreach, auth, Wellfound DOM |
| `codebase/manage.py` | Django management commands |
| `codebase/scripts/wellfound_dom_run.py` | Wellfound bulk pipeline runner |
| `codebase/scripts/wellfound_live_apply.py` | Wellfound live application |
| `codebase/scripts/wellfound_live_dryrun.py` | Wellfound dry-run |
| `codebase/scripts/collect_career_forms.py` | Career page form collection |
| `codebase/scripts/knowledge_graph.py` | Knowledge graph build/check |

### 3.2 Django Management Commands

```
apps/core/management/commands/jobagent_health.py
apps/discovery/management/commands/
apps/external_applications/management/commands/run_google_forms_worker.py
apps/profile/management/commands/
apps/jobboards/management/commands/
```

### 3.3 Scheduled/Background Tasks

- `apps/pacing/scheduler.py` - Pacing scheduler
- `apps/jobboards/daily_runner.py` - Daily job board runner
- `apps/leadgen/cli.py` - Leadgen CLI

---

## 4. Platform-Specific Modules

### 4.1 LinkedIn (`apps/jobboards/boards/linkedin_board.py`)
- **Size**: 842 lines
- **Capabilities**: Job discovery, Easy Apply, session management, auth, external ATS handoff
- **Dependencies**: `apps.applications.application`, `apps.authagent.auth_universal`, `apps.pacing.linkedin`, `apps.external_applications`
- **Authorization**: Persistent browser profile, credential resolution

### 4.2 Wellfound (`apps/jobboards/boards/wellfound.py` + `apps/wellfound_dom/`)
- **Size**: 1,422 lines (board) + 757 lines (orchestrator) + DOM modules
- **Capabilities**: Job discovery, native application flow, DOM automation, bulk pipeline
- **Dependencies**: `apps.authagent.auth_universal`, `apps.wellfound_dom.*`, `apps.discovery.*`, `apps.pacing.state_machine`
- **Authorization**: Logged-out browsing allowed, optional email/password login

### 4.3 Indeed (`apps/jobboards/boards/indeed.py`)
- **Size**: 112KB (large file)
- **Capabilities**: Authorized browser discovery ONLY, fail-closed by default
- **Authorization Gates**:
  - `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1` (discovery)
  - `JOBAGENT_INDEED_AUTHORIZED_APPLY=1` (submission - separate)
- **Dependencies**: Minimal - pure parsing surfaces work offline
- **Key Classes**: `IndeedAccessBlocked`, `IndeedSessionBlocked`, `IndeedBrowserClosed`

### 4.4 ATS Providers (`apps/discovery/ats/`)
- Greenhouse, Lever, Ashby, Workday, Generic
- Provider-specific page structures and authentication

### 4.5 External Applications (`apps/external_applications/`)
- Google Forms detection and submission
- Provider detection middleware

---

## 5. Intelligence Layer Modules

### 5.1 Job Intelligence (WS1) - `apps/application_intelligence/`

| Module | Purpose | Key Classes |
|--------|---------|-------------|
| `context/jd_extractor.py` | JD extraction from page | `JDExporter` |
| `context/parser.py` | JD parsing | - |
| `context/job_normalizer.py` | Normalization | `JobNormalizer` |
| `context/job_classifier.py` | Classification | `JobClassifier`, `CandidateJobCompatibility` |
| `context/schemas.py` | Data schemas | `JobContext`, `JobClassification` |
| `questions/extractor.py` | Question extraction | `QuestionExtractor` |
| `questions/normalizer.py` | Question normalization | `QuestionNormalizer` |
| `questions/classifier.py` | Question classification | `QuestionClassifier` |
| `questions/schemas.py` | Question schemas | `ExtractedQuestion`, `QuestionSet` |
| `resume/tailor.py` | Resume tailoring | `ResumeTailor` |
| `resume/job_matcher.py` | Job-resume matching | `JobMatcher` |

### 5.2 Candidate Intelligence (WS2) - `apps/candidate_intelligence/`

| Module | Purpose | Key Classes |
|--------|---------|-------------|
| `orchestrator.py` | Main orchestrator | `CandidateIntelligenceOrchestrator` |
| `answering/orchestrator.py` | Answer generation | `AnswerOrchestrator` |
| `answering/strategies/` | Answer strategies | `DirectRetrieval`, `Calculated`, `TemplateGeneration`, `LLMGeneration`, `HumanReview` |
| `retrieval/retriever.py` | Evidence retrieval | `EvidenceRetriever` |
| `validation/validator.py` | Answer validation | `AnswerValidator` |
| `evidence/schemas.py` | Evidence schemas | `EvidenceBundle` |
| `profile/loader.py` | Profile loading | `ProfileLoader` |
| `experience/` | Experience calculation | - |

---

## 6. Data Layer

### 6.1 Django Models (Key)

| App | Models |
|-----|--------|
| `applications` | `Application`, `ApplicationQuestion` |
| `discovery` | `DiscoveredJob`, `DiscoveryRun`, `JobSnapshot`, `JobDiscoverySource` |
| `profile` | Candidate profile models |
| `knowledge` | Fact, Rule, Evidence models |
| `questions` | `UserQuestion` (HITL) |
| `runs` | Application run tracking |
| `graph` | Knowledge graph nodes/edges |
| `external_applications` | External application queue |

### 6.2 Persistence Files (data/)

| File | Size | Purpose |
|------|------|---------|
| `data/jobagent.db` | 45MB | Main SQLite database |
| `data/browser_profile_chrome/` | - | Authenticated Chrome profile |
| `data/browser_profile/` | - | Shared authenticated browser profile for all browser workflows |
| `data/browser_profile_indeed_cdp/` | - | Indeed CDP profile |
| `data/form_patterns.json` | 2.7MB | Form pattern cache |
| `data/applied_jobs.json` | 29KB | Applied jobs tracking |
| `data/pending_questions.jsonl` | 102KB | HITL questions |
| `data/keyword_scheduler.json` | 105KB | Keyword scheduling state |

---

## 7. Configuration Files

| File | Purpose |
|------|---------|
| `config/profile.json` | Candidate profile (PII) |
| `config/facts.json` | Candidate facts |
| `config/knowledge.json` | Knowledge base (655KB) |
| `config/automation.yaml` | Automation pacing, retry, provider config |
| `config/ats_config.json` | ATS configuration |
| `config/answer_cache.json` | Answer cache (149KB) |
| `config/discovery.yaml` | Discovery configuration |
| `config/leadgen.yaml` | Leadgen configuration |
| `config/search_config.json` | Search configuration |
| `config/people_campaign.yaml` | People outreach campaign |

---

## 8. Documentation (668 Markdown files)

### 8.1 Key Architecture Docs

| File | Purpose |
|------|---------|
| `docs/knowledge_graph/START_HERE.md` | Knowledge graph entry point |
| `docs/knowledge_graph/SYSTEM_MAP.md` | System architecture map |
| `docs/knowledge_graph/ARCHITECTURE.md` | Architecture documentation |
| `docs/knowledge_graph/SAFETY_AND_POLICIES.md` | Safety policies |
| `docs/knowledge_graph/KNOWN_ISSUES.md` | Known issues |
| `docs/knowledge_graph/decisions/INDEX.md` | Architecture decisions |
| `docs/application_intelligence/phase2b_integration_architecture.md` | Phase 2B integration |
| `docs/application_intelligence/live_application_execution_flow.md` | Execution flow |
| `docs/application_intelligence/phase2b_validation_report.md` | Validation report |
| `docs/JOBAGENT_PRODUCT_AND_EXECUTION_GUIDE.md` | Product guide |
| `docs/COMMANDS.md` | CLI command reference |
| `docs/testing.md` | Testing documentation |

### 8.2 Platform Docs

| File | Purpose |
|------|---------|
| `docs/linkedin_jobs_integration.md` | LinkedIn integration design |
| `docs/indeed_integration.md` | Indeed integration (authorization) |
| `docs/indeed_integration_audit_report.md` | Indeed audit |
| `docs/indeed_browser_run_report.md` | Indeed browser runs |
| `docs/application_intelligence/phase2b_live_integration_audit.md` | Integration audit |

---

## 9. Test Suite (119 modules, 2479 collected)

### 9.1 Test Categories

| Category | Count | Key Files |
|----------|-------|-----------|
| Application | 208 | `test_application_dry_run.py`, `test_application_worker.py`, `test_application_hardening.py`, `test_application_matrix.py` |
| Forms/Scanner/Resolver | 75+ | `test_application_matrix.py::TestScannerMatrix`, `test_truth_contract.py` |
| Failure Injection | 34 | `test_failure_injection.py` |
| Knowledge Graph | 18 | `test_knowledge_graph.py` |
| Wellfound | 8 | `test_wellfound_dom_*.py`, `test_wellfound_live_*.py` |
| Indeed | 5 | `test_indeed_*.py` |
| Discovery | 10+ | `test_discovery_*.py` |
| Leadgen | 8 | `test_leadgen_*.py` |
| Candidate/Profile | 10+ | `test_profile_facts.py`, `test_candidate_*.py` |
| Pacing | 3 | `test_pacing_integration.py` |
| External Apps | 3 | `test_external_applications.py` |
| Django Models | 5 | `test_django_models.py` |

### 9.2 Test Markers (pytest.ini)

- `unit` - Fast unit tests
- `integration` - Integration tests
- `e2e` - End-to-end browser tests
- `soak` - Slow repeated-cycle tests
- `failure_injection` - Failure injection tests
- `live` - Live site tests (require auth)
- `discovery` - Discovery tests

---

## 10. Scripts (50+ utility scripts)

### 10.1 Key Scripts

| Script | Purpose |
|--------|---------|
| `scripts/knowledge_graph.py` | Build/check knowledge graph |
| `scripts/wellfound_dom_run.py` | Wellfound bulk pipeline |
| `scripts/wellfound_live_apply.py` | Wellfound live application |
| `scripts/wellfound_live_dryrun.py` | Wellfound dry-run |
| `scripts/collect_career_forms.py` | Career form collection |
| `scripts/build_question_bank.py` | Question bank builder |
| `scripts/generate_form_fixtures*.py` | Form fixture generation |
| `scripts/migrate_*.py` | Database migrations |

---

## 11. Dependency Manifest

### 11.1 requirements.txt

```
playwright>=1.52
ollama>=0.5.0
pydantic>=2.8
sqlalchemy>=2.0
python-dotenv
mistralai>=1.0
requests>=2.31
django>=5.2
openpyxl>=3.1
pytest-django>=4.14
pyyaml>=6.0
rapidfuzz>=3.0
beautifulsoup4>=4.12
transformers>=4.40
torch>=2.2
```

### 11.2 Key Runtime Dependencies

| Dependency | Used By |
|------------|---------|
| Playwright | All browser automation |
| Ollama | LLM generation (intelligence) |
| Pydantic | Schema validation |
| Django | ORM, admin, management commands |
| SQLAlchemy | Legacy ORM (being replaced) |
| MistralAI | Alternative LLM provider |
| Transformers/Torch | Local embeddings |
| RapidFuzz | String matching |
| BeautifulSoup | HTML parsing |

---

## 12. Classification Summary

| Classification | Count | Examples |
|----------------|-------|----------|
| CORE | 3 | `core/`, `configs/`, `browser/` |
| DATA | 5 | `profile/`, `knowledge/`, `graph/`, `questions/`, `runs/` |
| INTELLIGENCE | 2 | `application_intelligence/`, `candidate_intelligence/` |
| APPLICATION | 2 | `applications/`, `forms/` |
| PLATFORM_SPECIFIC | 7 | `jobboards/`, `discovery/`, `leadgen/`, `wellfound_dom/`, `outreach/`, `external_applications/`, `authagent/` |
| INFRASTRUCTURE | 6 | `pacing/`, `observability/`, `notifications/`, `analytics/`, `dashboard/`, `ops/` |
| SHARED_UTILITY | 1 | `forms/` (partially) |
| DEVELOPMENT_TOOL | 1 | `interview_bank/` |
| GENERATED_ARTIFACT | 1 | `data/` (database files) |
| TEST | 1 | `tests/` |
| UNKNOWN | 1 | `llm/` (could be INFRASTRUCTURE) |

---

## 13. Identified Issues for Refactoring

### 13.1 Cross-Layer Dependencies (Violations)

1. **`apps.forms` imports from `apps.applications.intelligence`** - Form engine depends on intelligence hints
2. **`apps.applications.application` imports `apps.forms.engine` AND `apps.applications.intelligence`** - Application agent bridges both
3. **`apps.jobboards.boards.linkedin_board` imports `apps.applications.application`** - Platform depends on application agent
4. **`apps.wellfound_dom.orchestrator` imports `apps.discovery.*` AND `apps.pacing.state_machine`** - Platform DOM depends on discovery models
5. **`apps.candidate_intelligence.orchestrator` uses Playwright Page** - Intelligence layer has browser dependency

### 13.2 Duplicate/Overlapping Modules

1. **Two form engines**: `apps.forms.engine.FormEngine` + `apps.applications.intelligence.adaptive_hints`
2. **Two question classifiers**: `apps.forms.classifier` + `apps.application_intelligence.questions.classifier`
3. **Two job classifiers**: `apps.application_intelligence.context.job_classifier` + `apps.knowledge.rules`
4. **Multiple application entry points**: `main.py`, `manage.py`, `scripts/wellfound_dom_run.py`, `scripts/wellfound_live_apply.py`

### 13.3 Platform Isolation Violations

1. **Shared `FormEngine` used by LinkedIn** - Forces LinkedIn into generic form scanning
2. **`apps.forms.scanner` used across platforms** - Generic scanner for all platforms
3. **`apps.applications.application.DeterministicApplicationAgent` used by LinkedIn** - Shared workflow

### 13.4 Data/Configuration Issues

1. **Database in `apps/data/jobagent.db`** - Database file inside app directory
2. **Large config files in `config/`** - `knowledge.json` (655KB), `answer_cache.json` (149KB)
3. **Browser profiles in `data/`** - User authentication state mixed with application data
4. **No clear separation of canonical vs. platform-specific data models**

---

## 14. Next Steps (Wave 0 Complete)

This inventory provides the baseline for Wave 1 (Architecture and Contract Freeze). The Principal Architect will now:

1. Define target layer boundaries
2. Establish shared contracts
3. Define dependency rules
4. Allocate subagent responsibilities
5. Create migration plan

**Validation**: All paths and classifications verified against actual repository checkout as of 2026-11-03.
