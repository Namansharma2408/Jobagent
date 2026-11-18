# Phase 2A Baseline Audit — Candidate Intelligence & Answer Generation Subsystem

**Date:** 2026-11-03
**Branch:** `feature/candidate-intelligence-answer-engine`
**Commit:** Current working tree

---

## 1. Repository State

### 1.1 Git Status
- **Branch:** `feature/candidate-intelligence-answer-engine`
- **Working tree:** Modified files in `apps/candidate_intelligence/`, `apps/application_intelligence/`, `config/`, `docs/knowledge_graph/generated/`
- **New directories:** `apps/candidate_intelligence/`, `apps/application_intelligence/resume/`

### 1.2 Key Components Inspected

| Component | Location | Status |
|-----------|----------|--------|
| Profile Schemas | `apps/candidate_intelligence/profile/schemas.py` | ✅ Complete |
| Profile Loader | `apps/candidate_intelligence/profile/loader.py` | ✅ Complete |
| Evidence Schemas | `apps/candidate_intelligence/evidence/schemas.py` | ✅ Complete |
| Experience Calculator | `apps/candidate_intelligence/experience/calculator.py` | ✅ Complete |
| Evidence Retriever | `apps/candidate_intelligence/retrieval/retriever.py` | ✅ Complete |
| Answer Orchestrator | `apps/candidate_intelligence/answering/orchestrator.py` | ✅ Complete |
| Answer Validator | `apps/candidate_intelligence/validation/validator.py` | ✅ Complete |
| Approved Answer Memory | `apps/candidate_intelligence/memory/approved_answers.py` | ✅ Complete |
| WS1 Adapters | `apps/candidate_intelligence/adapters/ws1_adapters.py` | ✅ Complete (with fixtures) |
| Resume Parser | `apps/application_intelligence/resume/parser.py` | ✅ Complete |
| Job-Resume Matcher | `apps/application_intelligence/resume/job_matcher.py` | ✅ Complete |
| Evidence Selector | `apps/application_intelligence/resume/evidence_selector.py` | ✅ Complete |
| Resume Tailor | `apps/application_intelligence/resume/tailor.py` | ✅ Complete |
| Resume Renderer | `apps/application_intelligence/resume/renderer.py` | ✅ Complete |
| Main Orchestrator | `apps/candidate_intelligence/orchestrator.py` | ✅ Complete |
| Test Command | `apps/candidate_intelligence/management/commands/test_candidate_intelligence.py` | ✅ Complete |

---

## 2. Candidate Data Sources

### 2.1 Config Files

| File | Size | Last Modified | Purpose |
|------|------|---------------|---------|
| `config/profile.json` | ~10 KB | 2026-11-03 | Master profile with all candidate data |
| `config/facts.json` | ~60 KB | 2026-09-12 | Atomic facts with provenance |
| `config/knowledge.json` | ~85 KB | 2026-10-31 | Question-answer memory with aliases |

### 2.2 Data Conflicts Identified (from loader._detect_conflicts)

1. **currently_employed**: `profile.json` = `true` (Ecera Systems since Jul 2026), `knowledge.json` = `"No"` (stale)
2. **experience_years vs Python years**: Profile says 1 year total, Python = 2 years (includes academic/project)
3. **current_role_start**: Present in profile ("July 2026"), missing from knowledge base (`"None"`)
4. **CGPA**: profile.json = 7.46, facts.json = 7.46, but task mentions "previously supplied updated candidate information: 7.71/10" — needs verification

---

## 3. Profile Schema Analysis

### 3.1 Current Separation (Good)
- **CandidateProfile** — structured master profile
- **EvidenceRecord** — atomic evidence with provenance
- **ApprovedAnswer** — question memory (separate from profile)
- **Facts DB** — `config/facts.json` with detailed provenance

### 3.2 Issues Found

