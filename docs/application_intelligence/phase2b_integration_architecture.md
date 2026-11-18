# Phase 2B Integration Architecture

**Version**: 1.0
**Date**: 2026-11-03
**Status**: Implementation in Progress

---

## 1. Overview

This document describes the integrated architecture for Phase 2B of the Application Intelligence Engine, connecting:
- **WS1 (Job Intelligence)**: JobContext extraction, classification
- **WS2 (Candidate Intelligence)**: Evidence retrieval, answer generation, validation
- **Browser Executor**: Form scanning, filling, verification
- **Application Workflow**: State machine, persistence, safety gates

---

## 2. Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DETERMINISTICAPPLICATIONAGENT                        │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    APPLICATIONINTELLIGENCEENGINE                      │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────────┐  │  │
│  │  │   WS1: JOB   │  │   WS2:       │  │       INTEGRATION          │  │  │
│  │  │ INTELLIGENCE │  │ CANDIDATE    │  │       LAYER                │  │  │
│  │  │              │  │ INTELLIGENCE │  │                            │  │  │
│  │  │ • JDExporter │  │              │  │ • FormDetectionInput/Output│  │  │
│  │  │ • Normalizer │  │ • Orchestr.  │  │ • CandidateAnswerInput     │  │  │
│  │  │ • Classifier │  │ • Retriever  │  │ • ValidatedAnswer          │  │  │
│  │  │              │  │ • Validator  │  │ • map_answers_to_controls  │  │  │
│  │  │              │  │ • AnswerOrch.│  │ • generate_candidate_ans   │  │  │
│  │  │              │  │ • ResumeTail.│  │                            │  │  │
│  │  └──────────────┘  └──────────────┘  └────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │                                        │
│                    ┌───────────────┼───────────────┐                       │
│                    ▼               ▼               ▼                       │
│            ┌──────────────┐ ┌──────────────┐ ┌──────────────┐             │
│            │  FORM ENGINE │ │  BROWSER     │ │  PERSISTENCE │             │
│            │  (legacy +   │ │  (Playwright)│ │  (Django ORM)│             │
│            │   hints)     │ │              │ │              │             │
│            └──────────────┘ └──────────────┘ └──────────────┘             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Data Flow

### 3.1 Job Intelligence Flow (WS1)

```
Job Page Opened
      │
      ▼
extract_job_description_from_page(page) ──▶ {title, company, location, description, raw_text, url}
      │
      ▼
JDExporter.extract(raw_text, source_url, job_id, title, company_name)
      │
      ├─▶ Deterministic extraction (parser.py)
      │    ├─ Salary, Experience, Work Mode, Employment Type
      │    ├─ Sponsorship, Work Authorization, Location
      │    ├─ Seniority, Job Family, Skills, Education
      │    └─ Section splitting
      │
      ├─▶ EvidenceBundle creation (merge_facts_into_bundles)
      │
      ├─▶ JobContext building (_build_context_from_evidence)
      │
      ├─▶ LLM gap filling (_run_llm_extraction) [optional]
      │
      ├─▶ Normalization (JobNormalizer.normalize)
      │
      └─▶ Classification (JobClassifier.classify) ──▶ JobClassification
            │
            ├─ Job Family, Seniority, Domain
            ├─ Work Arrangement, Experience Level
            ├─ Geographic/Eligibility Restrictions
            ├─ Required vs Preferred Skills
            ├─ Quality Warnings, Fraud Detection
            └─ Confidence Score
```

### 3.2 Question Intelligence Flow (WS2 - Part 1)

```
Form Detected (on_form_detected)
      │
      ▼
QuestionExtractor.extract_from_page(page/frame)
      │
      ├─▶ scan_page/scan_frame (FormSnapshot)
      │
      ├─▶ Convert FormField → ExtractedQuestion
      │    ├─ Field kind → AnswerType
      │    ├─ Alias matching → Category/Subcategory
      │    ├─ Criticality (KNOCKOUT, REQUIRED, etc.)
      │    ├─ Profile key mapping
      │    ├─ Options conversion
      │    └─ Validation rules
      │
      └─▶ QuestionSet (with metadata)
```

### 3.3 Question Classification with JobContext

```
QuestionSet + JobContext
      │
      ▼
QuestionClassifier.classify(question_set) with JobContext
      │
      ├─▶ Deterministic alias matching (resolver ALIASES)
      │
      ├─▶ Keyword fallback
      │
      ├─▶ LLM classification for ambiguous (< confidence_threshold)
      │    └─ Prompt includes: question, context, field kind, options
      │
      └─▶ Enhanced QuestionSet with:
           ├─ category, subcategory, confidence, method
           ├─ criticality, profile_key, knockout_values
           └─ JobContext-aware classification for:
                - WORK_AUTHORIZED (needs job country)
                - SPONSORSHIP_REQUIRED (needs job sponsorship statement)
                - WILLING_TO_RELOCATE (needs job location)
                - REMOTE_WORK (needs job work_mode)
```

