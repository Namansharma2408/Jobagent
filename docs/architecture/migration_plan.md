# Migration Plan

**Date**: 2026-11-03
**Version**: 1.0
**Status**: DRAFT - For Wave 1 Review
**Purpose**: Detailed migration plan for architectural refactoring across all waves.

---

## 1. Migration Overview

| Wave | Focus | Duration | Key Deliverable |
|------|-------|----------|-----------------|
| **Wave 0** | Baseline Audit | 1-2 days | Repository inventory, dependency graph, execution flows, legacy inventory |
| **Wave 1** | Architecture & Contract Freeze | 2-3 days | Target architecture, dependency rules, platform isolation policy, migration plan |
| **Wave 2** | Parallel Layer Extraction | 5-7 days | Independent Data, Intelligence, Application layers + platform prep |
| **Wave 3** | Platform Native Implementation | 7-10 days | LinkedIn, Wellfound, Indeed adapters + ATS boundaries |
| **Wave 4** | Application Orchestration Integration | 3-5 days | Connected workflow, end-to-end dry-run |
| **Wave 5** | Repository Cleanup | 2-3 days | Logs, caches, deps, docs, dead code removal |
| **Wave 6** | Full Validation | 3-5 days | Architecture tests, regression suite, dry-runs |
| **Wave 7** | Final Release Review | 1-2 days | Final report, readiness assessment |

**Total Estimated**: 24-37 days

---

## 2. Wave 0: Baseline Audit (COMPLETE)

### 2.1 Completed Deliverables

- ✅ `docs/architecture/repository_inventory.md` - Complete module inventory
- ✅ `docs/architecture/current_dependency_graph.md` - Import/call dependencies
- ✅ `docs/architecture/current_execution_flows.md` - Runtime flows for all platforms
- ✅ `docs/architecture/legacy_component_inventory.md` - Duplicates, obsolete, dead code

### 2.2 Baseline Metrics

| Metric | Value |
|--------|-------|
| Python modules | 526 |
| Django apps | 30 |
| Test modules | 119 (2479 collected tests) |
| Platform adapters | 3 (LinkedIn, Wellfound, Indeed) + ATS |
| Intelligence modules | 2 (WS1 + WS2) |
| Documentation files | 668 Markdown |
| Database size | 46MB (main) + backups |
| Config files | 20+ JSON/YAML |

### 2.3 Critical Issues Identified

1. **Forms → Intelligence violation** - `forms.engine` imports `adaptive_hints`
2. **Intelligence → Browser violation** - `candidate_intelligence.orchestrator` uses `Page`
3. **Platform DOM → Discovery** - `wellfound_dom` imports `discovery.models`
4. **LinkedIn → Application Agent** - `linkedin_board` uses shared `DeterministicApplicationAgent`
5. **Duplicate classifiers** - 3 question classifiers, 2 job classifiers
6. **Config drift** - Hardcoded model names in 5+ files
7. **200MB obsolete DB backups** - In `data/`
8. **Multiple entry points** - 6+ CLI entry points with overlap

---

## 3. Wave 1: Architecture & Contract Freeze (CURRENT)

### 3.1 Deliverables to Approve

| Document | Status | Reviewers |
|----------|--------|-----------|
| `target_architecture.md` | DRAFT | Principal Architect |
| `dependency_rules.md` | DRAFT | All Layer Leads |
| `platform_isolation_policy.md` | DRAFT | Platform Engineers |
| `migration_plan.md` | DRAFT | Principal Architect |

### 3.2 Contract Definitions to Freeze

| Contract | Version | Owner | Location |
|----------|---------|-------|----------|
| JobContext | 1.0 | Data Layer | `apps.data.domain.jobs` |
| JobClassification | 1.0 | Intelligence | `apps.intelligence.job` |
| ClassifiedQuestion | 1.0 | Intelligence | `apps.intelligence.questions` |
| ValidatedAnswer | 1.0 | Intelligence | `apps.intelligence.candidate` |
| ApplicationOutcome | 1.0 | Application | `apps.application.orchestration` |
| PlatformCapabilities | 1.0 | Platform | `apps.platforms.capabilities` |
| IntelligenceService Interfaces | 1.0 | Intelligence | `apps.intelligence.providers` |
| Repository Interfaces | 1.0 | Data | `apps.data.repositories` |

