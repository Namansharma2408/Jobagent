# Current System Audit — JobAgent Application Intelligence

**Date:** 2026-11-02
**Purpose:** Document the existing architecture, execution flow, reusable components, and critical issues before implementing the new Application Intelligence Engine.

---

## 1. Existing Architecture Overview

### 1.1 High-Level Data Flow

```
JOB DISCOVERY (main.py / supervisor.py)
    ↓
BOARD-SPECIFIC SEARCH (apps/jobboards/boards/*.py)
    ↓
JOB CARD EXTRACTION (apps/jobboards/search.py)
    ↓
OPTIONAL DETAIL ENRICHMENT (extract_job_detail)
    ↓
QUEUE CLAIM & APPLICATION RECORD CREATION (apps/applications/models.py)
    ↓
APPLICATION AGENT (apps/applications/application.py)
    ↓
    ├── JOB DETAILS STATE → detect application method
    ├── EASY APPLY DIALOG → click_easy_apply
    ├── APPLICATION FORM STATE → FormEngine.process()
    │       ↓
    │   FormScanner.scan_page() → FormSnapshot (bulk DOM extraction)
    │       ↓
    │   DynamicFormRunner.run() → field resolution loop
    │       ↓
    │   FormResolver.deterministic_answer() / OllamaQuestionResolver.resolve()
    │       ↓
    │   FormExecutor.fill_field()
    │       ↓
    │   FormValidator.validate()
    ├── REVIEW STATE → find_review_button / find_submit_button
    └── SUBMITTED STATE → _submission_confirmed()
    ↓
RESULT RECORDING & STATUS UPDATE
```

### 1.2 Key Entry Points

| Entry Point | Purpose |
|-------------|---------|
| `main.py` | Primary runner: boards, career pages, `--discover-only`, outreach, auth, Wellfound DOM |
| `supervisor.py` | 5-hour continuous loop that shells out to `main.py` |
| `manage.py` | Django entry point; every `apps/*/management/commands/` command |
| `scripts/` | One-off tooling, dataset builders, live Wellfound runners |

---

## 2. Actual Execution Path (Traced)

### 2.1 Job Discovery → Job Detail Extraction

**File:** `apps/jobboards/search.py`

1. `stream_jobs()` builds search URL with filters (keywords, location, job_types, workplace_types, etc.)
2. `_goto_search()` navigates to search page, waits for results
3. `_extract_job_cards()` or `_extract_job_links()` extracts job cards from DOM
4. `_parse_search_link()` or `_card_to_job()` creates `JobCard` dataclass with:
   - `job_id`, `title`, `company`, `url`, `location`, `salary_text`, `search_keyword`
   - `list_easy_apply`, `posted_text`, `remote`, `remote_region`
5. **Optional enrichment** via `enrich_job_card()` → `extract_job_detail()`:
   - Opens job detail URL
   - Tries `JOB_DETAIL_SELECTORS` for description
   - Falls back to `_extract_description_by_heading()` (JS evaluate for "About the job" heading)
   - Extracts `posted_text`, `applicants_text` from body
   - Recovers `company`, `location` from header via `header_meta_from_detail()`
   - Returns enriched `JobCard` with `job_description`, `enriched=True`

**Key observation:** Job description extraction is opportunistic and selector-dependent. The description may include sidebar/chrome text. No structured parsing of responsibilities, qualifications, skills, etc.

### 2.2 Application Flow

**File:** `apps/applications/application.py` → `DeterministicApplicationAgent`

1. `run(job)` navigates to `job.url`
2. State machine loop (`max_steps=20`):
   - `_update_state()` detects: `JOB_DETAILS`, `APPLICATION_FORM`, `REVIEW`, `SUBMITTED`, `SECURITY_CHALLENGE`
   - `JOB_DETAILS`: `_handle_job_details()` → `detect_application_method()` → clicks Easy Apply
   - `APPLICATION_FORM`: `_handle_form()` → `FormEngine.process()`
   - `REVIEW`: `_handle_review()` → clicks Review/Submit, verifies confirmation
   - `SUBMITTED`: returns `applied`

