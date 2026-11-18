# Current Execution Flows

**Date**: 2026-11-03
**Purpose**: Document the actual runtime execution flows for each major workflow.

---

## 1. Job Discovery Flow

### 1.1 LinkedIn Discovery

```
main.py discover --board linkedin --keywords "python" --location "remote"
    │
    ▼
LinkedInBoard.stream_jobs(keywords, location, ...)
    │
    ├──► login() / ensure_jobs_page()
    │       ├──► Check existing session
    │       ├──► Navigate to linkedin.com/jobs
    │       ├──► _classify_jobs_session() → AUTHENTICATED / CHECKPOINT / LOGIN_REQUIRED
    │       └──► If not authenticated: universal_login_fallback()
    │
    └──► stream_jobs() from apps.jobboards.search
            │
            ├──► Search URL construction (keywords, location, filters)
            ├──► Page navigation with rate limiting
            ├──► _extract_cards() from SERP
            ├──► _parse_card() → JobCard
            ├──► check_job_remote() gate
            └──► yield JobCard

JobCard = {
    job_id, title, company, url, salary_text, parsed_salary,
    search_keyword, location
}
```

### 1.2 Wellfound Discovery

```
main.py discover --board wellfound --keywords "python"
    │
    ▼
WellfoundBoard.stream_jobs(keywords, location, ...)
    │
    ├──► login() → logged-out browsing allowed
    │
    └──► For each keyword:
            ├──► Search URL: role/r/{slug}?remote=true
            ├──► _goto() with commit wait
            ├──► _extract_cards() from page
            ├──► _parse_card() → JobCard
            ├──► Remote-only gate
            ├──► Scroll pagination (mouse wheel)
            └──► yield JobCard
```

### 1.3 Indeed Discovery (Fail-Closed)

```
main.py discover --board indeed --keywords "python"
    │
    ▼
IndeedBoard.stream_jobs()
    │
    ├──► assert_live_indeed_access_authorized() → FAIL if env var not set
    │
    ├──► login() → manual browser login only (--browser-login)
    │
    └──► Discovery via browser (parsing surfaces work offline too)
            ├──► classify_indeed_session()
            ├──► parse_search_html() / card_dict_to_job() (fixture-based)
            └──► yield JobCard

Note: Indeed Apply is SEPARATELY gated by JOBAGENT_INDEED_AUTHORIZED_APPLY=1
```

### 1.4 ATS Discovery

```
main.py discover --board greenhouse|lever|ashby|workday
    │
    ▼
apps.discovery.ats.{provider}.stream_jobs()
    │
    ├──► Provider-specific authentication
    ├──► API or browser-based discovery
    ├──► Provider-specific parsing
    └──► yield JobCard
```

---

## 2. Job Application Flow

### 2.1 LinkedIn Easy Apply

