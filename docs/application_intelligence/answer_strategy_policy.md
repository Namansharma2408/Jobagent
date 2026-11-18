# Answer Strategy Policy — Candidate Intelligence Phase 2A

**Date:** 2026-11-03
**Version:** 1.0
**Status:** Implemented, requires Ollama integration for LLM_GENERATION

---

## Six Answer Strategies

### Strategy Hierarchy (Highest to Lowest Trust)

```
DIRECT_RETRIEVAL → CALCULATED → APPROVED_REUSE → TEMPLATE_GENERATION → LLM_GENERATION → HUMAN_REVIEW
     (0.95)           (0.90)          (0.95)             (0.80)               (0.75)              (0.00)
     ✅ READY         ✅ READY        ✅ READY         ⚠ REVIEW           ⚠ REVIEW            ❌ BLOCKED
```

---

## 1. DIRECT_RETRIEVAL

**Use When:** Question asks for a single, verifiable profile fact.

### Routing Rules
```python
# PERSONAL_INFO / LOCATION basic facts
if category in ("PERSONAL_INFO", "LOCATION") and subcategory in (
    "FIRST_NAME", "LAST_NAME", "FULL_NAME", "EMAIL", "PHONE", "PHONE_COUNTRY_CODE",
    "LINKEDIN", "GITHUB", "PORTFOLIO",
    "CURRENT_CITY", "CURRENT_STATE", "CURRENT_COUNTRY", "NATIONALITY", "CITIZENSHIP"
):
    return DIRECT_RETRIEVAL

# EDUCATION basic facts
if category == "EDUCATION" and subcategory in (
    "DEGREE", "UNIVERSITY", "GRADUATION_YEAR", "CGPA", "FIELD_OF_STUDY"
):
    return DIRECT_RETRIEVAL
```

### Evidence Requirements
- Profile field must exist and be non-empty
- Verification level ≥ CV_SUPPORTED preferred
- Single source of truth (no conflicts)

### Output
- `answer_text`: Exact profile value
- `answer_value`: Typed value (string, number, date)
- `evidence_ids`: ["profile_section_field"]
- `confidence`: 0.95
- `validation_status`: READY

### Failure Mode
→ If value missing: `INSUFFICIENT_EVIDENCE` → HUMAN_REVIEW

---

## 2. CALCULATED

**Use When:** Answer requires deterministic computation from profile dates/numbers.

### Routing Rules
```python
# Total professional experience
if category == "PROFESSIONAL_EXPERIENCE" and subcategory == "TOTAL_YEARS":
    return CALCULATED

# Notice period (from preferences)
if category == "COMPENSATION" and subcategory == "NOTICE_PERIOD":
    return CALCULATED

# Skill-specific professional experience
if category == "TECHNICAL_EXPERIENCE" and subcategory == "PROGRAMMING_LANGUAGE":
    return CALCULATED
```

### Evidence Requirements
- All input dates/numbers must exist in profile
- Calculation must be deterministic (no randomness)
- Overlap handling must be documented

### Calculations Implemented

| Calculation | Method | Output |
|-------------|--------|--------|
| **Total Professional Experience** | Non-overlapping FULL_TIME + CONTRACT + INTERNSHIP + 0.5×PART_TIME months | Years (float) |
| **Skill Professional Years** | Sum of professional months from employment + explicit skill.professional_years | Years (float) |
| **Notice Period** | Direct from preferences.notice_period_days | Days (int) |

### Output
- `answer_text`: Human-readable ("2.5 years professional experience")
- `answer_value`: Typed (float years or int days)
- `evidence_ids`: ["experience_calculation"] or skill evidence IDs
- `confidence`: 0.90
- `validation_status`: READY

### Failure Mode
→ If input dates missing: `INSUFFICIENT_EVIDENCE` → HUMAN_REVIEW

---

## 3. APPROVED_REUSE

**Use When:** Previously approved answer exists for exact context.

### Routing Rules
```python
if canonical_question_id in approved_answers:
    approved = approved_answers[canonical_question_id]
    if approved.matches_context(job_family, seniority, country, company):
        return APPROVED_REUSE
```