### 2.3 Form Processing

**File:** `apps/forms/engine.py` → `FormEngine` → `DynamicFormRunner`

1. `FormEngine.process(page)` calls `DynamicFormRunner.run(page)`
2. `DynamicFormRunner` orchestrates:
   - `FormScanner.scan(page)` → `FormSnapshot`
   - Resolution loop (up to `max_passes=5`):
     - For each unresolved required field:
       - `FormResolver.resolve_field()` → tries deterministic → knowledge → Ollama
       - `FormExecutor.fill_field()` → fills via Playwright
       - Re-scan to verify
   - Returns `FormRunResult` with `snapshot`, `filled`, `unresolved`, `stopped_reason`

### 2.4 Form Scanning

**File:** `apps/forms/scanner.py`

**Bulk extraction (primary path):**
- `_bulk_extract(page)` runs `BULK_EXTRACT_JS` in browser → returns raw metadata for all controls
- `_fields_from_bulk_metadata()` converts to `FormField` objects:
  - Groups radio buttons by `radio_group_key`
  - Computes `field_id` (SHA1 of kind + canonical question + stable name + group)
  - Determines `kind` from role/input_type/tag
  - Extracts `question` from aria-label, aria-labelledby, label[for], fieldset legend, ancestor label, group, placeholder, name
  - Determines `required` from HTML attributes, asterisk in tight container, "required" in context
  - Extracts `options` for SELECT
  - Builds `LocatorSpec` for stable re-location

**Legacy path:** `_legacy_scan_page()` — per-field locator iteration (used when `page.evaluate` unavailable)

**Stabilization:** `FormScanner.scan()` uses lightweight signature polling to detect DOM stability.

### 2.5 Question Resolution

**File:** `apps/forms/resolver.py` → `deterministic_answer()` → `knowledge_answer()` → `OllamaQuestionResolver.resolve()`

**Deterministic resolver (`_deterministic_inner`):**
- Normalizes question + context text
- Matches against `ALIASES` dictionary (115+ canonical keys with phrase tuples)
- Returns profile value for matched key
- Special handling: phone normalization, experience years, notice period, work authorization, sponsorship, skill-specific years
- Container-text bleed guard: rejects questions >150 chars without `?`
- Middle-name guard: rejects questions containing "middle"

**Knowledge resolver:** `knowledge_answer()` queries `KnowledgeStore` for canonical facts

**Ollama resolver (`apps/knowledge/resolution/ollama.py`):**
- Builds JSON prompt with question, field_kind, options, minimal profile, company, role, job_description, form_context
- Calls Ollama `/api/chat` with `format: "json"`, `temperature: 0`
- Parses response: `{answer, confidence, reason}`
- Snaps SELECT/RADIO/COMBOBOX answers to available options
- Validates via `FormValidator`

### 2.6 Job Classification / Context (Existing)

**Wellfound DOM pipeline** (`apps/wellfound_dom/job_context.py`):
- `JobContext` dataclass with structured fields: title, company, description, requirements, experience_requirements, work_arrangement, location, sponsorship, employment_type, compensation
- `split_jd_and_company()` separates JD from company chrome using heading regexes
- `build_job_context()` assembles with completeness/confidence
- `check_context_quality()` validates: rejects startup-card fragments, recommendation text, repeated company names, duplicated blocks, truncated sentences, UI-text ratio, title/content mismatch

**LinkedIn Board** (`apps/jobboards/boards/linkedin_board.py`):
- Creates `Application` DB record with `job_description` from enriched `JobCard`
- No structured job context extraction for LinkedIn

---

## 3. Existing Reusable Components