### 3.3 Approval Process

1. Principal Architect reviews all 4 documents
2. Layer leads review their respective contracts
3. Platform engineers review isolation policy
4. **All must approve** before Wave 2 begins
5. Changes after freeze require Architecture Change Proposal

---

## 4. Wave 2: Parallel Layer Extraction

### 4.1 Worktree Structure

```
jobagent-refactor/
├── data-layer/           # Agent 2
├── intelligence-layer/   # Agent 3
├── application-layer/    # Agent 4
├── linkedin-platform/    # Agent 5
├── wellfound-platform/   # Agent 6
├── indeed-platform/      # Agent 7
├── ats-audit/            # Agent 8
├── cleanup-audit/        # Agent 9
└── test-harness/         # Agent 10
```

### 4.2 Agent 2: Data Layer

**Target**: `apps/data/` with clean boundaries

| Task | Source | Target | Status |
|------|--------|--------|--------|
| Domain contracts | `apps/profile/models.py`, `apps/knowledge/*`, `apps/applications/models.py` | `apps/data/domain/` | PENDING |
| Repository interfaces | Django ORM usage patterns | `apps/data/repositories/` | PENDING |
| Persistence implementations | Django models | `apps/data/persistence/` | PENDING |
| Migrations | Existing Django migrations | `apps/data/migrations/` | PENDING |
| Serialization | `apps/profile/services.py`, `apps/knowledge/store.py` | `apps/data/serialization/` | PENDING |

**Validation**: Import test - Data Layer imports zero platform/intelligence/browser modules.

### 4.3 Agent 3: Intelligence Layer

**Target**: `apps/intelligence/` with service interfaces

| Task | Source | Target | Status |
|------|--------|--------|--------|
| Job Intelligence | `apps/application_intelligence/context/*` | `apps/intelligence/job/` | PENDING |
| Question Intelligence | `apps/application_intelligence/questions/*` | `apps/intelligence/questions/` | PENDING |
| Candidate Intelligence | `apps/candidate_intelligence/*` | `apps/intelligence/candidate/` | PENDING |
| Evidence Retrieval | `apps/candidate_intelligence/retrieval/` | `apps/intelligence/retrieval/` | PENDING |
| Answering Strategies | `apps/candidate_intelligence/answering/strategies/` | `apps/intelligence/answering/` | PENDING |
| Validation | `apps/candidate_intelligence/validation/` | `apps/intelligence/validation/` | PENDING |
| Memory | `apps/candidate_intelligence/memory/` | `apps/intelligence/memory/` | PENDING |
| Experience | `apps/candidate_intelligence/experience/` | `apps/intelligence/experience/` | PENDING |
| Resume | `apps/application_intelligence/resume/` | `apps/intelligence/resume/` | PENDING |
| LLM Providers | `apps/llm/*` | `apps/intelligence/providers/` + `apps.infrastructure.llm` | PENDING |

**Validation**: Import test - Intelligence Layer imports zero Playwright/platform DOM.

### 4.4 Agent 4: Application Layer Skeleton

**Target**: `apps/application/` orchestration only

| Task | Source | Target | Status |
|------|--------|--------|--------|
| Orchestration | `apps/applications/application.py` (workflow parts) | `apps/application/orchestration/` | PENDING |
| Lifecycle | State machine logic | `apps/application/lifecycle/` | PENDING |
| Policies | Submission, retry, pacing | `apps/application/policies/` | PENDING |
| Services | Application service interfaces | `apps/application/services/` | PENDING |
| Review | HITL coordination | `apps/application/review/` | PENDING |
| Submission | Safety gates | `apps/application/submission/` | PENDING |

**Validation**: Import test - Application Layer imports zero platform DOM/modules.

### 4.5 Agents 5-7: Platform Recon

**Goal**: Prepare each platform for independent implementation