### 3.4 Candidate Intelligence Flow (WS2 - Part 2)

```
QuestionSet (classified) + JobContext + CandidateProfile
      │
      ▼
CandidateIntelligenceOrchestrator.generate_answers_batch()
      │
      ▼
For each question:
      │
      ├─▶ EvidenceRetriever.retrieve()
      │    ├─ Profile facts
      │    ├─ Employment records
      │    ├─ Projects
      │    ├─ Skills with experience years
      │    └─ Work authorization by country
      │
      ├─▶ AnswerOrchestrator._select_strategy()
      │    ├─ DIRECT_RETRIEVAL (identity, contact, education)
      │    ├─ CALCULATED (experience years, skill years)
      │    ├─ APPROVED_REUSE (memory match)
      │    ├─ TEMPLATE_GENERATION (preferences, work auth)
      │    ├─ LLM_GENERATION (technical, behavioral, motivation)
      │    └─ HUMAN_REVIEW (insufficient evidence, high risk)
      │
      ├─▶ AnswerOrchestrator._execute_strategy()
      │
      ├─▶ Validation (AnswerValidator.validate())
      │    ├─ Evidence support check
      │    ├─ Option validation
      │    ├─ Length limits
      │    └─ Cross-field consistency
      │
      └─▶ GeneratedAnswer with:
           ├─ answer_text, answer_value, selected_options
           ├─ answer_strategy, evidence_ids, supported_claims
           ├─ confidence, validation_status
           └─ requires_human_review, review_reason
```

### 3.5 Answer Mapping & Form Filling

```
GeneratedAnswers + FormSnapshot
      │
      ▼
map_answers_to_form_controls()
      │
      ├─▶ Match question ↔ field (canonical text match)
      │
      ├─▶ Validate against field options
      │    ├─ SELECT/RADIO: exact option value match
      │    ├─ CHECKBOX: multi-select validation
      │    └─ BOOLEAN: Yes/No polarity check
      │
      ├─▶ Build resolver_hints dict
      │    {field_id: {answer_text, answer_value, selected_options,
      │                 confidence, validation_status, evidence_ids,
      │                 question_id, subcategory}}
      │
      └─▶ Convert to AdaptiveHints (ResolverHints)
```

### 3.6 Form Engine Execution (with Intelligence Hints)

```
FormEngine.process(page, scanner_hints, resolver_hints)
      │
      ├─▶ Scan (with scanner_hints)
      │
      ├─▶ Resolve (with resolver_hints)
      │    ├─ Priority 1: resolver_hints (intelligence answers)
      │    ├─ Priority 2: Country resolver
      │    ├─ Priority 3: Legacy deterministic resolver
      │    ├─ Priority 4: Verified cache
      │    ├─ Priority 5: LLM fallback (required only)
      │
      ├─▶ Fill (FormExecutor)
      │
      ├─▶ Verify (FormVerifier)
      │
      └─▶ FormRunResult
            ├─ snapshot (filled fields)
            ├─ filled_count
            ├─ unresolved (with reasons)
            └─ stopped_reason
```

---

## 4. Integration Contracts

### 4.1 FormDetectionInput (v1.0)

```python
@dataclass
class FormDetectionInput:
    application_id: str
    job_context: JobContext
    page: Page
    form_snapshot: FormSnapshot
    form_step: int
    step_count: int
    review_state: bool
    submit_state: bool
    frame: Optional[Frame] = None
```

### 4.2 FormDetectionOutput (v1.0)

```python
@dataclass
class FormDetectionOutput:
    scanner_hints: ScannerHints
    resolver_hints: ResolverHints
    workflow_hints: Optional[WorkflowHints]
    question_set: QuestionSet
    extraction_warnings: List[str]
    schema_version: str = "1.0"
```

### 4.3 ValidatedAnswer (v1.0)

```python
@dataclass
class ValidatedAnswer:
    question_id: str
    answer_text: str
    answer_value: Any
    selected_options: List[str]
    answer_strategy: str  # DIRECT_RETRIEVAL, CALCULATED, APPROVED_REUSE, TEMPLATE_GENERATION, LLM_GENERATION, HUMAN_REVIEW, ERROR
    evidence_ids: List[str]
    confidence: float
    validation_status: str  # READY, READY_WITH_REVIEW, NEEDS_HUMAN_REVIEW, INSUFFICIENT_EVIDENCE, BLOCKED
    requires_human_review: bool
    review_reason: str
    schema_version: str = "1.0"
```

### 4.4 CandidateAnswerInput (v1.0)

```python
@dataclass
class CandidateAnswerInput:
    question: ExtractedQuestion
    job_context: JobContext
    candidate_orchestrator: CandidateIntelligenceOrchestrator
```

---

## 5. Schema Versioning

