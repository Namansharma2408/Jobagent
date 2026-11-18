# Live Application Execution Flow

**Version**: 1.0
**Date**: 2026-11-03
**Purpose**: Document the actual end-to-end execution flow from job discovery to submission outcome persistence.

---

## 1. Complete Execution Trace

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ MAIN.PY / SUPERVISOR.PY / APPLICATION_WORKER.PY                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│ JOB DISCOVERY & QUEUE CLAIM                                                          │
│ • BoardAdapter.stream_jobs() yields DiscoveredJob                                   │
│ • queue.claim_next(worker_id) → DiscoveredJob                                       │
│ • IdempotencyStore.already_submitted() check                                        │
│ • approval_ledger.is_approved(job_id) check                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│ PROVIDER.APPLY_TO_JOB(job)  [e.g., LinkedInBoard.apply_to_job]                     │
│ • page.goto(job.url)                                                                │
│ • wait_for_readiness (title/heading visible)                                        │
│ • DetectApplicationMethod: EASY_APPLY / EXTERNAL / AUTH_REQUIRED / etc.            │
└────────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│ DETERMINISTICAPPLICATIONAGENT.run(job)                                              │
│                                                                                      │
│ 1. _reset()                                                                         │
│    - state = JOB_DETAILS                                                            │
│    - intel_context = None                                                           │
│    - _current_job_id, _current_company, _current_role_category                     │
│                                                                                      │
│ 2. Main loop (max_steps=20):                                                        │
│    for step in 1..max_steps:                                                        │
│       _update_state()  →  detects: JOB_DETAILS, APPLICATION_FORM, REVIEW,          │
│                           SUBMITTED, SECURITY_CHALLENGE                             │
└────────────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
        ┌───────────────────┐         ┌───────────────────┐
        │ STATE: JOB_DETAILS │         │ STATE: APP_FORM   │
        └───────────────────┘         └───────────────────┘
                    │                           │
                    ▼                           ▼
        _handle_job_details()         _handle_form()  ◄─── MAIN INTEGRATION POINT
                    │                           │
                    ▼                           ▼
        1. Start intelligence ctx      1. SCAN form (no fill)
        2. intel.on_job_opened()       2. INTELLIGENCE PROCESSING
        3. Extract JD from page        3. FILL with validated answers
        4. Classify job                4. HANDLE unresolved
        5. Detect apply method         5. TRANSITION (Next/Review/Submit)
                    │                           │
                    └─────────────┬─────────────┘
                                  ▼
                    ┌───────────────────────┐
                    │ STATE: REVIEW         │
                    └───────────────────────┘
                                  │
                                  ▼
                    _handle_review()
                                  │
                                  ▼
                    ┌───────────────────────┐
                    │ SUBMIT or NEEDS_REVIEW│
                    └───────────────────────┘
                                  │
                                  ▼
                    _record_intelligence_outcome()
                                  │
                                  ▼
                    ┌───────────────────────┐
                    │ PERSISTENCE & AUDIT   │
                    └───────────────────────┘
```

---

## 2. Detailed Step-by-Step Flow

### Phase A: Job Details & JD Extraction

```python
# In DeterministicApplicationAgent._handle_job_details()

# 1. Initialize intelligence context (if not exists)
if self.intel_context is None:
    self.intel_context = self.intelligence.start_application(
        job_id=job_id,           # UUID from job or generated
        company=company,         # from job.company
        role_category=role_cat   # from job.role_category
    )
    self.intel_context.page = self.page  # CRITICAL: set page ref

# 2. Extract job intelligence
self.intelligence.on_job_opened(self.intel_context)

# In ApplicationIntelligenceEngine.on_job_opened():
#   jd_data = extract_job_description_from_page(ctx.page)
#   ctx.job_description_text = jd_data.raw_text
#   ctx.job_url = jd_data.url
#   ctx.extracted_at = jd_data.extracted_at
#
#   extraction_result = jd_extractor.extract(
#       raw_text=jd_text,
#       source_url=ctx.job_url,
#       job_id=ctx.job_id,
#       title=jd_data.title,
#       company_name=jd_data.company
#   )
#   → ExtractionResult with job_context, evidence_bundles, deterministic_facts
#
#   normalization_result = job_normalizer.normalize(...)
#   ctx.job_context = normalization_result.job_context
#
#   classification_result = job_classifier.classify(ctx.job_context)
#   ctx.job_classification = classification_result.classification
```

**JD Extraction Selectors (Priority Order):**
1. LinkedIn: `h1.top-card-layout__title`, `.jobs-description__content`, `#job-details`
2. Greenhouse iframe: `h1#job-title`, `#job-description` (in frame)
3. Lever: `h1.posting-headline`, `.posting-description`
4. Generic: `h1`, `main`, `[role='main']`, `article`, `.job-description`