### Context Matching (STRICT)
```python
def matches_context(self, job_family: str, seniority: str, country: str = "", company: str = "") -> bool:
    # Job family must match (or be empty/any)
    if self.applicable_job_families and job_family not in self.applicable_job_families:
        return False
    # Seniority must match (or be empty/any)
    if self.applicable_seniorities and seniority not in self.applicable_seniorities:
        return False
    # Country must match for work authorization (critical)
    if self.category == "WORK_AUTHORIZATION" and country:
        # Country-specific answers don't transfer
        return False
    # Company-specific answers don't transfer globally
    if self.source_context and "company_" in self.source_context and company:
        return self.source_context == f"company_{company.lower().replace(' ', '_')}"
    return True
```

### Forbidden Reuse
| Scenario | Blocked Because |
|----------|-----------------|
| India work auth → US application | Country mismatch (legal risk) |
| Company A salary answer → Company B | Company-specific context |
| Junior answer → Senior role | Seniority mismatch |
| Contract role answer → Full-time | Employment type mismatch |

### Output
- `answer_text`: Exact previously approved text
- `answer_value`: Same as text
- `evidence_ids`: From approved answer record
- `confidence`: 0.95
- `validation_status`: READY

---

## 4. TEMPLATE_GENERATION

**Use When:** Predictable preference/legal questions with known candidate stance.

### Routing Rules
```python
if answer_type in (SELECT, RADIO, CHECKBOX) and options:
    if category in ("PREFERENCES", "WORK_AUTHORIZATION", "COMPENSATION"):
        return TEMPLATE_GENERATION
```

### Templates (Current)

| Subcategory | Template |
|-------------|----------|
| `REMOTE_WORK` | "Yes, I prefer remote work and am fully equipped for distributed collaboration." |
| `ONSITE_WORK` | "I am open to onsite work with relocation support." |
| `HYBRID_WORK` | "I am flexible and can work in a hybrid arrangement." |
| `WILLING_TO_RELOCATE` | "Yes, I am willing to relocate for the right opportunity." |
| `SPONSORSHIP_REQUIRED` (India) | "No, I do not require visa sponsorship for India." |
| `WORK_AUTHORIZED` (India) | "Yes, I am legally authorized to work in India." |
| `NOTICE_PERIOD` | "I have a notice period of {X} days and can join immediately." |
| `SALARY_EXPECTATION` | "My salary expectations are negotiable and aligned with market rates for this role." |
| `CURRENT_CTC` | "My current CTC is {X or 'not disclosed'}." |

### Evidence Requirements
- Candidate preference must be explicitly set in profile
- Template must not contain unverified factual claims
- For SELECT/RADIO: template must map to available option

### Output
- `answer_text`: Template with profile values substituted
- `selected_options`: Mapped to available options
- `evidence_ids`: ["template_based"] or preference evidence
- `confidence`: 0.80
- `validation_status`: READY_WITH_REVIEW (human should verify option mapping)

### Failure Mode
→ If no template and no evidence: `INSUFFICIENT_EVIDENCE` → HUMAN_REVIEW

---

## 5. LLM_GENERATION

**Use When:** Narrative questions requiring evidence-grounded composition.

### Routing Rules
```python
if category in ("TECHNICAL_EXPERIENCE", "PROJECT_EXPERIENCE",
                "PROFESSIONAL_EXPERIENCE", "BEHAVIORAL", "MOTIVATION"):
    if evidence_packet.get_high_relevance():
        return LLM_GENERATION
    else:
        return HUMAN_REVIEW  # Never LLM without evidence
```

### Evidence Requirements (MANDATORY)
- At least 1 HIGH relevance evidence record
- Evidence must be VERIFIED or CV_SUPPORTED
- LLM prompt includes ONLY evidence facts (no external knowledge)

### Prompt Structure
```python
prompt = f"""
You are a candidate answering a job application question.

CANDIDATE FACTS (from evidence ONLY):
{evidence_facts}

JOB CONTEXT:
{job_summary}

QUESTION: {question_text}
ANSWER TYPE: {answer_type}
OPTIONS: {options}
MAX LENGTH: {max_length}

RULES:
1. ONLY use facts from CANDIDATE FACTS above
2. DO NOT invent metrics, companies, dates, or technologies
3. If a fact is not in evidence, DO NOT include it
4. Answer in first person as the candidate
5. Keep within length limits
6. For SELECT/RADIO: only choose from OPTIONS

ANSWER:
"""
```

### Output (Current — Placeholder)
Currently returns evidence-based template stub with:
- `requires_human_review: true`
- `validation_status: NEEDS_HUMAN_REVIEW`
- `review_reason: "LLM-generated answer requires human verification"`