| Platform | Current Location | Target | Key Tasks |
|----------|------------------|--------|-----------|
| LinkedIn | `apps/jobboards/boards/linkedin_board.py` | `apps/platforms/linkedin/` | Extract DOM, workflow, session, form handling |
| Wellfound | `apps/jobboards/boards/wellfound.py` + `apps/wellfound_dom/` | `apps/platforms/wellfound/` | Unify board + DOM into single platform package |
| Indeed | `apps/jobboards/boards/indeed.py` | `apps/platforms/indeed/` | Preserve fail-closed, extract parsing surfaces |

**No implementation yet** - only reconnaissance and interface preparation.

### 4.6 Agent 8: ATS Boundary Audit

**Goal**: Separate ATS from job boards

| Task | Status |
|------|--------|
| Map existing ATS providers (Greenhouse, Lever, Ashby, Workday, Generic) | PENDING |
| Define ATS capability interface | PENDING |
| Identify cross-contamination (LinkedIn → Greenhouse handoff) | PENDING |
| Document provider-native workflows | PENDING |

### 4.7 Agent 9: Cleanup Audit (Read-Only)

**Goal**: Inventory only - no deletion

| Audit | Output |
|-------|--------|
| Log cleanup | `docs/cleanup/log_and_cache_audit.md` |
| Cache cleanup | `docs/cleanup/log_and_cache_audit.md` |
| Dependency audit | `docs/cleanup/dependency_audit.md` |
| Documentation audit | `docs/cleanup/documentation_audit.md` |
| Dead code audit | `docs/cleanup/dead_code_audit.md` |

### 4.8 Agent 10: Test Harness

**Goal**: Architecture boundary test infrastructure

| Task | Output |
|------|--------|
| Layer isolation test framework | `tests/architecture/test_layer_isolation.py` |
| Contract compatibility tests | `tests/architecture/test_contract_compatibility.py` |
| Platform isolation tests | `tests/architecture/test_platform_isolation.py` |
| Dependency boundary tests | `tests/architecture/test_dependency_boundaries.py` |
| Dry-run orchestration | `tests/integration/test_dry_run_orchestration.py` |

---

## 5. Wave 3: Platform Native Implementation

### 5.1 LinkedIn Platform (`apps/platforms/linkedin/`)

| Module | Responsibility | Source |
|--------|----------------|--------|
| `session/` | Chrome profile, auth, login | `linkedin_board.login()`, `authagent` |
| `discovery/` | SERP parsing, search, pagination | `linkedin_board.stream_jobs()`, `jobboards.search` |
| `extraction/` | JD extraction from job page | `application_intelligence` + LinkedIn selectors |
| `dom/` | LinkedIn-specific selectors, page objects | `linkedin_board` selectors |
| `forms/` | Easy Apply modal scanning, field mapping | NEW - owns form handling |
| `execution/` | Fill, verify, submit | NEW - owns execution |
| `workflow/` | Easy Apply state machine | NEW - owns workflow |
| `policies/` | Rate limits, protection, pacing | `apps.pacing.linkedin` |

### 5.2 Wellfound Platform (`apps/platforms/wellfound/`)

| Module | Responsibility | Source |
|--------|----------------|--------|
| `session/` | Logged-out + optional auth | `wellfound_board.login()` |
| `discovery/` | Role search, pagination | `wellfound_board.stream_jobs()` |
| `extraction/` | JD extraction, job context | `wellfound_dom.job_context`, `company_linkedin` |
| `dom/` | Modal parsing, DOM utilities | `wellfound_dom.dom_parser`, `pipeline` |
| `forms/` | Modal form scanning, field mapping | `wellfound_dom.answer_generator` + NEW |
| `execution/` | Step loop, fill, verify | `wellfound_board._fill_visible_inputs`, `_handle_choices` |
| `workflow/` | Modal step state machine | `wellfound_dom.orchestrator` stages |
| `policies/` | Rate limits, scoring | `wellfound_dom.guardrails`, `wellfound_dom.llm_policy` |

### 5.3 Indeed Platform (`apps/platforms/indeed/`)