**Output**: `JobContext` with:
- `title`, `company`, `location`, `description`, `raw_description`
- `work_mode`, `employment_type`, `seniority`, `job_family`
- `experience` (min/max years), `technical` (skills by category)
- `legal` (sponsorship, work_auth), `compensation` (salary range)
- `extraction_confidence`, `completeness`, `warnings`

---

### Phase B: Form Detection & Question Intelligence

```python
# In DeterministicApplicationAgent._handle_form()

# 1. SCAN form (no filling yet)
snapshot = self.form_engine.runner.scanner.scan(self.page)
# → FormSnapshot with fields (FormField objects)

# 2. INTELLIGENCE PROCESSING
if self.intel_context:
    frame = find_application_frame(self.page)  # for Greenhouse, etc.

    detection_output = self.intelligence.on_form_detected(
        self.intel_context,
        snapshot,
        step_count=1,
        has_review=False,
        has_submit=False,
        frame=frame,
    )
```

**FormDetectionOutput contains:**
- `scanner_hints: ScannerHints` - expected categories, control kinds
- `resolver_hints: ResolverHints` - field_hints with profile mappings
- `question_set: QuestionSet` - classified questions
- `extraction_warnings: List[str]`

**Question Extraction Flow:**
```
FormSnapshot.fields
    ▼
QuestionExtractor.extract_from_page(page/frame)
    ▼
For each FormField:
    ▼
    - field_kind → AnswerType (TEXT, SELECT, RADIO, etc.)
    - canonical = canonicalize(field.question)
    - ALIASES match → profile_key → Category/Subcategory
    - criticality: KNOCKOUT (work_auth, sponsorship) / REQUIRED / DEMOGRAPHIC / etc.
    - profile_key mapping (e.g., "email" → contact.email)
    - options → QuestionOption (with decline detection)
    - validation_rules (format, allowed_values, required)
    - knockout_values (e.g., sponsorship="yes" → knockout)
    ▼
ExtractedQuestion objects
    ▼
QuestionSet (with counts: total, required, knockout, classified, ambiguous)
```

**Question Classification with JobContext:**
```python
# classify_questions_with_job_context(question_set, job_context)
# For each question:
#   - Attach job_context for LLM prompts
#   - Deterministic: ALIASES match (from forms.resolver)
#   - Keyword fallback
#   - LLM if confidence < 0.6:
#       Prompt includes: question, context, field_kind, options, job_context summary
#   - Returns updated QuestionSet with:
#       category, subcategory, confidence, method, reasoning
#       criticality, profile_key, profile_key_confidence
```

---

### Phase C: Candidate Answer Generation

```python
# In ApplicationIntelligenceEngine.generate_candidate_answers()

generated_answers = {}
for question in ctx.question_set.questions:
    if question.question_id in ctx.generated_answers:
        continue

    answer = ctx.candidate_orchestrator.generate_answer(
        question_id=question.question_id,
        canonical_question_id=question.canonical_question,
        question_text=question.question_text,
        question_category=question.category.value,
        question_subcategory=question.subcategory.value,
        answer_type=question.answer_type,
        required=question.required,
        options=[opt.value for opt in question.options],
        max_length=None,
        job_context=ctx.job_context,
    )

    validated = ValidatedAnswer(
        question_id=question.question_id,
        answer_text=answer.answer_text,
        answer_value=answer.answer_value,
        selected_options=answer.selected_options,
        answer_strategy=answer.answer_strategy.value,
        evidence_ids=answer.evidence_ids,
        confidence=answer.confidence,
        validation_status=answer.validation_status.value,
        requires_human_review=answer.requires_human_review,
        review_reason=answer.review_reason or "",
    )
    generated_answers[question.question_id] = validated
```

**Answer Strategy Selection:**
| Category/Subcategory | Strategy | Conditions |
|---------------------|----------|------------|
| PERSONAL_INFO, CONTACT, EDUCATION (basic) | DIRECT_RETRIEVAL | Profile fact exists |
| EXPERIENCE_YEARS, SKILL_YEARS, NOTICE_PERIOD | CALCULATED | Computable from profile |
| Approved in memory | APPROVED_REUSE | Matches job family/seniority |
| PREFERENCES, WORK_AUTH, COMPENSATION | TEMPLATE_GENERATION | Has options, predictable |
| TECHNICAL_EXPERIENCE, BEHAVIORAL, MOTIVATION | LLM_GENERATION | High-relevance evidence |
| HIGH_RISK, INSUFFICIENT_EVIDENCE | HUMAN_REVIEW | Knockout, legal, unknown |

**Validation Pipeline:**
1. Evidence support check
2. Option validation (SELECT/RADIO/CHECKBOX must match available)
3. Length limits (word/char)
4. Cross-field consistency