### Planned Ollama Integration
```python
async def _llm_generation(self, ...):
    # Call Ollama with structured prompt
    response = await ollama.chat(
        model=self.ollama_model,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.1, "top_p": 0.9}
    )

    # Validate response against evidence
    validated = self._validate_llm_response(response, evidence_packet)

    return GeneratedAnswer(
        ...,
        answer_strategy=AnswerStrategy.LLM_GENERATION,
        model_used=self.ollama_model,
        prompt_version="2.0",
        requires_human_review=not validated.is_fully_supported,
    )
```

### Post-LLM Validation
1. Every factual claim in response must trace to evidence
2. No new companies, dates, metrics introduced
3. Options correctly mapped
4. Length within limits

### Failure Modes
| Issue | Action |
|-------|--------|
| Unsupported claim in LLM output | Strip claim OR escalate to HUMAN_REVIEW |
| Option not in available choices | Escalate to HUMAN_REVIEW |
| Exceeds length limit | Truncate OR escalate to HUMAN_REVIEW |
| Evidence relevance LOW | Route to HUMAN_REVIEW instead |

---

## 6. HUMAN_REVIEW

**Use When:** No reliable automated strategy applies.

### Routing Rules
```python
# High-risk legal questions without evidence
if category in ("WORK_AUTHORIZATION", "LEGAL_DECLARATION") and not evidence_packet.get_high_relevance():
    return HUMAN_REVIEW

# LLM categories without evidence
if category in ("TECHNICAL_EXPERIENCE", "PROJECT_EXPERIENCE", "BEHAVIORAL", "MOTIVATION"):
    if not evidence_packet.get_high_relevance():
        return HUMAN_REVIEW

# Fallback
if not evidence_packet.retrieved_evidence:
    return HUMAN_REVIEW
```

### Output
- `answer_text`: "" (empty)
- `answer_strategy`: HUMAN_REVIEW
- `confidence`: 0.0
- `validation_status`: NEEDS_HUMAN_REVIEW
- `requires_human_review`: true
- `review_reason`: Specific reason with missing evidence details

### Human Review Queue Fields
```python
HumanReviewRequest(
    question_id=...,
    canonical_question_id=...,
    question_text=...,
    category=...,
    subcategory=...,
    reason="Insufficient evidence for WORK_AUTHORIZATION/SPONSORSHIP_CURRENT. Missing: [USA work_authorization evidence]",
    missing_evidence=["USA work authorization status"],
    suggested_action="ASK_CANDIDATE",
    priority="HIGH",  # HIGH for legal, MEDIUM for narrative, LOW for optional
    deadline=None,
)
```

---

## Strategy Selection Algorithm

```python
def select_strategy(self, question, evidence_packet, job_context, canonical_id):
    # 1. LEGAL/HIGH-RISK → HUMAN_REVIEW if no evidence
    if question.category in ("WORK_AUTHORIZATION", "LEGAL_DECLARATION"):
        if not evidence_packet.get_high_relevance():
            return HUMAN_REVIEW

    # 2. BASIC FACTS → DIRECT_RETRIEVAL
    if question.category in ("PERSONAL_INFO", "LOCATION", "EDUCATION") and \
       question.subcategory in BASIC_FACT_SUBCATEGORIES:
        return DIRECT_RETRIEVAL

    # 3. CALCULATIONS → CALCULATED
    if (question.category, question.subcategory) in CALCULATION_ROUTES:
        return CALCULATED

    # 4. APPROVED MEMORY → APPROVED_REUSE (context-sensitive)
    if canonical_id in self.approved_answers:
        approved = self.approved_answers[canonical_id]
        if approved.matches_context(job_context):
            return APPROVED_REUSE

    # 5. SELECT/RADIO with preference → TEMPLATE
    if question.answer_type in (SELECT, RADIO, CHECKBOX) and question.options:
        if question.category in ("PREFERENCES", "WORK_AUTHORIZATION", "COMPENSATION"):
            return TEMPLATE_GENERATION

    # 6. NARRATIVE WITH EVIDENCE → LLM_GENERATION
    if question.category in NARRATIVE_CATEGORIES:
        if evidence_packet.get_high_relevance():
            return LLM_GENERATION
        else:
            return HUMAN_REVIEW

    # 7. SOME EVIDENCE → TEMPLATE_GENERATION
    if evidence_packet.retrieved_evidence:
        return TEMPLATE_GENERATION

    # 8. NO EVIDENCE → HUMAN_REVIEW
    return HUMAN_REVIEW
```

---

## Validation Gates per Strategy