| Issue | Severity | Location |
|-------|----------|----------|
| **Credentials in profile.json** | CRITICAL | `config/profile.json:265-268` contains `generated_credentials.password` |
| **Passphrase in knowledge.json** | CRITICAL | `config/knowledge.json:545-562` stores `passphrase: "Bhilai#Sharma2408"` |
| **Portfolio URL conflict** | HIGH | `profile.json:31` = `""`, `knowledge.json:679-680` = `"https://namansharma2408.github.io/my-portfolio/"` |
| **Two ZIP codes for different locations** | HIGH | `zipcode: "490001"` (Bhilai), `pin_code: "136118"` (Kurukshetra) — both in profile |
| **Current address = Permanent address** | HIGH | `knowledge.json:420-421` current_address_full = permanent address |
| **Global work_authorized=true** | HIGH | Used for all countries, not country-specific |
| **Sponsorship_required=false globally** | HIGH | Applied to all countries, not just India |
| **Salary = 0.0 placeholder** | HIGH | `current_ctc: "0.0"`, `expected_ctc: "0.0"` — should be null/unknown |
| **Experience calculation: 0.42 years** | HIGH | `total_experience_years: 0.42` but profile says 1 year — internship not counted as professional? |
| **Currently employed conflict** | HIGH | Profile = true, Knowledge base = "No" |
| **Employment type classification** | MEDIUM | Ecera Systems = FULL_TIME but start July 2026 (very recent), freelance = PAUSED |
| **Skill verification_status mostly UNVERIFIED** | MEDIUM | 27 skills, all UNVERIFIED, no evidence linkage to specific projects |
| **Duplicate education records** | LOW | Education in profile, facts, knowledge with slightly different fields |
| **Alias contamination in knowledge.json** | HIGH | `location` category has relocation aliases, `github` category has availability aliases |

---

## 4. Evidence & Retrieval Analysis

### 4.1 Evidence Repository (38 records)
- **Employment:** 3 (Ecera FULL_TIME, IIT Internship, Freelance PAUSED)
- **Projects:** 3 (Causal AI, Brom, IIT Campus)
- **Skills:** 27 (all UNVERIFIED, SELF_REPORTED)
- **Achievements:** 4 (all UNVERIFIED)
- **Education:** 1 (CV_SUPPORTED)

### 4.2 Retrieval Issues
- No verified evidence (verified_count = 0)
- Skills have no evidence linkage to specific employment/projects
- Verification_level mostly SELF_REPORTED or UNVERIFIED
- Job context filtering works but relies on inferred domains

### 4.3 Experience Calculator Issues
- **Total calendar months:** 5 (Jul 2026 - Nov 2026 = 5 months for Ecera)
- **Professional equivalent:** 0.42 years (only Ecera counted, internship excluded from professional?)
- **Overlap handling:** Freelance (Aug 2025-) overlaps with Internship (May-Oct 2025) and Ecera (Jul 2026-) — not properly handled
- **Freelance status:** PAUSED (since "Not doing now") but end_date set to Aug 2026 — inconsistent

---

## 5. Answer Generation Analysis

### 5.1 Strategy Routing (Test Results - Backend Engineer Job)

| Question | Category/Subcategory | Strategy | Validation | Issues |
|----------|---------------------|----------|------------|--------|
| Full name | PERSONAL_INFO/FULL_NAME | direct_retrieval | ✅ READY | — |
| Email | PERSONAL_INFO/EMAIL | direct_retrieval | ✅ READY | — |
| Python experience | TECHNICAL_EXPERIENCE/PROGRAMMING_LANGUAGE | calculated | ✅ READY | Returns "2.0 years professional" but profile has 2 years total (incl. academic) |
| Total experience | PROFESSIONAL_EXPERIENCE/TOTAL_YEARS | calculated | ✅ READY | Returns "0.9" years — only counts Ecera (5 months) |
| Visa sponsorship | WORK_AUTHORIZATION/SPONSORSHIP_CURRENT | human_review | ❌ INSUFFICIENT | No work_authorization evidence for USA |
| Work arrangement | PREFERENCES/REMOTE_WORK | template_generation | ✅ READY | Template-based |
| Notice period | COMPENSATION/NOTICE_PERIOD | calculated | ✅ READY | Returns 0 days |
| Why company | MOTIVATION/WHY_COMPANY | llm_generation | ❌ INSUFFICIENT | LLM answer needs review |
| Technical challenge | BEHAVIORAL/TECHNICAL_CHALLENGE | llm_generation | ❌ INSUFFICIENT | LLM answer needs review |
| Cover letter | MOTIVATION/COVER_LETTER | llm_generation | ❌ INSUFFICIENT | LLM answer needs review |