| Module | Responsibility | Source |
|--------|----------------|--------|
| `session/` | CDP profile, manual login only | `indeed_board` browser handling |
| `authorization/` | `JOBAGENT_INDEED_AUTHORIZED_BROWSER`, `JOBAGENT_INDEED_AUTHORIZED_APPLY` gates | `indeed.py` guards |
| `discovery/` | SERP parsing (fixture-compatible) | `indeed_board._extract_cards`, `_parse_card` |
| `extraction/` | Job detail parsing | `indeed_board` parsing surfaces |
| `dom/` | Indeed-specific selectors | `indeed_board` selectors |
| `forms/` | Discovery-only; external ATS handoff | `indeed_board` + `external_applications` |
| `execution/` | No native apply; ATS handoff only | NEW |
| `workflow/` | Discovery → external ATS | NEW |
| `policies/` | Fail-closed, authorized browser only | `indeed.py` authorization |

### 5.4 ATS Providers (`apps/platforms/ats/`)

Each provider gets own package with native workflow.

---

## 6. Wave 4: Application Orchestration Integration

### 6.1 Integration Points

| Connection | Interface | Implementation |
|------------|-----------|----------------|
| Orchestrator → Platforms | `PlatformAdapter` capability interface | Platform registry |
| Orchestrator → Intelligence | `IntelligenceServices` interface | Service registry |
| Orchestrator → Data | Repository interfaces | Repository implementations |
| Platforms → Intelligence | Intelligence service interfaces | Direct calls |
| Platforms → Data | Repository interfaces | Direct calls |

### 6.2 Orchestration Flow

```python
# Main entry point (simplified)
def run_application(job_observation: JobObservation) -> ApplicationOutcome:
    # 1. Select platform
    platform = platform_registry.get(job_observation.platform)

    # 2. Check capabilities
    if not platform.capabilities.native_application:
        return handle_external_ats(job_observation, platform)

    # 3. Get intelligence services
    intelligence = intelligence_services

    # 4. Platform owns the flow
    outcome = platform.apply(job_observation, intelligence)

    # 5. Persist outcome
    application_repo.save(outcome)

    # 6. Audit
    audit_logger.log(outcome)

    return outcome
```

### 6.3 Safety Gates (Preserved)

- `--dry-run` overrides `--auto-submit`
- `JOBAGENT_ALLOW_SUBMIT=1` required
- Per-job approval in `review_approvals.jsonl`
- `UNKNOWN_SUBMISSION_STATE` never auto-retried
- Human review for unresolved required fields

---

## 7. Wave 5: Repository Cleanup

### 7.1 Cleanup Categories (From Legacy Inventory)

| Category | Items | Action |
|----------|-------|--------|
| **Obsolete DB backups** | 7 files (~200MB) | Archive external, remove from repo |
| **Knowledge backups** | 4 files | Archive, keep latest 2 |
| **Exploration data** | 6 directories | Archive |
| **Duplicate classifiers** | 3 question, 2 job | Consolidate |
| **Shared FormEngine** | `apps/forms/engine.py` | Deprecate, remove |
| **Adaptive hints** | `apps/applications/intelligence/adaptive_hints.py` | Remove |
| **Legacy SQLAlchemy** | `apps/knowledge/db/` | Remove after Django migration verified |
| **Hardcoded configs** | 5+ files | Move to `automation.yaml` |
| **One-off scripts** | 15+ scripts | Move to `scripts/archive/` |
| **Unused apps** | analytics, dashboard, ops (verify) | Remove if confirmed unused |

### 7.2 Cleanup Execution Policy

1. **List exact paths** with evidence
2. **Verify** not required by runtime/tests/deployment
3. **Verify** no user/application data
4. **Quarantine** ambiguous files (move to `cleanup_quarantine/`)
5. **Run regression tests** after each batch
6. **Record** all removals in `docs/cleanup/cleanup_execution_report.md`

---

## 8. Wave 6: Full Validation

### 8.1 Test Matrix