```
main.py apply --board linkedin --job-url "..." --auto-submit
    │
    ▼
LinkedInBoard.apply_to_job(job)
    │
    ├──► _get_or_create_application() → Django Application record
    │
    ├──► DeterministicApplicationAgent(page, profile, auto_submit, application_id)
    │       │
    │       ├──► _reset() → state = JOB_DETAILS
    │       │
    │       ├──► page.goto(job.url) + readiness wait
    │       │
    │       ├──► State machine loop (max_steps=20):
    │       │       │
    │       │       ├──► _update_state() → detect_state()
    │       │       │
    │       │       ├──► SECURITY_CHALLENGE → return security_challenge
    │       │       │
    │       │       ├──► SUBMITTED → return applied
    │       │       │
    │       │       ├──► JOB_DETAILS → _handle_job_details()
    │       │       │       ├──► Initialize ApplicationIntelligenceContext
    │       │       │       ├──► intelligence.on_job_opened() → JD extraction
    │       │       │       ├──► detect_application_method()
    │       │       │       │       ├──► CHECKPOINT → security_challenge
    │       │       │       │       ├──► AUTH_REQUIRED → auth_required
    │       │       │       │       ├──► JOB_UNAVAILABLE → unavailable
    │       │       │       │       ├──► EXTERNAL_APPLY → external/skipped
    │       │       │       │       ├──► NO_APPLY_BUTTON → skipped
    │       │       │       │       └──► EASY_APPLY → click_easy_apply()
    │       │       │       │
    │       │       │       └──► Wait for Easy Apply fields ready
    │       │       │
    │       │       ├──► APPLICATION_FORM → _handle_form()
    │       │       │       ├──► FormEngine.process(page)
    │       │       │       │       ├──► scanner.scan(page) → FormSnapshot
    │       │       │       │       ├──► resolver.resolve(snapshot) → resolutions
    │       │       │       │       ├──► executor.fill(resolutions)
    │       │       │       │       └──► verifier.verify() → FormRunResult
    │       │       │       │
    │       │       │       ├──► intelligence.on_form_processing()
    │       │       │       ├──► intelligence.on_form_detected(snapshot) → hints
    │       │       │       │       ├──► Question extraction from page
    │       │       │       │       ├──► Question normalization
    │       │       │       │       ├──► Question classification
    │       │       │       │       └──► Generate ScannerHints + ResolverHints
    │       │       │       │
    │       │       │       ├──► Re-scan with hints (if provided)
    │       │       │       ├──► Set resolver hints
    │       │       │       │
    │       │       │       ├──► Check required_unresolved → HITL
    │       │       │       │       ├──► request_user_answer() → UserQuestion
    │       │       │       │       ├──► Telegram notification
    │       │       │       │       └──► return needs_review
    │       │       │       │
    │       │       │       ├──► Check review page / submit button
    │       │       │       │       ├──► is_review_page() → state = REVIEW
    │       │       │       │       ├──► find_submit_button() → verify "Submit Application"
    │       │       │       │       │       ├──► auto_submit + approved → click submit
    │       │       │       │       │       │       ├──► wait_for_submission_confirmation()
    │       │       │       │       │       │       │       ├──► confirmed → applied
    │       │       │       │       │       │       └──► not confirmed → UNKNOWN_SUBMISSION_STATE
    │       │       │       │       │       └──► not approved → needs_review
    │       │       │       │       │
    │       │       │       │       └──► Click Next → verify transition
    │       │       │       │
    │       │       │       └──► _record_intelligence_outcome()
    │       │       │
    │       │       └──► REVIEW → _handle_review()
    │       │               ├──► Verify final submit button
    │       │               ├──► Same submission logic as above
    │       │               └──► Return result
    │       │
    │       └──► Return ApplicationResult
    │
    ├──► Update Application status in DB
    ├──► _maybe_enqueue_external_application()
    │
    └──► Return ApplyResult
```

### 2.2 Wellfound Application (Board-Level)

```
main.py apply --board wellfound --job-url "..." --auto-submit
    │
    ▼
WellfoundBoard.apply_to_job(job)
    │
    ├──► Ensure page alive
    │
    ├──► page.goto(job.url)
    │
    ├──► Click apply CTA (APPLY_BUTTON_SELECTOR)
    │
    ├──► Step loop (max_agent_steps):
    │       │
    │       ├──► Read body_text for success markers
    │       │       ├──► "application sent" / "applied" / "thanks" → return applied
    │       │
    │       ├──► _fill_visible_inputs(page, profile, resume_exists, resume_path)
    │       │       ├──► value_map from profile (first_name, email, phone, etc.)
    │       │       ├──► Locate inputs: text, email, tel, url, textarea, select
    │       │       ├──► Match by placeholder/name/aria-label/id
    │       │       ├──► Fill empty fields
    │       │       └──► Handle file upload (resume)
    │       │
    │       ├──► _handle_choices(page)
    │       │       ├──► Check required checkboxes
    │       │       └──► Select first radio in each group
    │       │
    │       ├──► Check for submit button
    │       │       ├──► Labels: "Submit Application", "Submit", "Send Application"
    │       │       ├──► auto_submit=False → return dry_run
    │       │       └──► auto_submit=True → click → wait → return applied
    │       │
    │       └──► Advance to next step
    │               ├──► Labels: "Next", "Continue", "Review"
    │               └──► Click → wait
    │
    └──► Return ApplyResult (applied / dry_run / failed)
```