**GeneratedAnswer → ValidatedAnswer:**
- `validation_status`: READY, READY_WITH_REVIEW, NEEDS_HUMAN_REVIEW, INSUFFICIENT_EVIDENCE, BLOCKED
- `requires_human_review`: True if validation failed or strategy=HUMAN_REVIEW

---

### Phase D: Answer Mapping to DOM Controls

```python
# In ApplicationIntelligenceEngine.map_answers_to_form_controls()

resolver_hints = {}
for field in form_snapshot.fields:
    # Match question ↔ field by canonical text
    for q in ctx.question_set.questions:
        if _questions_match(q.question_text, field.question):
            if q.question_id in ctx.generated_answers:
                ans = ctx.generated_answers[q.question_id]

                # Validate options
                if q.answer_type in (SELECT, RADIO, CHECKBOX):
                    field_options = [opt.value for opt in field.options]
                    invalid = [o for o in ans.selected_options if o not in field_options]
                    if invalid:
                        ans.validation_status = "BLOCKED"
                        ans.requires_human_review = True
                        continue

                resolver_hints[field.field_id] = {
                    "answer_text": ans.answer_text,
                    "answer_value": ans.answer_value,
                    "selected_options": ans.selected_options,
                    "confidence": ans.confidence,
                    "validation_status": ans.validation_status,
                    "evidence_ids": ans.evidence_ids,
                    "question_id": q.question_id,
                    "subcategory": q.subcategory.value,
                }
```

**Key Validation Rules:**
- SELECT/RADIO: selected_options must be subset of field.options.values
- CHECKBOX: each selected option must exist in field
- BOOLEAN: Yes/No polarity validated against question text
- FILE: only if resume exists and verified
- Never fabricate options not present in DOM

---

### Phase E: Form Filling with Intelligence Hints

```python
# In FormEngine.process(page, scanner_hints, resolver_hints)

# 1. Scan (with scanner_hints if provided)
snapshot = scanner.scan(page, hints=scanner_hints)

# 2. Resolve (with resolver_hints taking PRIORITY)
for field in snapshot.fields:
    # Priority 1: Resolver hints (intelligence answers)
    hint = resolver_hints.get(field.field_id)
    if hint and hint["validation_status"] in ("READY", "READY_WITH_REVIEW"):
        resolution = Resolution(
            answer=hint["answer_value"],
            source=ResolutionSource.PROFILE,
            confidence=hint["confidence"],
            reason=f"intelligence: {hint['question_id']}"
        )
    # Priority 2: Country resolver
    # Priority 3: Legacy deterministic resolver
    # Priority 4: Verified cache
    # Priority 5: LLM fallback (required only)

# 3. Fill (FormExecutor)
# 4. Verify (FormVerifier)
# 5. Return FormRunResult
```

**FormRunResult contains:**
- `snapshot: FormSnapshot` - fields with filled values
- `passes: int` - number of scan/resolve/fill cycles
- `filled: int` - successfully filled fields
- `unresolved: List[FormField]` - fields without answers
- `stopped_reason: str` - why filling stopped

---

### Phase F: Unresolved Field Handling & Transitions

```python
# In _handle_form() after engine_result

# Check high-risk unresolved
high_risk_unresolved = []
for field in result.unresolved:
    if field.required:
        qid = match_question(field.question)
        if qid and qid in generated_answers:
            ans = generated_answers[qid]
            if ans.requires_human_review or ans.validation_status in BLOCKED_STATUSES:
                high_risk_unresolved.append((field, ans))

if high_risk_unresolved:
    logger.warning(f"High-risk unresolved: {len(high_risk_unresolved)}")
    # Continue to HITL for first required unresolved

# HITL for required unresolved
required_unresolved = [f for f in result.unresolved if f.required]
if required_unresolved:
    first = required_unresolved[0]
    question_token = generate_token()
    pending = request_user_answer(
        application_id=self.application_id,
        question_token=question_token,
        question_text=first.question,
        answer_type=first.kind.value,
        options=[opt.value for opt in first.options],
    )
    return _result("needs_review", "Awaiting human input...")

# All required complete → check for Review/Submit
if is_review_page(page) or find_submit_button(page):
    self.state = WorkflowState.REVIEW
    return self._handle_review()

# Click Next → verify transition → loop
```

---

### Phase G: Review & Submission

```python
# In _handle_review()

# Verify final submit button is REAL
final_submit = find_submit_button(page)
if final_submit and is_real_submit(final_submit):
    # Check auto-submit policy
    if self.auto_submit and is_approved(job_id):
        final_submit.click()

        # Wait for confirmation
        if wait_for_submission_confirmation(page):
            self.state = WorkflowState.SUBMITTED
            return _result("applied", "Submission confirmed")
        else:
            # UNKNOWN_SUBMISSION_STATE - never auto-retry
            self.idempotency.mark_unknown(...)
            return _result("unknown", "Submission state unverified")
    else:
        return _result("needs_review", "Awaiting approval for submission")
```

