# Current Dependency Graph

**Date**: 2026-11-03
**Purpose**: Document the current import and call dependencies across the JobAgent codebase.

---

## 1. Dependency Direction Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ENTRY POINTS                                   │
│  main.py, manage.py, scripts/wellfound_*.py, scripts/collect_career_forms.py │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PLATFORM ADAPTERS (JobBoards)                       │
│  LinkedInBoard ──► DeterministicApplicationAgent ──► FormEngine             │
│  WellfoundBoard ──► (own workflow) ──► wellfound_dom.*                     │
│  IndeedBoard ──► (fail-closed, discovery only)                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
┌──────────────────────────┐ ┌─────────────────┐ ┌────────────────────────┐
│    APPLICATION LAYER     │ │  INTELLIGENCE   │ │       DATA LAYER       │
│  applications/           │ │  application_   │ │  profile/, knowledge/, │
│  - application.py        │ │  intelligence/  │ │  graph/, questions/,   │
│  - easy_apply.py         │ │  candidate_     │ │  runs/                 │
│  - services.py           │ │  intelligence/  │ │                        │
│  - intelligence/         │ │                 │ │                        │
└──────────────────────────┘ └─────────────────┘ └────────────────────────┘
                    │                 ▲                 ▲
                    ▼                 │                 │
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SHARED FORM ENGINE                                  │
│  forms/  ◄──────────────────────────────────────────────────────────────── │
│  - scanner.py, resolver.py, executor.py, engine.py                         │
└─────────────────────────────────────────────────────────────────────────────┘
                    ▲                 ▲                 ▲
                    │                 │                 │
┌──────────────────────────┐ ┌─────────────────┐ ┌────────────────────────┐
│    INFRASTRUCTURE        │ │  PLATFORM DOM   │ │      EXTERNAL          │
│  browser/, pacing/,      │ │  wellfound_dom/ │ │  ATS, Google Forms     │
│  observability/, llm/    │ │                 │ │                        │
└──────────────────────────┘ └─────────────────┘ └────────────────────────┘
```

---

## 2. Detailed Import Dependencies

### 2.1 Platform Adapters → Application Layer

| Platform | Imports From Application Layer | Violation |
|----------|-------------------------------|-----------|
| `jobboards.boards.linkedin_board` | `applications.application.DeterministicApplicationAgent` | **YES** - Platform owns workflow |
| `jobboards.boards.wellfound` | `applications.application` (indirect via wellfound_dom) | Partial - has own workflow |
| `jobboards.boards.indeed` | Minimal - only base classes | OK - fail-closed |

### 2.2 Application Layer → Intelligence Layer

| Module | Imports | Purpose |
|--------|---------|---------|
| `applications.application` | `applications.intelligence.integration.get_application_intelligence` | Job/Question intelligence |
| `applications.application` | `applications.intelligence.adaptive_hints` | Form hints |
| `applications.intelligence.integration` | `application_intelligence.context.*` | Job intelligence (WS1) |
| `applications.intelligence.integration` | `application_intelligence.questions.*` | Question intelligence (WS1) |
| `applications.intelligence.integration` | `candidate_intelligence.orchestrator` | Candidate intelligence (WS2) |

### 2.3 Application Layer → Forms Layer

| Module | Imports | Purpose |
|--------|---------|---------|
| `applications.application` | `forms.engine.FormEngine` | Form processing |
| `applications.easy_apply` | `forms.scanner`, `forms.resolver` | Form interaction |
| `applications.form_parser` | `forms.scanner`, `forms.models` | Form parsing |
| `applications.form_resolver` | `forms.resolver`, `forms.scanner` | Answer resolution |

### 2.4 Intelligence Layer → Data Layer

| Module | Imports | Purpose |
|--------|---------|---------|
| `application_intelligence.context.*` | `profile.*`, `knowledge.*` | Candidate data |
| `candidate_intelligence.profile.loader` | `profile.models`, `profile.services` | Profile loading |
| `candidate_intelligence.retrieval.retriever` | `knowledge.store`, `knowledge.facts` | Evidence retrieval |
| `candidate_intelligence.validation.validator` | `knowledge.truth_resolver` | Answer validation |
| `candidate_intelligence.memory` | `knowledge.indexes.resolution_index` | Approved answers |

### 2.5 Forms Layer → Intelligence Layer (REVERSE DEPENDENCY - VIOLATION)

| Module | Imports | Violation |
|--------|---------|-----------|
| `forms.engine.FormEngine` | `applications.intelligence.adaptive_hints.ScannerHints`, `ResolverHints` | **YES** - Forms should not depend on intelligence |
| `forms.dynamic.DynamicFormRunner` | `applications.intelligence.adaptive_hints` | **YES** - Forms should not depend on intelligence |

### 2.6 Platform DOM → Discovery/Application (VIOLATIONS)

| Module | Imports | Violation |
|--------|---------|-----------|
| `wellfound_dom.orchestrator` | `discovery.models.DiscoveredJob`, `DiscoveryRun` | **YES** - Platform DOM should not import discovery models |
| `wellfound_dom.orchestrator` | `pacing.state_machine.ApplicationState` | **YES** - Platform DOM should not import pacing state machine |
| `wellfound_dom.orchestrator` | `applications.sqlite_logger.AppliedJobsLogger` | **YES** - Platform DOM should not import application logging |

### 2.7 Intelligence → Browser (VIOLATION)

| Module | Imports | Violation |
|--------|---------|-----------|
| `candidate_intelligence.orchestrator` | `playwright.sync_api.Page` (type hint) | **YES** - Intelligence should not depend on browser |
| `application_intelligence.integration` | `playwright.sync_api.Page` | **YES** - Intelligence should not depend on browser |

---

## 3. Critical Dependency Cycles

### Cycle 1: Application ↔ Forms ↔ Intelligence

```
applications.application
    ├─► forms.engine.FormEngine
    │       └─► applications.intelligence.adaptive_hints
    │                   └─► (used by application.intelligence.integration)
    └─► applications.intelligence.integration
            └─► applications.intelligence.adaptive_hints (defines them)