### 2.3 Wellfound DOM Pipeline (Bulk)

```
scripts/wellfound_dom_run.py --mode dry_run|review|submit
    │
    ▼
WellfoundBulkRun(mode, batch_size, min_score, per_run_limit, allow_submit)
    │
    ├──► _ensure_discovery_run() → DiscoveryRun record
    │
    ├──► For each batch of jobs:
    │       │
    │       ├──► extractor hook (browser/LLM) → JD extraction
    │       │
    │       ├──► DiscoveredJob upsert (atomic) + JobSnapshot + JobDiscoverySource
    │       │
    │       ├──► evaluate_job_fit() → decision (eligible/filtered/deferred)
    │       │       ├──► Score gate (min_score)
    │       │       └──► Search config filters
    │       │
    │       ├──► mark_ready() → queue (DISCOVERED → QUEUED)
    │       │
    │       ├──► Idempotency check:
    │       │       ├──► submit mode: AppliedJobsLogger.claim() (writes)
    │       │       └──► dry_run/review: read-only probe
    │       │
    │       ├──► LinkedIn contacts upsert (PeopleCandidateStore)
    │       │
    │       ├──► Mode handling:
    │       │       ├──► dry_run/review:
    │       │       │       ├──► claim_specific() → worker
    │       │       │       ├──► READY → AWAITING_HUMAN_REVIEW
    │       │       │       └──► Zero submissions
    │       │       │
    │       │       └──► submit:
    │       │               ├──► claim_specific() → worker
    │       │               ├──► READY → SUBMITTING
    │       │               ├──► submitter hook (browser) → result
    │       │               ├──► _verify_submission() → company/role/answers/confirmation
    │       │               │       ├──► verified → VERIFYING → SUBMITTED
    │       │               │       └──► not verified → UNKNOWN_SUBMISSION_STATE (never auto-retry)
    │       │               └──► Record in AppliedJobsLogger
    │       │
    │       └──► Update summary counts
    │
    └──► Write JSON report to data/wellfound_runs/{run_id}.json
```

### 2.4 ATS Application (External Applications)

```
External application detected (LinkedIn EXTERNAL_APPLY or direct)
    │
    ▼
apps.external_applications.detector.detect_application_provider(url)
    │
    ├──► GOOGLE_FORMS → enqueue_external_application()
    │       │
    │       └──► GoogleFormsWorker processes queue
    │               ├──► extractor.extract(form_url) → questions
    │               ├──► resolver.resolve(questions, profile) → answers
    │               └──► submitter.submit(form_url, answers) → result
    │
    ├──► GREENHOUSE / LEVER / ASHBY / WORKDAY
    │       │
    │       └──► Provider-specific handler (if implemented)
    │
    └──► NONE → No handler available
```

---

## 3. Intelligence Pipeline Flow

### 3.1 Job Intelligence (WS1)

```
DeterministicApplicationAgent._handle_job_details()
    │
    ├──► intelligence.start_application(job_id, company, role_category)
    │       └──► ApplicationIntelligenceContext
    │
    └──► intelligence.on_job_opened(ctx)
            │
            ├──► _extract_job_description(ctx) → jd_text (from page)
            │
            ├──► jd_extractor.extract(raw_text, source_url, job_id, title, company)
            │       ├──► LLM extraction (Ollama) if enabled
            │       ├──► Deterministic extraction (patterns, NER)
            │       └──► Hybrid → ExtractionResult(job_context, evidence_bundles, deterministic_facts)
            │
            ├──► job_normalizer.normalize(job_context, evidence_bundles)
            │       ├──► Schema validation
            │       ├──► Default filling
            │       └──► NormalizationResult(job_context, warnings)
            │
            ├──► ctx.job_context = normalized job_context
            │
            └──► job_classifier.classify(job_context)
                    ├──► Rule-based classification
                    ├──► LLM classification if confidence < threshold
                    └──► ClassificationResult(classification, confidence, reasoning)

Output: JobContext (title, company, location, work_mode, employment_type, seniority, job_family, experience, skills, legal, compensation, extraction_confidence, completeness, warnings)
```