| Test Type | Command | Target |
|-----------|---------|--------|
| Layer isolation | `pytest tests/architecture/test_layer_isolation.py` | All layers |
| Contract compatibility | `pytest tests/architecture/test_contract_compatibility.py` | All contracts |
| Platform isolation | `pytest tests/architecture/test_platform_isolation.py` | All platforms |
| Dependency boundaries | `pytest tests/architecture/test_dependency_boundaries.py` | All boundaries |
| Data layer unit | `pytest tests/ -k "data" --ignore=tests/integration` | Data |
| Intelligence unit | `pytest tests/ -k "intelligence" --ignore=tests/integration` | Intelligence |
| Application unit | `pytest tests/ -k "application" --ignore=tests/integration` | Application |
| LinkedIn integration | `pytest tests/ -k "linkedin" -m "not live"` | LinkedIn |
| Wellfound integration | `pytest tests/ -k "wellfound" -m "not live"` | Wellfound |
| Indeed integration | `pytest tests/ -k "indeed" -m "not live"` | Indeed |
| ATS integration | `pytest tests/ -k "ats" -m "not live"` | ATS |
| Full regression | `pytest tests/ -x --tb=short` | All |
| Failure injection | `pytest tests/test_failure_injection.py` | Resilience |
| Dry-run orchestration | `pytest tests/integration/test_dry_run_orchestration.py` | E2E |

### 8.2 Controlled Dry-Runs

| Platform | Command | Validation |
|----------|---------|------------|
| LinkedIn | `python main.py apply --board linkedin --dry-run --job-url "..."` | No submit, HITL works, audit logged |
| Wellfound | `python main.py apply --board wellfound --dry-run --job-url "..."` | No submit, modal flow works |
| Indeed | `python main.py discover --board indeed --keywords "python" --dry-run` | Discovery only, no apply attempt |
| ATS (Greenhouse) | `python main.py apply --board greenhouse --dry-run --job-url "..."` | External handoff works |

---

## 9. Wave 7: Final Release Review

### 9.1 Final Report: `docs/architecture/final_refactoring_report.md`

Must contain:
1. Executive summary
2. Before/after architecture diagrams
3. Module migration map (every important module)
4. Platform isolation matrix
5. Dependency graph (post-refactoring)
6. Cleanup results (actual counts)
7. Test results (actual commands + results)
8. Preserved behavior list
9. Remaining technical debt
10. Unresolved clarifications
11. Final readiness status

### 9.2 Readiness Status Options

- `REFACTORING INCOMPLETE`
- `ARCHITECTURALLY DECOUPLED — TESTING REQUIRED`
- `INTERNAL DRY-RUN READY`
- `HUMAN-SUPERVISED PILOT READY`
- `PRODUCTION READY`

**Production ready requires**: Human-supervised pilot on real job pages with operator present.

---

## 10. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Contract changes during Wave 2 | Medium | High | Frozen contracts, change proposal process |
| Platform adapter breaks shared workflow | Low | High | Platform owns workflow; orchestrator only coordinates |
| Intelligence layer needs platform context | Medium | Medium | JobContext/Question contracts include platform provenance |
| Performance regression | Low | Medium | Benchmark each layer independently |
| Test gaps in new architecture | Medium | High | New isolation tests + existing regression suite |
| Data migration issues | Low | High | Run Django migrations in test DB first |
| Platform-specific bugs masked by shared code | Medium | Medium | Platform-owned tests with real fixtures |

---

## 11. Communication Plan

| Cadence | Meeting | Participants |
|---------|---------|--------------|
| Daily | Standup (15 min) | All agents |
| Wave boundary | Architecture Review (60 min) | Principal Architect + Layer Leads |
| Weekly | Integration Sync (30 min) | All agents |
| Ad-hoc | Contract Change Review | Principal Architect + Affected Leads |

---

## 12. Rollback Plan

If critical issues found:

1. **Wave 2-3**: Revert worktree, legacy code untouched
2. **Wave 4**: Feature flag to disable new orchestration
3. **Wave 5**: Git revert cleanup commits
4. **Wave 6-7**: Document known issues, defer to next cycle

**Git Strategy**: Each wave on separate branch. Merge only after validation.

---

**Status**: DRAFT - Awaiting Wave 1 review and approval.