| Component | Location | Reusable? | Notes |
|-----------|----------|-----------|-------|
| Playwright browser management | `apps/browser/manager.py` | ✅ Yes | Fixed persistent profile, account verification, manual plain-Chrome sign-in |
| Browser state detection | `apps/browser/detector.py` | ✅ Yes | Security challenge, submitted, review detection |
| Form scanner (bulk extraction) | `apps/forms/scanner.py` | ✅ Yes | Single evaluate() call, rich metadata, radio grouping |
| Form field models | `apps/forms/models.py` | ✅ Yes | `FormField`, `FormSnapshot`, `FormOption`, `FieldKind` |
| Form normalizer | `apps/forms/normalizer.py` | ✅ Yes | `canonicalize()`, `clean_text()`, `normalize()` |
| Form validator | `apps/forms/validator.py` | ✅ Yes | Per-kind validation |
| Form executor | `apps/forms/executor.py` | ✅ Yes | Fills fields via Playwright |
| Deterministic resolver | `apps/forms/resolver.py` | ✅ Yes | 115+ alias groups, profile-first, special handlers |
| Ollama client | `apps/knowledge/resolution/ollama.py` | ✅ Yes | JSON format, temperature=0, option snapping, validation |
| Knowledge store | `apps/knowledge/store.py` | ✅ Yes | Canonical facts, provenance |
| Application models | `apps/applications/models.py` | ✅ Yes | `Application`, `ApplicationQuestion`, `UserQuestion` |
| Application intelligence | `apps/applications/intelligence/` | ⚠️ Partial | Pattern matching, workflow tracking — not job/question intelligence |
| Pacing & retry | `apps/pacing/` | ✅ Yes | Token bucket, circuit breaker, backoff |
| Rate limiting | `apps/jobboards/rate_limit.py` | ✅ Yes | Per-source limiter with 429 handling |
| Remote eligibility | `apps/jobboards/remote_filter.py` | ✅ Yes | Country authorization, region extraction |
| ATS adapters | `apps/jobboards/boards/ats.py` | ✅ Yes | Greenhouse, Lever, Ashby, Workday base classes |
| Wellfound job context | `apps/wellfound_dom/job_context.py` | ✅ Yes | Structured JD extraction, quality gates |

---

## 4. Existing Duplicated Responsibilities

| Responsibility | Locations | Issue |
|----------------|-----------|-------|
| Job description extraction | `search.py:extract_job_detail()`, `wellfound_dom/job_context.py`, `wellfound_dom/pipeline.py` | Different selectors, no shared structured schema |
| Question normalization | `scanner.py:_question_from_meta()`, `resolver.py:normalize()`, `normalizer.py:canonicalize()` | Similar but not identical |
| Question classification | `resolver.py:ALIASES` (deterministic), `knowledge/resolution/ollama.py` (LLM) | No unified ontology; LLM sees raw question only |
| Location parsing | `remote_filter.py:extract_remote_region()`, `search.py` inline | Inconsistent |
| Experience parsing | `resolver.py` inline regex, `wellfound_dom/job_context.py` not implemented | No shared logic |
| Skill extraction | Nowhere (only alias matching) | Missing |

---

## 5. Existing Extraction Capabilities

| Capability | Status | Location |
|------------|--------|----------|
| Job title | ✅ Extracted | `search.py:_split_doubled_card_text()`, `_card_to_job()` |
| Company | ✅ Extracted | `search.py:_card_to_job()`, `header_meta_from_detail()` |
| Job URL | ✅ Extracted | `search.py:_direct_job_url()` |
| Job description | ⚠️ Partial | `search.py:extract_job_detail()` — raw text, mixed with chrome |
| Location | ⚠️ Partial | `search.py` card + detail header; `remote_filter.py` |
| Salary | ✅ Extracted | `search.py:parse_salary()` |
| Remote/hybrid/onsite | ⚠️ Partial | `remote_filter.py:extract_remote_region()` — keyword-based |
| Easy Apply detection | ✅ Extracted | `search.py` card footer, `easy_apply.py` dialog detection |
| Form fields | ✅ Extracted | `scanner.py` bulk extraction — comprehensive metadata |
| Field options | ✅ Extracted | `scanner.py` SELECT/RADIO options |
| Field required | ✅ Extracted | `scanner.py` HTML attrs + asterisk + context |
| Field type/kind | ✅ Extracted | `scanner.py:_kind_from_meta()` |