| Object | Version | Location |
|--------|---------|----------|
| JobContext | 1.0 | `apps/application_intelligence/context/schemas.py` |
| JobClassification | 1.0 | `apps/application_intelligence/context/schemas.py` |
| ExtractedQuestion | 1.0 | `apps/application_intelligence/questions/schemas.py` |
| QuestionSet | 1.0 | `apps/application_intelligence/questions/schemas.py` |
| GeneratedAnswer | 1.0 | `apps/candidate_intelligence/answering/schemas.py` |
| EvidencePacket | 1.0 | `apps/candidate_intelligence/evidence/schemas.py` |
| FormDetectionInput | 1.0 | `apps/applications/intelligence/integration.py` |
| FormDetectionOutput | 1.0 | `apps/applications/intelligence/integration.py` |
| ValidatedAnswer | 1.0 | `apps/applications/intelligence/integration.py` |

**Validation Rule**: All objects exchanged between WS1/WS2 must declare `schema_version`. Reject incompatible versions with clear error.

---

## 6. Error Handling & Safety

### 6.1 Failure Modes

| Stage | Failure | Handling |
|-------|---------|----------|
| JD Extraction | Empty/no description | Warning, continue with minimal JobContext |
| Question Extraction | No fields found | Return empty QuestionSet, trigger HITL |
| Classification | Low confidence | Mark ambiguous, use LLM fallback |
| Evidence Retrieval | No evidence | Strategy → HUMAN_REVIEW |
| Answer Generation | LLM timeout/error | Strategy → HUMAN_REVIEW |
| Validation | Option mismatch | Block answer, HUMAN_REVIEW |
| Form Fill | Verification failed | Record, continue to HITL |

### 6.2 Safety Gates

1. **High-Risk Questions**: WORK_AUTHORIZATION, SPONSORSHIP, COMPENSATION, DEMOGRAPHICS
   - Require validated evidence or HUMAN_REVIEW
   - Never auto-fill from template

2. **Submission Gate**:
   - All required fields resolved
   - No high-risk unresolved
   - Form verification passed
   - Explicit approval in ledger

3. **Idempotency**:
   - Submission started recorded before apply()
   - Unknown outcome → mark UNKNOWN, never retry

---

## 7. Observability

### 7.1 Structured Logs

Every application produces logs with:
- `application_id`, `job_id`, `question_id`, `form_step`, `schema_version`
- Stage timestamps
- Strategy selections with reasoning
- Evidence IDs referenced
- Validation decisions
- DOM control mappings

### 7.2 Key Metrics

- JD extraction completeness
- Questions per form step
- Classification confidence distribution
- Answer strategy distribution
- Validation pass/fail rates
- Form fill success rate
- HITL trigger rate
- Submission confirmation rate

---

## 8. Deployment Configuration

### 8.1 Required Settings

```yaml
# config/automation.yaml additions
application_intelligence:
  enabled: true
  ollama_model: "qwen3.5:9b"
  ollama_base_url: "http://127.0.0.1:11434"
  ollama_timeout: 120.0
  enable_llm: true
  confidence_threshold: 0.6

  job_intelligence:
    enable_llm_gap_fill: true
    max_llm_gaps: 5

  question_intelligence:
    enable_llm_classification: true
    confidence_threshold: 0.6

  candidate_intelligence:
    approved_answers_path: "data/approved_answers.jsonl"
    enable_llm_generation: false  # Requires CL-009 resolution
    max_answer_length: 2000

  risk_policy:
    high_risk_categories:
      - WORK_AUTHORIZATION
      - SPONSORSHIP
      - COMPENSATION
      - DEMOGRAPHICS
      - LEGAL_DECLARATION
    block_on_high_risk_unresolved: true
    require_explicit_consent: true
```

### 8.2 Feature Flags

- `JOB_INTELLIGENCE_ENABLED`: Master switch for WS1
- `QUESTION_INTELLIGENCE_ENABLED`: Master switch for WS2 question processing
- `CANDIDATE_INTELLIGENCE_ENABLED`: Master switch for WS2 answer generation
- `LLM_GENERATION_ENABLED`: Enable LLM answer composition (requires CL-009)

---

## 9. Testing Strategy

### 9.1 Contract Tests

- Schema validation for all integration objects
- Version mismatch rejection
- Adapter round-trip tests

### 9.2 Integration Tests

- Full pipeline with mocked page
- Multi-step form scenarios
- High-risk question handling
- Candidate compatibility assessment

### 9.3 Regression Tests

- All existing form engine tests pass
- Legacy resolver still works as fallback
- HITL flow unchanged

---

## 10. Migration Path

### Phase 1 (Current): Wrapper Mode
- Intelligence pipeline wraps FormEngine
- Legacy resolver runs as fallback
- Both systems coexist

### Phase 2: Primary Mode
- Intelligence answers take priority
- Legacy resolver only for uncovered fields
- Verified cache shared

### Phase 3: Full Replacement
- Legacy resolver removed
- Intelligence pipeline owns resolution
- All hints from adaptive patterns
