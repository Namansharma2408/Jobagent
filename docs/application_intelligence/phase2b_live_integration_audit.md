# Phase 2B Live Integration Audit

**Date**: 2026-11-03
**Purpose**: Document the actual call graph and integration gaps between WS1 (Job Intelligence), WS2 (Candidate Intelligence), and the production application workflow.

---

## 1. Actual Execution Path (Live Code)

### 1.1 Main Entry Points

| Entry Point | File | Purpose |
|-------------|------|---------|
| `main.py` | CLI runner, boards, career pages, `--discover-only`, outreach, auth, Wellfound DOM |
| `supervisor.py` | 5-hour continuous loop that shells out to `main.py` |
| `apps/applications/worker.py` | Queue-based worker that processes claimed jobs |
| `apps/applications/management/commands/application_worker.py` | Django management command wrapper |

### 1.2 Core Application Workflow

```
Job Discovery (main.py / supervisor.py)
    ↓
Job Selected & URL Opened (board.apply_to_job)
    ↓
DeterministicApplicationAgent.run(job)  [apps/applications/application.py]
    ↓
_handle_job_details() → JOB_DETAILS state
    ↓
1. Initialize ApplicationIntelligenceContext (line 661-688)
2. intelligence.on_job_opened(ctx)  [integration.py:187] ← STUB: doesn't extract JD
3. Detect application method (EASY_APPLY, EXTERNAL_APPLY, etc.)
4. Click Easy Apply → wait for fields
5. State → APPLICATION_FORM
    ↓
_handle_form() → APPLICATION_FORM state
    ↓
1. FormEngine.process(page)  [forms/engine.py] ← FILLS FORM FIRST
    - Scans form
    - Resolves answers from profile dict
    - Fills controls
    - Returns result with snapshot
2. intelligence.on_form_detected(ctx, snapshot, ...)  [integration.py:262] ← RUNS AFTER FILLING
    - Extracts questions from snapshot
    - Classifies questions
    - Returns hints (dict, not AdaptiveHints object)
3. If hints returned → re-scan with hints, set resolver hints
4. Check unresolved required fields → HITL if needed
5. Look for Review/Submit → transition states
    ↓
_handle_review() → REVIEW state
    ↓
Submit or needs_review
```

---

## 2. Integration Gaps Identified

### 2.1 Job Context Creation — CRITICAL

**File**: `apps/applications/intelligence/integration.py`, method `_extract_job_description` (line 337-341)

```python
def _extract_job_description(self, ctx: ApplicationIntelligenceContext) -> str:
    """Extract job description from the current page."""
    # This would be called with a page object
    # For now, return empty - the actual extraction happens in the workflow
    return ctx.job_description_text
```

**Issues**:
- Returns empty string — never extracts actual JD from page
- `ctx.job_description_text` defaults to `""` and is never populated
- `ctx.page` reference exists (line 131) but is never set by the workflow
- `ctx.job_url` defaults to `""` and is never populated
- `on_job_opened` is called but title/company/location never extracted from page

**Impact**: JobContext created with empty/no data → classification fails → candidate compatibility meaningless

---

### 2.2 Form Detection Contract Mismatch — CRITICAL

**Caller** (`application.py:1099`):
```python
self.current_hints = self.intelligence.on_form_detected(
    self.intel_context,
    result.snapshot,
    step_count=1,
    has_review=False,
    has_submit=False,
)
```

**Callee** (`integration.py:262`):
```python
def on_form_detected(
    self,
    ctx: ApplicationIntelligenceContext,
    page: Page,
) -> dict[str, Any]:
```

**Mismatches**:
| Aspect | Caller | Callee |
|--------|--------|--------|
| 2nd arg | `FormSnapshot` | `Page` |
| Extra args | `step_count`, `has_review`, `has_submit` | Not accepted |
| Return | Expects object with `.scanner_hints`, `.resolver_hints` | Returns `dict` |

**Impact**: Type errors at runtime, hints not applied correctly

---

### 2.3 Pipeline Ordering — CRITICAL

**Current Order** (`_handle_form`, lines 1062-1105):
1. `FormEngine.process(page)` — **fills form first**
2. `intelligence.on_form_detected()` — runs **after** filling

**Required Order**:
1. Scan form → extract questions
2. Classify questions with JobContext
3. Retrieve candidate evidence
4. Generate & validate answers
5. Map to DOM controls
6. Fill form
7. Verify filled form

**Impact**: Intelligence engine is observer only; old resolver fills form without WS1/WS2 context

---

### 2.4 Candidate Intelligence Not Integrated — CRITICAL