### 5.2 Strategy Issues
- **LLM_GENERATION** always returns `requires_human_review=true` and `validation=INSUFFICIENT` — no actual Ollama integration
- **WORK_AUTHORIZATION** correctly escalates to human_review for non-India countries
- **Calculated experience** returns 0.9 years but candidate has 1 year professional + internship + freelance
- **Python experience** returns 2.0 years professional but this includes academic/project time

---

## 6. Resume Tailoring Analysis

### 6.1 Test Results
- **Fact preservation:** 90%
- **ATS compatibility:** 70%
- **Relevance:** 77%
- **Evidence used:** 9 records

### 6.2 Issues
- Master resume built from profile (not parsed from PDF)
- Bullet optimization adds skills but may not preserve factual accuracy
- Verification only checks companies/roles/technologies — not metrics, dates, achievements
- ATS score calculation is heuristic, not real ATS

---

## 7. Knowledge Memory Audit

### 7.1 Alias Contamination Examples

| Canonical Key | Aliases Include (Incorrect) |
|---------------|-----------------------------|
| `location` | "Are you open to relocation?", "Are you local to the Burnaby area...", "This is an onsite position in Culver City..." |
| `github` | "When would you be available to start...", "Are you available to work 5 days onsite..." |
| `country` | "What is the country of your birth?", "Please list all countries of which you are a citizen..." |
| `work_authorization` | "Will you now or in the future require sponsorship for employment visa status (e.g., H-1B...)", "Do you have work permit in the Country where you are applying..." |
| `remote_work` | "Will you now or in the future require sponsorship for employment visa status?", "We require all colleagues to meet in person 2-4 times a year..." |

### 7.2 Semantic Collisions
- `location` category = relocation questions (should be separate)
- `github` category = availability questions (completely wrong)
- `remote_work` category = visa sponsorship questions (wrong category)
- `country` aliases include birth country, citizenship, residence — three different concepts

---

## 8. Integration Contracts (WS1)

### 8.1 Current State
- **JobContextAdapter** — wraps WS1 JobContext, provides extraction helpers
- **ClassifiedQuestionAdapter** — wraps WS1 ClassifiedQuestionCollection
- **VerifiedAnswerAdapter** — converts WS2 GeneratedAnswer → WS1 form executor format
- **Fixture Adapters** — JobContextFixtureAdapter, ClassifiedQuestionFixtureAdapter for parallel development

### 8.2 Version Negotiation
- `negotiate_version()` checks MAJOR version compatibility
- `check_job_context_compatibility()` and `check_question_collection_compatibility()` implemented

### 8.3 Gaps
- No real WS1 schemas available — using local fixture definitions
- ClassifiedQuestion field `answer_type` uses string not enum (FACTUAL, NARRATIVE, CALCULATED, OPTION_SELECTION)
- `risk_level` values: "LOW", "HIGH", "LEGAL" — no enum
- `field_kind` values: "text", "email", "textarea", "number", "radio", "select", "checkbox" — no enum

---

## 9. Test Coverage

### 9.1 Current Tests
- Management command `test_candidate_intelligence` with fixture jobs/questions
- Tests 3 job types × 10 questions = 30 answer generations
- Resume tailoring for each job type
- No automated unit tests for individual components

### 9.2 Missing Test Areas (per requirements)
- Data integrity: conflicting CGPA, addresses, employment classification
- Knowledge integrity: location vs relocation, GitHub vs availability
- Answer integrity: unsupported claims, unknown values, country-specific legal
- Resume integrity: master unchanged, evidence-backed claims
- Migration integrity: idempotent, backup, unresolved conflicts preserved

---

## 10. Open Clarifications Required (CLAR-XXXX)