| Strategy | Min Confidence | Validation Status | Human Review Required |
|----------|----------------|-------------------|----------------------|
| DIRECT_RETRIEVAL | 0.95 | READY | No |
| CALCULATED | 0.90 | READY | No |
| APPROVED_REUSE | 0.95 | READY | No |
| TEMPLATE_GENERATION | 0.80 | READY_WITH_REVIEW | Yes (option mapping) |
| LLM_GENERATION | 0.75 | NEEDS_HUMAN_REVIEW | Yes (full verification) |
| HUMAN_REVIEW | 0.00 | NEEDS_HUMAN_REVIEW | Yes (answer generation) |

---

## Cross-Answer Consistency Rules

| Check | Fields Compared | Action on Conflict |
|-------|-----------------|-------------------|
| Location consistency | current_city, current_state, current_country, permanent_* | Block submission, flag for review |
| Work authorization | work_authorized per country, sponsorship per country | Block submission |
| Experience years | TOTAL_YEARS vs skill-specific vs profile.experience_years | Warn, allow with note |
| Salary | current_ctc, expected_ctc, salary_expectation | Warn if 0/null mismatch |
| Remote/Relocation | remote_work, onsite_work, willing_to_relocate | Clarify intent |

---

## Current Implementation Gaps

| Gap | Strategy Affected | Priority |
|-----|-------------------|----------|
| Ollama integration not implemented | LLM_GENERATION | HIGH |
| Template option mapping incomplete | TEMPLATE_GENERATION | MEDIUM |
| Experience calculation bug (0.42 vs 1 year) | CALCULATED | HIGH |
| Work authorization evidence missing for non-India | DIRECT_RETRIEVAL, CALCULATED | HIGH |
| Skill evidence linkage missing | CALCULATED (skill) | MEDIUM |
| Approved answer versioning not tested | APPROVED_REUSE | LOW |

---

## Test Matrix (Required Coverage)

| Question Type | Category/Subcategory | Expected Strategy | Validation |
|---------------|---------------------|-------------------|------------|
| Full name | PERSONAL_INFO/FULL_NAME | DIRECT_RETRIEVAL | READY |
| Email | PERSONAL_INFO/EMAIL | DIRECT_RETRIEVAL | READY |
| Current city | LOCATION/CURRENT_CITY | DIRECT_RETRIEVAL | READY |
| University | EDUCATION/UNIVERSITY | DIRECT_RETRIEVAL | READY |
| CGPA | EDUCATION/CGPA | DIRECT_RETRIEVAL | READY |
| Total experience | PROFESSIONAL_EXPERIENCE/TOTAL_YEARS | CALCULATED | READY |
| Python experience | TECHNICAL_EXPERIENCE/PROGRAMMING_LANGUAGE | CALCULATED | READY |
| Notice period | COMPENSATION/NOTICE_PERIOD | CALCULATED | READY |
| Visa sponsorship (US) | WORK_AUTHORIZATION/SPONSORSHIP_CURRENT | HUMAN_REVIEW | INSUFFICIENT |
| Work auth (India) | WORK_AUTHORIZATION/WORK_AUTHORIZED | DIRECT_RETRIEVAL | READY |
| Remote preference | PREFERENCES/REMOTE_WORK | TEMPLATE_GENERATION | READY_WITH_REVIEW |
| Python narrative | TECHNICAL_EXPERIENCE/PROGRAMMING_LANGUAGE | LLM_GENERATION | NEEDS_HUMAN_REVIEW |
| Why company | MOTIVATION/WHY_COMPANY | LLM_GENERATION | NEEDS_HUMAN_REVIEW |
| Technical challenge | BEHAVIORAL/TECHNICAL_CHALLENGE | LLM_GENERATION | NEEDS_HUMAN_REVIEW |
| Cover letter | MOTIVATION/COVER_LETTER | LLM_GENERATION | NEEDS_HUMAN_REVIEW |

---

## Acceptance Criteria for Strategy Implementation

- [ ] DIRECT_RETRIEVAL: 100% of basic fact questions return READY
- [ ] CALCULATED: Experience calculations match manual verification
- [ ] APPROVED_REUSE: Context matching prevents cross-country/company reuse
- [ ] TEMPLATE_GENERATION: All preference questions map to valid options
- [ ] LLM_GENERATION: Zero unsupported claims in output (post-validation)
- [ ] HUMAN_REVIEW: All high-risk legal questions escalate correctly
- [ ] Cross-consistency: No conflicting answers in single application