**File**: `apps/candidate_intelligence/orchestrator.py` — `CandidateIntelligenceOrchestrator` class exists but:
- Never instantiated in production workflow
- Never called from `DeterministicApplicationAgent`
- `FormEngine` uses `profile` dict directly (legacy resolver)

**Impact**: WS2 completely bypassed in production

---

### 2.5 QuestionClassifier Missing JobContext — HIGH

**File**: `apps/application_intelligence/questions/classifier.py`

The `QuestionClassifier.classify()` method (line 59) only receives `QuestionSet`. No `JobContext` parameter.

Questions requiring job context:
- "Are you authorized to work in [country]?" → needs job location
- "Will you require visa sponsorship?" → needs job sponsorship statement
- "Can you work from [location]?" → needs job location/remote policy
- "Are you willing to relocate to [city]?" → needs job location

**Impact**: Context-dependent questions misclassified or classified as UNKNOWN

---

### 2.6 JobClassifier Has Hardcoded Candidate Profile — HIGH

**File**: `apps/application_intelligence/context/job_classifier.py`, lines 39-57:

```python
CANDIDATE_PROFILE = {
    "years_experience": 5,
    "seniority": SeniorityLevel.MID,
    "preferred_families": [...],
    "preferred_work_modes": [WorkMode.REMOTE, WorkMode.HYBRID],
    "requires_sponsorship": False,
    "work_authorizations": [WorkAuthorizationRequirement.ANY_AUTHORIZATION],
    "preferred_locations": ["US", "CA", "Remote"],
    "skills": {"Python", "Go", "JavaScript", ...},
}
```

**Issues**:
- Hardcoded fake candidate — not from actual profile
- Mixes job classification with candidate compatibility
- Used in `_calculate_role_relevance`, `_calculate_seniority_relevance`, etc.

**Impact**: Job classification polluted with fake candidate assumptions

---

### 2.7 Multi-Step Form Collection — MEDIUM

**Current**: Each form step scanned independently in `_handle_form` loop. No persistent question collection across steps.

**Required**: Persistent `QuestionSet` per application that accumulates questions from all steps, preserving:
- Source step for each question
- DOM metadata (label, context, field type, required, options, frame info)
- Stable question IDs with deduplication by semantic identity

---

### 2.8 Deterministic Form-Control Mapping — MEDIUM

**Current**: `FormEngine`/`DynamicFormRunner` maps answers to controls using legacy resolver logic. No integration with WS2 validated answers.

**Required**: After WS2 generates validated answers, map each to exact DOM control using:
- Stable question ID → field ID mapping
- Option validation (answer must match available option)
- Polarity checks for boolean questions
- Multi-select vs single-select handling

---

### 2.9 Risk-Aware Answer Policies — MEDIUM

**Current**: No systematic risk classification. High-impact questions (work auth, sponsorship, salary, demographics) treated same as low-risk.

**Required**: Policy layer that:
- Blocks auto-fill for high-risk unknowns
- Requires explicit candidate approval for legal declarations
- Enforces country-specific authorization matching
- Never infers EEO/demographic answers

---

### 2.10 Application Persistence & Audit — MEDIUM

**Current**: `Application` and `ApplicationQuestion` models exist but:
- Intelligence data (JobContext, QuestionSet, evidence, validation) not persisted
- `metadata_json` field unused for structured intelligence
- No schema versioning on persisted objects

**Required**: Versioned persistence of all intelligence artifacts with audit trail.

---

## 3. Contract Status

### 3.1 WS1/WS2 Contract