**Missing:** Structured JD parsing (responsibilities, qualifications, skills, experience, education, sponsorship, visa, compensation details, benefits)

---

## 6. Existing Question Classification Capabilities

| Capability | Status | Location |
|------------|--------|----------|
| Deterministic alias matching | ✅ 115+ keys | `resolver.py:ALIASES` |
| Profile-first resolution | ✅ | `resolver.py:_profile_value()` → DB → profile dict |
| Special handlers | ✅ | phone, experience_years, notice_period, auth, sponsorship, skills |
| Knowledge store lookup | ✅ | `knowledge/store.py` |
| Ollama fallback | ✅ | `knowledge/resolution/ollama.py` |
| Option snapping | ✅ | `ollama.py:_snap_to_option()` |
| Validation | ✅ | `validator.py` |

**Critical Gaps:**
- No semantic question ontology (categories/subcategories)
- No canonical question IDs across applications
- No job-context-aware classification
- No distinction between DOM-required and semantic importance
- No risk/evidence metadata
- No ambiguity detection
- Visa/sponsorship/citizenship/residency conflated in aliases
- Location questions (candidate vs job) not distinguished
- LLM prompt includes job_description but no structured job context
- Field-kind compatibility scoring (40) causes weak matches

---

## 7. Existing Ollama Implementation

**File:** `apps/knowledge/resolution/ollama.py` → `OllamaQuestionResolver`

**Configuration:**
- Model: `qwen3.5:9b` (default), configurable via constructor
- Base URL: `http://127.0.0.1:11434`
- Timeout: 120s (configurable, max 300s)
- Temperature: 0
- Format: JSON
- Enabled: `OLLAMA_ENABLED` env var (default true)

**Prompt Structure:**
- System prompt: role-specific (SELECT/RADIO vs open-ended)
- User prompt: JSON with question, field_kind, required, options, minimal_profile, company, role, job_description (5000 chars), form_context (2500 chars)
- Response schema: `{answer, confidence, reason}`

**Strengths:**
- Structured output via `format: "json"`
- Temperature 0 for determinism
- Option snapping for SELECT/RADIO/COMBOBOX
- Validation via `FormValidator`
- Error handling with `OllamaDecision` wrapper

**Weaknesses:**
- Single prompt for all question types
- Job description passed as raw text (5000 chars) — no structured context
- No job classification step
- No question ontology awareness
- No caching of classifications
- HTTP 500 errors observed in logs (no retry/fallback logic in resolver)
- No prompt versioning

---

## 8. Current Integration Points

| Integration Point | Description |
|-------------------|-------------|
| `DeterministicApplicationAgent` → `FormEngine` | Agent creates FormEngine with profile, knowledge_path, ollama_model |
| `FormEngine` → `DynamicFormRunner` → `FormScanner` | Scanner called per form step |
| `DynamicFormRunner` → `FormResolver` | Resolver called per unresolved field |
| `FormResolver` → `deterministic_answer()` → `knowledge_answer()` → `OllamaQuestionResolver` | Fallback chain |
| `ApplicationIntelligence` (apps/applications/intelligence/) | Tracks workflow state, pattern matching — **not** job/question intelligence |
| `Application` model | Stores job_description, status, metadata_json |
| `ApplicationQuestion` model | Stores per-field resolution (canonical_key, answer, source, confidence) |

---

## 9. Critical Architectural Issues

### 9.1 Job Context Lost Downstream
- Job description extracted at discovery time (`JobCard.job_description`)
- Passed to `Application` model as raw text
- Passed to Ollama as raw text (5000 char truncation)
- **No structured JobContext available during form resolution**
- Form resolver sees only: raw question, field_kind, options, raw job_description