| ID | Field | Conflicting Values | Sources | Dependent Modules |
|----|-------|-------------------|---------|-------------------|
| CLAR-0001 | CGPA | 7.46 vs 7.71 | profile.json=7.46, facts.json=7.46, "previously supplied"=7.71 | Education records, answer generation |
| CLAR-0002 | Current Employment | Ecera Systems (Jul 2026) = FULL_TIME vs Internship classification | profile.json=currently_employed:true, knowledge.json=currently_employed:"No" | Experience calculator, answer generation, resume |
| CLAR-0003 | Portfolio URL | Empty vs `https://namansharma2408.github.io/my-portfolio/` | profile.json="" vs knowledge.json=URL | Contact info, applications |
| CLAR-0004 | Current Address | Bhilai (profile) vs Kurukshetra (knowledge current_address_full) | profile.json=current_city:Bhilai vs knowledge.json=current_address_full:Kurukshetra | Location questions, relocation |
| CLAR-0005 | ZIP Codes | 490001 (Bhilai) vs 136118 (Kurukshetra) | profile.json=zipcode:490001, pin_code:136118 | Address fields, applications |
| CLAR-0006 | Work Authorization (USA) | Unknown (profile only has India) | profile.json=work_authorized:true (global) | Visa sponsorship questions |
| CLAR-0007 | Sponsorship Required (USA) | False (global) vs likely True for USA | profile.json=requires_sponsorship:false (global) | Visa sponsorship questions |
| CLAR-0008 | Salary (CTC) | 0.0 placeholder vs unknown | profile.json=current_ctc:"0.0", expected_ctc:"0.0" | Compensation questions |
| CLAR-0009 | Freelance Status | PAUSED (Not doing now) vs end_date Aug 2026 | knowledge.json=freelance_status:"Not doing now" | Employment history, experience calc |
| CLAR-0010 | Total Experience | 1 year (profile) vs 0.42 years (calculator) vs 5 months (Ecera only) | profile.json=experience_years:1 vs calculator output | Experience questions, resume |

---

## 11. Credential Leakage

### 11.1 Found in Repository
| Location | Credential | Action Required |
|----------|------------|-----------------|
| `config/profile.json:267` | `"password": "Naman@24082004!Jp"` | **REMOVE** — move to secret manager |
| `config/knowledge.json:548` | `"answer": "Bhilai#Sharma2408"` (passphrase) | **REMOVE** — never store credentials |
| `config/knowledge.json:545-562` | Passphrase question with answer | **REMOVE** — not candidate fact |

---

## 12. Summary of Critical Issues

| Priority | Issue | Impact |
|----------|-------|--------|
| **P0** | Credentials in config files | Security breach risk |
| **P0** | No verified evidence (verified_count=0) | All answers untrustworthy |
| **P0** | Experience calculation wrong (0.42 vs 1 year) | Wrong answers to experience questions |
| **P0** | Work authorization not country-specific | Legal risk for non-India applications |
| **P0** | Knowledge alias contamination | Wrong answers to location/relocation/visa questions |
| **P1** | LLM generation not implemented | 40% of questions fall back to human_review |
| **P1** | Portfolio URL conflict | Inconsistent contact info |
| **P1** | Current address = Permanent address | Privacy + correctness issue |
| **P1** | Salary = 0.0 placeholders | Wrong compensation answers |
| **P1** | Skills all UNVERIFIED | Cannot evidence technical claims |
| **P2** | Freelance status inconsistency | Employment history confusion |
| **P2** | No automated unit tests | Regression risk |
| **P2** | Resume verification incomplete | May miss invented metrics/dates |

---

## 13. Next Steps

1. **Create CLARIFICATIONS_REQUIRED.md** with all CLAR-XXXX items
2. **Remove credentials** from profile.json and knowledge.json
3. **Fix work authorization** to be country-specific
4. **Resolve experience calculation** — clarify what counts as professional
5. **Clean knowledge aliases** — separate location from relocation, github from availability
6. **Implement Ollama integration** for LLM_GENERATION strategy
7. **Add verification evidence** for skills (link to projects/employment)
8. **Write comprehensive tests** per Section 12 requirements
9. **Run migrations** with backup and audit trail
10. **Update documentation** files as required