### 3.2 Question Intelligence (WS1)

```
ApplicationIntelligenceEngine.on_form_detected(ctx, page)
    │
    ├──► question_extractor.extract_from_page(page, form_id, page_url)
    │       ├──► DOM scanning for form fields
    │       ├──► Question text extraction
    │       ├──► Option extraction (select, radio, checkbox)
    │       ├──► Required detection
    │       └──► ExtractionResult(question_set, warnings)
    │
    ├──► question_normalizer.normalize(question_set)
    │       ├──► Canonicalization
    │       ├──► Deduplication
    │       └──► NormalizationResult(question_set)
    │
    ├──► question_classifier.classify(question_set)
    │       ├──► ALIASES matching (deterministic)
    │       ├──► Keyword fallback
    │       ├──► LLM classification if confidence < 0.6
    │       └──► ClassificationResult(question_set with categories, subcategories, profile_keys, criticality)
    │
    ├──► ctx.question_set = classified question_set
    │
    └──► _generate_form_hints(question_set) → {knockout_questions, required_questions, profile_mappings, criticality_map}
```

### 3.3 Candidate Intelligence (WS2)

```
CandidateIntelligenceOrchestrator.generate_answer(question, job_context)
    │
    ├──► EvidenceRetriever.retrieve(question, candidate_profile)
    │       ├──► Profile fact lookup
    │       ├──► Calculated fields (experience years, skill years)
    │       ├──► Work authorization records
    │       └──► EvidenceBundle(facts, confidence)
    │
    ├──► AnswerStrategy selection:
    │       ├──► DIRECT_RETRIEVAL (profile fact exists)
    │       ├──► CALCULATED (computable from profile)
    │       ├──► APPROVED_REUSE (memory match)
    │       ├──► TEMPLATE_GENERATION (preferences + options)
    │       ├──► LLM_GENERATION (high-relevance evidence)
    │       └──► HUMAN_REVIEW (high-risk, insufficient evidence)
    │
    ├──► AnswerOrchestrator.generate(strategy, question, evidence, job_context)
    │       ├──► DirectRetrievalStrategy
    │       ├──► CalculatedStrategy
    │       ├──► TemplateGenerationStrategy
    │       ├──► LLMGenerationStrategy (Ollama)
    │       └──► HumanReviewStrategy
    │
    ├──► AnswerValidator.validate(answer, question, evidence)
    │       ├──► Evidence support check
    │       ├──► Option validation
    │       ├──► Length limits
    │       ├──► Cross-field consistency
    │       └──► ValidationResult(status, errors, warnings)
    │
    └──► ValidatedAnswer(answer_text, answer_value, selected_options, strategy, evidence_ids, confidence, validation_status, requires_human_review, review_reason)
```

---

## 4. Form Engine Flow

### 4.1 DynamicFormRunner