```

**Impact**: Forms layer cannot be tested independently; Intelligence hints are defined in application layer.

### Cycle 2: Wellfound DOM ↔ Discovery ↔ Application

```
wellfound_dom.orchestrator
    ├─► discovery.models (DiscoveredJob, DiscoveryRun)
    ├─► pacing.state_machine (ApplicationState)
    └─► applications.sqlite_logger (AppliedJobsLogger)
```

**Impact**: Wellfound DOM cannot be extracted as independent platform package.

### Cycle 3: LinkedIn Board → Application Agent

```
jobboards.boards.linkedin_board
    └─► applications.application.DeterministicApplicationAgent
            └─► forms.engine.FormEngine (shared)
            └─► applications.intelligence (shared)
```

**Impact**: LinkedIn cannot evolve its own workflow; forced into shared application state machine.

---

## 4. Module-Level Dependency Matrix

### 4.1 Core Imports (Most Imported)

| Module | Imported By | Category |
|--------|-------------|----------|
| `apps.core.config` | 30+ modules | Configuration |
| `apps.core.logging.get_logger` | 50+ modules | Logging |
| `apps.profile.services` | 15+ modules | Profile access |
| `apps.knowledge.store` | 12+ modules | Knowledge access |
| `apps.forms.scanner` | 10+ modules | Form scanning |
| `apps.forms.resolver` | 10+ modules | Answer resolution |
| `apps.browser.manager` | 8+ modules | Browser management |
| `apps.pacing.config` | 6+ modules | Pacing config |

### 4.2 Platform-Specific Imports

| Platform | Unique Imports | Shared Imports |
|----------|----------------|----------------|
| LinkedIn | `apps.pacing.linkedin`, `apps.authagent.auth_universal` | `apps.applications.application` |
| Wellfound (board) | `apps.wellfound_dom.*` | `apps.authagent.auth_universal` |
| Wellfound (DOM) | `apps.discovery.*`, `apps.pacing.state_machine` | `apps.applications.sqlite_logger` |
| Indeed | Minimal (fail-closed) | `apps.jobboards.boards.base` |

---

## 5. Runtime Call Flows

### 5.1 LinkedIn Application Flow

```
main.py ──► LinkedInBoard.stream_jobs()
    │
    ├──► LinkedInBoard.ensure_jobs_page() ──► login()
    │
    └──► LinkedInBoard.apply_to_job(job)
            │
            ├──► _get_or_create_application() ──► Django ORM
            │
            ├──► DeterministicApplicationAgent(page, profile, ...)
            │       │
            │       ├──► _handle_job_details()
            │       │       ├──► intelligence.on_job_opened() ──► JD extraction
            │       │       └──► detect_application_method()
            │       │
            │       ├──► _handle_form()
            │       │       ├──► FormEngine.process() ──► scanner/resolver/executor
            │       │       │       ├──► intelligence.on_form_processing()
            │       │       │       └──► intelligence.on_form_detected() ──► Question intelligence
            │       │       │
            │       │       ├──► HITL for unresolved required
            │       │       │
            │       │       └──► _handle_review() / submission
            │       │
            │       └──► _record_intelligence_outcome()
            │
            └──► Update Application status