### 9.2 Weak Question Matching
- Deterministic resolver uses alias matching on normalized question+context
- Field-kind compatibility gives score 40 for weak matches
- Container text bleed (job description prose in field context) causes false matches (e.g., "GPA" in JD → cgpa)
- Middle-name guard exists but other false positives persist

### 9.3 Location Questions Not Consistently Resolved
- `ALIASES` has `city`, `state`, `country`, `postal_code` for candidate location
- Job location questions (office location, remote availability) not distinguished
- `remote_work` alias conflates remote/hybrid/onsite preferences

### 9.4 Visa/Sponsorship Not Reliably Distinguished
- `work_authorization`, `sponsorship_required`, `citizenship` exist but:
- Questions like "Are you legally authorized to work in the US?" vs "Will you require visa sponsorship?" vs "What is your citizenship?" map to different keys but LLM sees no ontology
- No semantic understanding of current vs future sponsorship

### 9.5 Important Questions Skipped (DOM required=False)
- Sponsorship, work authorization, relocation, notice period often have `required=false` in DOM
- Resolver only processes required fields in deterministic pass
- Ollama fallback only triggered for unresolved required fields
- **Semantic importance ≠ DOM required**

### 9.6 LLM Reliability
- Ollama HTTP 500 errors observed
- No retry with backoff in resolver
- No fallback to raw job_description when Ollama fails
- No caching → repeated identical questions re-classified

### 9.7 Discovery Surfaces Unrelated Jobs
- Keyword-based search with broad matching
- No job quality/relevance classification at discovery time
- Test jobs, placeholder postings not filtered

### 9.8 Scanner Fallback Events
- `SCANNER_DIALOG_BLIND_FALLBACK` logged when dialog scope yields zero controls
- Document-scope fallback includes job-page controls as form fields
- Resume-selection radio controls misclassified as generic radio questions

### 9.9 Submission Observability
- `_submission_confirmed()` checks for success terms in dialog/body
- Some confirmations contain no supporting evidence
- `UNKNOWN_SUBMISSION_STATE` possible but not systematically handled

---

## 10. Files That Should Be Replaced / Extended

### 10.1 Replace (New Implementation)

| File | Reason |
|------|--------|
| `apps/forms/resolver.py` (alias matching logic) | Replace with ontology-driven classification + evidence-based resolution |
| `apps/knowledge/resolution/ollama.py` (prompt/response) | Replace with three separate operations: job extraction, job classification, question classification |

### 10.2 Extend (Keep, Add New Modules)

| File | Extension |
|------|-----------|
| `apps/forms/scanner.py` | Add question context preservation, section detection, multi-step awareness |
| `apps/forms/models.py` | Add `QuestionClassification`, `JobContext` schemas |
| `apps/applications/application.py` | Integrate job intelligence before form processing |
| `apps/applications/models.py` | Add `JobContext`, `ApplicationIntelligenceReport` fields |

### 10.3 Keep Untouched

| File | Reason |
|------|--------|
| `apps/browser/*` | Working browser management |
| `apps/forms/engine.py`, `dynamic.py`, `executor.py`, `validator.py` | Working form execution pipeline |
| `apps/jobboards/boards/*` | Working board integrations |
| `apps/pacing/*` | Working pacing/retry |
| `apps/knowledge/store.py`, `facts/*` | Working knowledge persistence |
| `apps/applications/intelligence/integration.py` | Workflow tracking (different concern) |

---

## 11. Migration Strategy

### Phase 1: Job Intelligence (New Modules)
1. Create `apps/application_intelligence/context/` with:
   - `schemas.py` — `JobContext`, `CompanyInfo`, `LocationInfo`, `ExperienceRequirements`, `TechnicalRequirements`, `EducationRequirements`, `LegalEligibility`, `Compensation`
   - `evidence.py` — `ExtractedFact` with source, span, confidence, method
   - `parser.py` — Deterministic extractors (title, company, URL, location, salary, remote)
   - `jd_extractor.py` — Orchestrates deterministic + Ollama extraction
   - `job_normalizer.py` — Normalizes to schema, separates explicit/inferred
   - `job_classifier.py` — Classifies job family, seniority, domain, work arrangement, quality
   - `prompts/extract_job_context.md` — Ollama prompt for JD extraction
   - `prompts/classify_job.md` — Ollama prompt for job classification