```
FormEngine.process(page, scanner_hints, resolver_hints, scope)
    │
    ├──► runner.run(page, scope)
    │       │
    │       ├──► Pass 1: scanner.scan(page) → FormSnapshot
    │       │       ├──► If scanner_hints: apply expected categories, control kinds
    │       │       └──► Fields: FormField(field_id, question, kind, required, options, selector, ...)
    │       │
    │       ├──► For each pass (max_passes):
    │       │       │
    │       │       ├──► resolver.resolve(snapshot, resolver_hints)
    │       │       │       ├──► Priority 1: Resolver hints (intelligence answers)
    │       │       │       ├──► Priority 2: Country resolver
    │       │       │       ├──► Priority 3: Legacy deterministic resolver
    │       │       │       ├──► Priority 4: Verified cache
    │       │       │       └──► Priority 5: LLM fallback (required only)
    │       │       │
    │       │       ├──► executor.fill(resolutions)
    │       │       │       ├──► Fill text, select, radio, checkbox, file
    │       │       │       └──► Handle phone groups, date pickers
    │       │       │
    │       │       ├──► verifier.verify_fill(snapshot)
    │       │       │       ├──► Check filled values match expected
    │       │       │       └──► Track verification failures
    │       │       │
    │       │       └──► If all required filled OR max_passes → break
    │       │
    │       └──► FormRunResult(snapshot, passes, filled, unresolved, stopped_reason)
    │
    ├──► group_phone_fields(fields) → PhoneGroup
    │
    └──► EngineResult(result, phone_group)
```

---

## 5. Submission Safety Flow

```
_handle_review() / _handle_form() submit detection
    │
    ├──► find_submit_button(page)
    │
    ├──► Verify "Submit Application" text (strict matching)
    │
    ├──► Check auto_submit flag
    │
    ├──► Check approval: approval_ledger.is_approved(job_id)
    │
    ├──► Check JOBAGENT_ALLOW_SUBMIT=1 env var
    │
    ├──► --dry-run flag overrides --auto-submit
    │
    ├──► If ALL conditions met:
    │       ├──► Click submit button
    │       ├──► wait_for_submission_confirmation(page, timeout=10s)
    │       │       ├──► Success markers: "Application submitted", "Thank you", confirmation number
    │       │       └──► Failure: timeout, error page, no confirmation
    │       │
    │       ├──► If confirmed → state = SUBMITTED → return applied
    │       │
    │       └──► If NOT confirmed → mark UNKNOWN_SUBMISSION_STATE
    │               ├──► idempotency.mark_unknown(job_id, url)
    │               ├──► NEVER auto-retry UNKNOWN
    │               └──► Return unknown
    │
    └──► If ANY condition fails → return needs_review
```

---

## 6. Human-in-the-Loop (HITL) Flow

```
Unresolved required field detected
    │
    ▼
request_user_answer(application_id, question_token, question_text, answer_type, options)
    │
    ├──► Create UserQuestion record (status=PENDING)
    │
    ├──► Generate question_token (Q-XXXXXX)
    │
    ├──► If send_hitl_notifications:
    │       └──► _send_telegram_hitl_question(pending_question_id, application_id)
    │
    ├──► Return needs_review with instructions
    │
    ▼
Operator replies via Telegram: "Q-XXXXXX Yes"
    │
    ▼
Telegram webhook → apps.notifications.webhook
    │
    ├──► Parse question_token and answer
    │
    ├──► Update UserQuestion (status=ANSWERED, answer=...)
    │
    ├──► Resume application (via queue or direct)
    │
    └──► Application agent continues with provided answer
```

---

## 7. Failure Handling Flow

```
Any exception in agent.run()
    │
    ├──► Network errors (ERR_INTERNET_DISCONNECTED, etc.)
    │       └──► Return failed with CODE=NETWORK_UNAVAILABLE
    │
    ├──► State detection failure
    │       └──► Return failed
    │
    ├──► Application-method detection failure
    │       └──► Return failed
    │
    ├──► Easy Apply click failure
    │       └──► Return failed
    │
    ├──► FormEngine RemoteOnlyRejection
    │       └──► Return rejected_non_remote
    │
    ├──► FormEngine exception
    │       ├──► Log traceback
    │       └──► Return failed
    │
    ├──► HITL timeout (no Telegram response)
    │       └──► Stays in needs_review until answered
    │
    ├──► Submission UNKNOWN state
    │       ├──► idempotency.mark_unknown()
    │       ├──► NEVER auto-retry
    │       └──► Requires manual investigation
    │
    └──► All failures → _record_intelligence_outcome() → audit trail
```

---

## 8. Data Persistence Points