**File**: `docs/application_intelligence/phase2_integration_contract.md` — **NOT FOUND** (referenced in task but doesn't exist)

**Actual shared types** (duplicated/incompatible):
| Type | WS1 Location | WS2 Location | Status |
|------|--------------|--------------|--------|
| `JobContext` | `apps/application_intelligence/context/schemas.py` | Imported in WS2 | ✅ Single source |
| `QuestionSet` | `apps/application_intelligence/questions/schemas.py` | Not used in WS2 | ⚠️ WS2 uses dict |
| `ExtractedQuestion` | `apps/application_intelligence/questions/schemas.py` | Not used in WS2 | ⚠️ WS2 uses dict |
| `GeneratedAnswer` | N/A | `apps/candidate_intelligence/answering/schemas.py` | ✅ WS2 only |
| `EvidencePacket` | N/A | `apps/candidate_intelligence/evidence/schemas.py` | ✅ WS2 only |

**Gap**: WS2 `generate_answer` expects dict questions, not `ExtractedQuestion` objects. No adapter in production path.

---

## 4. Test Coverage Reality

| Test Type | Coverage | Notes |
|-----------|----------|-------|
| Unit tests (fixtures) | ✅ Pass | Test isolated modules with mock data |
| Form scanner tests | ✅ Pass | Test bulk extraction logic |
| Job classifier tests | ⚠️ Limited | Uses hardcoded candidate profile |
| Question classifier tests | ⚠️ Limited | No JobContext integration tested |
| Candidate orchestrator tests | ⚠️ Management command only | `test_candidate_intelligence.py` — not in live path |
| End-to-end browser tests | ❌ None | No integration test exercising full pipeline |
| Multi-step form tests | ❌ None | Single-step only |
| Resume tailoring tests | ❌ None | Module exists, not tested in pipeline |

---

## 5. Required Fixes Priority

| Priority | Issue | Files to Fix |
|----------|-------|--------------|
| P0 | Real JD extraction from page | `integration.py:_extract_job_description`, `application.py:_handle_job_details` |
| P0 | Fix form detection contract | `integration.py:on_form_detected`, `application.py:_handle_form` |
| P0 | Reverse pipeline order | `application.py:_handle_form` |
| P0 | Integrate CandidateIntelligenceOrchestrator | `application.py`, `integration.py` |
| P1 | Pass JobContext to QuestionClassifier | `classifier.py`, `integration.py` |
| P1 | Remove hardcoded candidate from JobClassifier | `job_classifier.py` |
| P1 | Multi-step question collection | `application.py`, `extractor.py` |
| P2 | Deterministic control mapping | `forms/engine.py`, `integration.py` |
| P2 | Risk-aware answer policies | `candidate_intelligence/answering/orchestrator.py` |
| P2 | Persistence & audit trail | `models.py`, `integration.py` |
| P3 | Resume integration | `resume/tailor.py`, `integration.py` |
| P3 | Integration test command | New management command |

---

## 6. Clarification Items Needed

| ID | Question | Blocking |
|----|----------|----------|
| CL-001 | What is the canonical source for job page JD extraction selectors? (LinkedIn, Indeed, Greenhouse, Lever, etc.) | JD extraction implementation |
| CL-002 | Should `CandidateIntelligenceOrchestrator` be instantiated per-application or as singleton? | Integration architecture |
| CL-003 | What is the approved answer memory path for production? (`data/approved_answers.jsonl`?) | Orchestrator initialization |
| CL-004 | How should multi-step form question deduplication work? (exact text match vs semantic?) | Question collection design |
| CL-005 | What is the submission policy for applications with unresolved high-risk questions? | Risk policy implementation |
| CL-006 | Should the existing `FormEngine` be replaced or wrapped by the new intelligence pipeline? | Pipeline architecture |
| CL-007 | What schema version should be used for persisted intelligence objects? | Persistence design |
| CL-008 | Is the `ApplicationQuestion` model the correct place for intelligence metadata, or new tables needed? | Persistence design |

---

## 7. Next Steps

1. **Create clarification registry** — `docs/application_intelligence/CLARIFICATIONS_REQUIRED.md`
2. **Fix P0 issues** in order:
   - Real JD extraction
   - Form detection contract
   - Pipeline reordering
   - Candidate orchestrator integration
3. **Fix P1 issues**:
   - JobContext passing to classifier
   - Remove hardcoded candidate
4. **Implement P2/P3** incrementally with tests
5. **Create integration test command** per spec
6. **Run full regression suite**

---

## Appendix: Key Code Locations

| Component | File | Key Methods |
|-----------|------|-------------|
| Application Agent | `apps/applications/application.py` | `run()`, `_handle_job_details()`, `_handle_form()` |
| Intelligence Engine | `apps/applications/intelligence/integration.py` | `ApplicationIntelligenceEngine`, `on_job_opened`, `on_form_detected` |
| JD Extractor | `apps/application_intelligence/context/jd_extractor.py` | `JDExporter.extract()`, `_build_context_from_evidence` |
| Question Extractor | `apps/application_intelligence/questions/extractor.py` | `QuestionExtractor.extract_from_page()` |
| Question Classifier | `apps/application_intelligence/questions/classifier.py` | `QuestionClassifier.classify()` |
| Candidate Orchestrator | `apps/candidate_intelligence/orchestrator.py` | `CandidateIntelligenceOrchestrator.generate_answer()` |
| Answer Orchestrator | `apps/candidate_intelligence/answering/orchestrator.py` | `AnswerOrchestrator.generate_answer()` |
| Form Engine | `apps/forms/engine.py` | `FormEngine.process()` |
| Application Models | `apps/applications/models.py` | `Application`, `ApplicationQuestion` |