**Submission Safety:**
- `JOBAGENT_ALLOW_SUBMIT=1` required
- Per-job approval in `data/review_approvals.jsonl`
- `--dry-run` always wins over `--auto-submit`
- `UNKNOWN_SUBMISSION_STATE` if no confirmation
- Never auto-retry unknown state

---

### Phase H: Persistence & Audit

```python
# In _record_intelligence_outcome()

self.intelligence.record_outcome(
    ctx=self.intel_context,
    result=result,
    snapshot=final_snapshot,
    transition_results=transition_history,
)

# In ApplicationIntelligenceEngine.record_outcome():
# Logs: application_id, job_id, status, note
# Could persist to DB:
# - JobContext, JobClassification
# - QuestionSet, classifications
# - GeneratedAnswers, validation results
# - Resolver hints used
# - Resume artifacts
# - Review decisions
# - Submission state
```

**Database Models (Existing):**
- `Application` - core application record with `metadata_json`
- `ApplicationQuestion` - per-field with `canonical_key`, `answer_source`, `confidence`, `graph_fact_ids_json`
- `UserQuestion` - HITL questions with `status`, `answer`

**Audit Trail Fields:**
- `application_id` (Django PK)
- `job_id` (provider job ID)
- `schema_version` on all intelligence objects
- Timestamps: `created_at`, `updated_at`, `answered_at`
- Source references: `source_field_id`, `evidence_ids`

---

## 3. Multi-Step Form Handling

```
Step 1: Personal Info
    ▼ scan → extract → classify → answer → fill → Next
Step 2: Experience
    ▼ scan → extract → classify → answer → fill → Next
Step 3: Work Authorization
    ▼ scan → extract → classify → answer → fill → Next
Step 4: Demographics (EEO)
    ▼ scan → extract → classify → answer → fill → Review
Step 5: Review Page
    ▼ verify all answers → Submit
```

**Question Accumulation:**
- `ctx.question_set` accumulates across steps
- `_merge_question_sets()` deduplicates by `canonical_question`
- `ctx.step_question_map[step_num] = [question_ids]`
- `source_steps` on merged questions tracks all occurrences

---

## 4. Error Handling & Recovery Points

| Failure Point | Recovery | State |
|---------------|----------|-------|
| JD extraction empty | Warning, continue with minimal context | JOB_DETAILS |
| Page load timeout | Retry once, then fail | JOB_DETAILS |
| No form fields found | HITL / needs_review | APPLICATION_FORM |
| Question classification failed | Keyword fallback → LLM → OTHER | APPLICATION_FORM |
| No candidate evidence | Strategy → HUMAN_REVIEW | APPLICATION_FORM |
| Option validation failed | Block answer, HUMAN_REVIEW | APPLICATION_FORM |
| Form fill verification failed | Record, HITL | APPLICATION_FORM |
| Submit confirmation missing | UNKNOWN_SUBMISSION_STATE | REVIEW |
| Network error during apply | mark_unknown, fail closed | Any |

---

## 5. Configuration Points

```python
# In DeterministicApplicationAgent.__init__()
auto_submit: bool = False              # Safety gate
external_applications: bool = False    # Allow external apply
max_steps: int = 20                    # Loop protection
knowledge_path: str = "config/knowledge.json"
ollama_model: str = "qwen3.5:9b"       # For LLM fallback
application_id: int | None = None      # Django PK for HITL
send_hitl_notifications: bool = True   # Telegram notifications
```

```python
# In ApplicationIntelligenceEngine.__init__()
ollama_model: str = "qwen3.5:9b"
ollama_base_url: str = "http://127.0.0.1:11434"
ollama_timeout: float = 120.0
enable_llm: bool = True
confidence_threshold: float = 0.6
```

---

## 6. Observability Hooks

```python
# Structured log fields (all stages)
{
    "application_id": int,
    "job_id": str,
    "stage": "jd_extraction|question_extraction|classification|answer_generation|form_fill|submission",
    "question_id": str,
    "form_step": int,
    "schema_version": "1.0",
    "duration_ms": int,
    "status": "success|partial|failed",
    "details": {...}
}

# Example: Answer generation log
{
    "application_id": 12345,
    "job_id": "linkedin_123456",
    "stage": "answer_generation",
    "question_id": "q_a1b2c3d4",
    "strategy": "CALCULATED",
    "subcategory": "TOTAL_EXPERIENCE_YEARS",
    "confidence": 0.9,
    "validation_status": "READY",
    "evidence_ids": ["experience_calculation"],
    "duration_ms": 12,
}
```