| Event | Persisted To | Model/Table |
|-------|--------------|-------------|
| Job discovered | Django ORM | `DiscoveredJob`, `JobSnapshot`, `JobDiscoverySource` |
| Application created | Django ORM | `Application` |
| Form question observed | Django ORM | `ApplicationQuestion` |
| HITL question created | Django ORM | `UserQuestion` |
| HITL answer received | Django ORM | `UserQuestion` (updated) |
| Application outcome | Django ORM | `Application` (status, metadata_json) |
| Applied job tracking | SQLite | `applied_jobs_tracking` (AppliedJobsLogger) |
| Wellfound pipeline run | JSON file | `data/wellfound_runs/{run_id}.json` |
| Knowledge graph | Markdown | `docs/knowledge_graph/generated/` |
| Form patterns | JSON | `data/form_patterns.json` |
| Pending questions | JSONL | `data/pending_questions.jsonl` |
| Review approvals | JSONL | `data/review_approvals.jsonl` |

---

## 9. Concurrency & Isolation

### 9.1 Database Transactions

- Django ORM: Short transactions around model updates
- WellfoundBulkRun: `transaction.atomic()` for upserts
- AppliedJobsLogger: SQLite with explicit locking

### 9.2 Browser Sessions

- **Discovery profile**: `data/browser_profile_discovery/` - read-only, shared
- **Application profile**: `data/browser_profile_chrome/` - authenticated, isolated
- **Indeed CDP profile**: `data/browser_profile_indeed_cdp/` - authorized only

### 9.3 Rate Limiting

- `SourceRateLimiter` per board (token bucket)
- LinkedIn-specific protection (checkpoint detection)
- Circuit breakers in `apps.pacing`

### 9.4 Idempotency

- `AppliedJobsLogger.claim()` - canonical URL + external ID
- `DiscoveredJob` status terminal states prevent reprocessing
- `UNKNOWN_SUBMISSION_STATE` blocks re-submission

---

## 10. Configuration Flow

```
config/automation.yaml
    │
    ├──► apps.pacing.config.get_automation_config()
    │       ├──► providers.linkedin.* (rate limits, protection)
    │       ├──► providers.wellfound.* (autonomousSubmissionAllowed)
    │       ├──► providers.indeed.* (not used - fail-closed)
    │       └──► global pacing, retry, circuit breaker settings
    │
config/profile.json → Candidate profile (PII)
config/facts.json → Candidate facts (derived)
config/knowledge.json → Knowledge base (questions, answers)
config/ats_config.json → ATS provider config
config/discovery.yaml → Discovery keywords, filters
config/leadgen.yaml → Leadgen config
```

---

## 11. Observability Points

| Component | Logs | Metrics | Events |
|-----------|------|---------|--------|
| Application Agent | Structured logs per step | Step duration, status | State transitions |
| Form Engine | Scan/resolve/fill/verify | Pass count, fill rate | Field verification |
| Intelligence | Extraction/classification | LLM calls, confidence | Answer generation |
| Wellfound DOM | Pipeline stages | Score, eligibility | Submission verification |
| LinkedIn Board | Discovery/apply | Rate limit hits | Protection events |
| Pacing | Backoff, circuit state | Request rate | Breaker trips |
| HITL | Question/answer | Response time | Notification delivery |

---

## 12. Validation

All flows traced from actual source code:
- `apps/applications/application.py` (73KB) - main agent
- `apps/jobboards/boards/linkedin_board.py` - LinkedIn flow
- `apps/jobboards/boards/wellfound.py` - Wellfound board flow
- `apps/wellfound_dom/orchestrator.py` - Wellfound DOM pipeline
- `apps/jobboards/boards/indeed.py` - Indeed flow
- `apps/forms/engine.py` + `apps/forms/dynamic.py` - Form engine
- `apps/applications/intelligence/integration.py` - Intelligence integration
- `apps/candidate_intelligence/orchestrator.py` - Candidate intelligence

**Status**: Current execution flows documented. Ready for Wave 1 architecture definition.