### Phase 2: Question Intelligence (New Modules)
2. Create `apps/application_intelligence/questions/` with:
   - `schemas.py` — `ApplicationQuestion`, `QuestionClassification`, `AnswerType`, `RiskLevel`, `QuestionCategory`, `QuestionSubcategory`
   - `ontology.py` — Canonical question registry with aliases, categories, evidence requirements
   - `scanner.py` — Enhanced form scanner (preserves section, step, full context)
   - `extractor.py` — Extracts questions with complete metadata
   - `normalizer.py` — Canonicalizes questions to ontology IDs
   - `classifier.py` — Ollama-based semantic classification with job context
   - `prompts/classify_question.md` — Ollama prompt for question classification

### Phase 3: Integration
3. Modify `apps/applications/application.py`:
   - In `_handle_job_details()`: extract job description → build `JobContext` → classify job
   - In `_handle_form()`: scan form → extract/classify questions → attach `JobContext`
   - Persist intelligence to `Application` model (new JSON fields)
   - Generate intelligence report

### Phase 4: Validation
4. Run end-to-end with real jobs (dry-run mode)
5. Verify extraction, classification, persistence
6. Fix regressions

---

## 12. Configuration Requirements

Add to `config/automation.yaml`:
```yaml
application_intelligence:
  ollama:
    job_extraction_model: "qwen3.5:9b"
    job_classification_model: "qwen3.5:9b"
    question_classification_model: "qwen3.5:9b"
    base_url: "http://127.0.0.1:11434"
    timeout: 120
    temperature: 0
    max_retries: 2
  caching:
    job_context_ttl_hours: 168
    question_classification_ttl_hours: 168
  extraction:
    max_job_description_chars: 15000
    min_jd_length_for_llm: 200
  classification:
    min_confidence_threshold: 0.6
    require_job_context: true
```

---

## 13. Database Schema Extensions

### `Application` model additions:
```python
job_context_json = models.TextField(null=True, blank=True)  # JobContext schema
job_classification_json = models.TextField(null=True, blank=True)  # JobClassification schema
intelligence_report_json = models.TextField(null=True, blank=True)  # IntelligenceReport schema
intelligence_version = models.CharField(max_length=20, default="1.0")
```

### `ApplicationQuestion` model additions:
```python
question_classification_json = models.TextField(null=True, blank=True)  # QuestionClassification schema
canonical_question_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
semantic_category = models.CharField(max_length=50, null=True, blank=True, db_index=True)
semantic_subcategory = models.CharField(max_length=50, null=True, blank=True)
risk_level = models.CharField(max_length=20, null=True, blank=True)
evidence_required = models.TextField(null=True, blank=True)
requires_human_review = models.BooleanField(default=False)
```

---

## 14. Summary

The existing system has a **working form automation pipeline** with solid browser management, form scanning, deterministic resolution, and Ollama fallback. However, it lacks:

1. **Structured job understanding** — job description is raw text, not parsed into requirements/skills/location/eligibility
2. **Semantic question ontology** — questions matched by aliases only, no categories/subcategories/canonical IDs
3. **Job-context-aware classification** — Ollama sees raw JD but no structured context
4. **Semantic importance vs DOM required** — critical questions (sponsorship, relocation) skipped when not DOM-required
5. **Evidence traceability** — no source tracking for extracted/classified values
6. **Visa/sponsorship/citizenship distinction** — conflated in aliases
7. **Candidate vs job location distinction** — not modeled
8. **Caching** — repeated LLM calls for identical questions
9. **Quality gates** — test jobs, thin JDs not filtered at discovery

The new Application Intelligence Engine must add these capabilities **without breaking** the existing form execution pipeline.