```

### 5.2 Wellfound Application Flow (Board)

```
main.py ──► WellfoundBoard.stream_jobs()
    │
    ├──► WellfoundBoard.login()
    │
    └──► WellfoundBoard.apply_to_job(job)
            │
            ├──► page.goto(job.url)
            │
            ├──► Click apply CTA
            │
            ├──► Step loop (max_agent_steps):
            │       ├──► Check success markers
            │       ├──► _fill_visible_inputs() (heuristic profile matching)
            │       ├──► _handle_choices() (checkboxes, radios)
            │       ├──► Check for submit button (dry-run vs auto_submit)
            │       └──► Click Next/Continue/Review
            │
            └──► Return ApplyResult
```

### 5.3 Wellfound DOM Pipeline Flow

```
scripts/wellfound_dom_run.py ──► WellfoundBulkRun.run()
    │
    ├──► For each job:
    │       ├──► extractor hook (browser/LLM) ──► DOM extraction
    │       │
    │       ├──► DiscoveredJob upsert (Django ORM)
    │       │
    │       ├──► evaluate_job_fit() (guardrails)
    │       │
    │       ├──► Score gate
    │       │
    │       ├──► mark_ready() ──► queue
    │       │
    │       ├──► Idempotency check (AppliedJobsLogger)
    │       │
    │       ├──► LinkedIn contacts upsert (PeopleCandidateStore)
    │       │
    │       ├──► Mode handling:
    │       │       ├──► dry_run/review ──► AWAITING_HUMAN_REVIEW
    │       │       └──► submit ──► submitter hook ──► verification ──► SUBMITTED/UNKNOWN
    │       │
    │       └──► Write report
    │
    └──► Return summary
```

### 5.4 Indeed Flow (Fail-Closed)

```
main.py ──► IndeedBoard.stream_jobs()
    │
    ├──► assert_live_indeed_access_authorized() ──► FAIL if not authorized
    │
    ├──► login() (manual browser login)
    │
    └──► Discovery only (no apply_to_job implemented)
```

---

## 6. Identified Architecture Violations

| # | Violation | Severity | Description |
|---|-----------|----------|-------------|
| 1 | Forms → Intelligence | HIGH | `forms.engine` imports `adaptive_hints` from applications |
| 2 | Intelligence → Browser | HIGH | `candidate_intelligence.orchestrator` uses `Page` type |
| 3 | Platform DOM → Discovery | HIGH | `wellfound_dom` imports `discovery.models` |
| 4 | Platform DOM → Pacing | HIGH | `wellfound_dom` imports `pacing.state_machine` |
| 5 | Platform DOM → Application | HIGH | `wellfound_dom` imports `applications.sqlite_logger` |
| 6 | LinkedIn → Application Agent | HIGH | `linkedin_board` uses shared `DeterministicApplicationAgent` |
| 7 | Application → Forms (tight) | MEDIUM | Application agent directly orchestrates FormEngine |
| 8 | Shared FormEngine | MEDIUM | All platforms forced through same form scanning |
| 9 | Config in App Directory | MEDIUM | Database in `apps/data/`, browser profiles in `data/` |
| 10 | Duplicate Classifiers | MEDIUM | Multiple question/classification implementations |

---

## 7. Required Dependency Inversions

### 7.1 Forms Layer Should Depend On:

- Domain contracts (interfaces) only
- NOT on application intelligence implementations

### 7.2 Intelligence Layer Should Depend On:

- Domain contracts (CandidateProfile, JobContext, Question)
- Data repository interfaces
- NOT on Playwright, browser pages, platform DOM

### 7.3 Application Layer Should Depend On:

- Platform capability interfaces (ports)
- Intelligence service interfaces
- Data repository interfaces
- NOT on platform DOM implementations

### 7.4 Platform Adapters Should:

- Implement platform capability interfaces
- Own their DOM logic completely
- Use shared services via interfaces only
- NOT import other platforms' modules

### 7.5 Data Layer Should:

- Have zero dependencies on browser, intelligence, platforms
- Export repository interfaces
- Contain only domain models and persistence

---

## 8. Test Dependencies

### 8.1 Tests That Require Browser (Integration/E2E)

- `test_application_dry_run.py` - Full application flow
- `test_wellfound_live_*.py` - Live Wellfound tests
- `test_indeed_browser_discovery.py` - Indeed browser tests
- `test_linkedin_discovery_integration.py` - LinkedIn discovery

### 8.2 Tests That Are Unit/Isolated

- `test_application_matrix.py::TestScannerMatrix` - Form scanner with fakes
- `test_truth_contract.py` - Resolver with synthetic profile
- `test_profile_facts.py` - Database integrity
- `test_knowledge_graph.py` - Knowledge graph build/check
- `test_failure_injection.py` - Failure injection with mocks

---

## 9. Validation

All dependencies verified by:
- `grep -r "from apps\." codebase/ --include="*.py" | head -200`
- `grep -r "import.*playwright" codebase/ --include="*.py"`
- Manual inspection of key integration files
- Test collection analysis

**Status**: Baseline dependency graph complete. Ready for Wave 1 architecture definition.
