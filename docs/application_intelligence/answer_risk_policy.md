# Answer Risk Policy

**Version**: 1.0
**Date**: 2026-11-03
**Purpose**: Define risk categorization and handling policies for application questions.

---

## 1. Risk Classification Matrix

| Risk Level | Categories | Subcategories | Auto-Fill Policy |
|------------|------------|---------------|------------------|
| **CRITICAL** | WORK_AUTHORIZATION, LEGAL_DECLARATION | WORK_AUTHORIZED, SPONSORSHIP_REQUIRED, CITIZENSHIP, VISA_STATUS, VISA_TYPE, KNOCKOUT_QUESTION, ELIGIBILITY_CONFIRMATION | **NEVER** auto-fill without validated evidence + explicit candidate approval. Block submission if unresolved. |
| **HIGH** | COMPENSATION, DEMOGRAPHICS | CURRENT_SALARY, EXPECTED_SALARY, SALARY_CURRENCY, GENDER, DATE_OF_BIRTH, PRONOUNS, VETERAN_STATUS, DISABILITY_STATUS, ETHNICITY, EEO_* | **NEVER** infer. Use candidate's explicit preference (decline or answer). Require explicit action for consent. |
| **MEDIUM** | EXPERIENCE, AVAILABILITY, PREFERENCES | TOTAL_EXPERIENCE_YEARS, NOTICE_PERIOD_DAYS, AVAILABILITY_DATE, REMOTE_WORK, WILLING_TO_RELOCATE, REFERRAL_SOURCE | Auto-fill ONLY with validated evidence (DIRECT_RETRIEVAL, CALCULATED, APPROVED_REUSE). LLM generation requires review. |
| **LOW** | PERSONAL_INFO, CONTACT, LOCATION, EDUCATION, SKILLS, DOCUMENTS | FIRST_NAME, LAST_NAME, EMAIL, PHONE, CURRENT_ADDRESS, DEGREE, UNIVERSITY, TECHNICAL_SKILLS, RESUME, LINKEDIN | Auto-fill with DIRECT_RETRIEVAL or CALCULATED. Template generation allowed. |

---

## 2. Per-Category Policies

### 2.1 Work Authorization (CRITICAL)

**Questions**: "Are you authorized to work in [Country]?", "Will you require visa sponsorship?", "What is your visa status?"

**Policy**:
- **NEVER** auto-answer from generic profile
- Must use country-specific `WorkAuthorizationRecord` from candidate profile
- If job country ≠ candidate's authorized countries → HUMAN_REVIEW
- Sponsorship required + candidate doesn't need it → answer "No" with evidence
- Candidate needs sponsorship + job doesn't offer → HUMAN_REVIEW (disqualifier)

**Evidence Required**:
- `WorkAuthorizationRecord` for job country
- `authorization_status`: AUTHORIZED / REQUIRES_SPONSORSHIP / PENDING
- `current_visa_type`, `visa_expiry` if applicable

**Validation**:
- Answer must match available options exactly
- Polarity check: "Yes" = authorized, "No" = not authorized
- If options include "Decline to answer" → respect candidate preference

---

### 2.2 Compensation (HIGH)

**Questions**: "Current salary", "Expected salary", "Salary expectations"

**Policy**:
- Current salary: DIRECT_RETRIEVAL from `preferences.current_ctc` only if set
- Expected salary: TEMPLATE_GENERATION with negotiable language
- **NEVER** invent numbers
- If candidate prefers not to disclose → HUMAN_REVIEW or "Negotiable"

**Evidence Required**:
- `preferences.current_ctc` (explicit)
- `preferences.expected_ctc` (explicit)
- `preferences.currency`, `preferences.salary_period`

**Validation**:
- Currency must match job country (INR for India, USD for US, etc.)
- Period must be explicit (yearly/monthly/hourly)
- Range answers preferred over single numbers

---

### 2.3 Demographics / EEO (HIGH)

**Questions**: Gender, Date of Birth, Race/Ethnicity, Veteran Status, Disability

**Policy**:
- **NEVER** infer from any other data
- **NEVER** auto-select "Prefer not to say" unless explicitly configured
- Follow `candidate.profile.preferences.decline_demographics`
- If `decline_demographics = true` → select decline option if available
- If no decline option and required → HUMAN_REVIEW
- If `decline_demographics = false` and candidate provided explicit values → DIRECT_RETRIEVAL

**Evidence Required**:
- Explicit values in `IdentityInfo` (gender, date_of_birth)
- `preferences.decline_demographics` boolean

**Validation**:
- Must match available options exactly
- Decline option detection: "decline", "prefer not", "do not wish", "choose not"

---

### 2.4 Experience (MEDIUM)

**Questions**: "Years of experience", "Years with [Skill]", "Management experience"

**Policy**:
- Total years: CALCULATED from non-overlapping professional experience
- Skill-specific years: CALCULATED from `SkillRecord.professional_years`
- Management: DIRECT_RETRIEVAL from employment records with management responsibilities
- **NEVER** round up or inflate

**Evidence Required**:
- `ExperienceCalculation.professional_equivalent_years`
- `SkillRecord.professional_years` per skill
- Employment records with `responsibilities` containing management keywords

**Validation**:
- Must be non-negative integer/float
- Skill years ≤ total professional years
- If skill not in profile → INSUFFICIENT_EVIDENCE → HUMAN_REVIEW

---

### 2.5 Availability & Preferences (MEDIUM)

**Questions**: Notice period, start date, remote preference, willingness to relocate, travel

**Policy**:
- Notice period: DIRECT_RETRIEVAL from `preferences.notice_period_days`
- Start date: CALCULATED from `notice_period_days` + today
- Remote/Relocation/Travel: TEMPLATE_GENERATION from `preferences` with explicit values
- **NEVER** assume willingness without explicit preference

**Evidence Required**:
- `preferences.notice_period_days`, `serving_notice_period`
- `preferences.remote_preference`, `willing_to_relocate`, `willing_to_travel`
- `preferences.preferred_locations`, `preferred_timezone`

**Validation**:
- Must match available options (Yes/No, Remote/Hybrid/Onsite)
- Relocation willingness must be explicit boolean

---

### 2.6 Personal Info & Contact (LOW)

**Questions**: Name, Email, Phone, Address, LinkedIn, GitHub, Portfolio

**Policy**:
- DIRECT_RETRIEVAL from `IdentityInfo`, `ContactInfo`, `LocationInfo`
- Full name: combine first + last if needed
- Phone: include country code from `phone_country_code`

**Evidence Required**:
- `identity.first_name`, `last_name`, `full_name`
- `contact.email`, `phone`, `phone_country_code`
- `contact.linkedin`, `github`, `portfolio`
- `location.current_city`, `current_state`, `current_country`

**Validation**:
- Email format validation
- Phone format (with country code)
- URL format for LinkedIn/GitHub/Portfolio

---

### 2.7 Education (LOW)

**Questions**: Degree, University, Graduation Year, GPA, Field of Study

**Policy**:
- DIRECT_RETRIEVAL from most recent `EducationRecord`
- Highest degree priority: PhD > Master's > Bachelor's > Associate
- GPA only if explicitly provided and verified

**Evidence Required**:
- `EducationRecord.degree`, `institution`, `graduation_year`
- `cgpa` / `percentage` with `verification_status`

**Validation**:
- Degree must match available options
- Graduation year reasonable (not future, not >60 years ago)

---

### 2.8 Documents (LOW)

**Questions**: Resume upload, Cover letter, Portfolio link

**Policy**:
- Resume: Only upload verified tailored resume (see Resume Policy)
- Cover letter: TEMPLATE_GENERATION from `reason_for_applying` or motivation
- Portfolio/LinkedIn/GitHub: DIRECT_RETRIEVAL from contact info

**Evidence Required**:
- `ResumeTailor` output with `master_resume_hash`, `tailored_resume_hash`
- `contact.resume_path`, `resume_link`
- `cover_letter` from profile or generated

**Validation**:
- File exists and readable
- PDF extraction successful
- Non-empty content

---

## 3. Strategy-to-Risk Mapping

| Strategy | Allowed Risk Levels | Requires Evidence | Requires Validation | Auto-Fill |
|----------|---------------------|-------------------|---------------------|-----------|
| DIRECT_RETRIEVAL | LOW, MEDIUM | Yes (profile fact) | Yes (format) | Yes |
| CALCULATED | LOW, MEDIUM | Yes (computation) | Yes (bounds) | Yes |
| APPROVED_REUSE | LOW, MEDIUM, HIGH | Yes (approved record) | Yes (context match) | Yes |
| TEMPLATE_GENERATION | MEDIUM, HIGH | Yes (preference) | Yes (options) | With review |
| LLM_GENERATION | MEDIUM | Yes (high-relevance) | Yes (full) | With review |
| HUMAN_REVIEW | ALL | N/A | N/A | Never |

---

## 4. Blocking Conditions

An answer **MUST NOT** be auto-filled if ANY condition is true:

1. **No evidence**: `evidence_ids` empty and strategy ≠ HUMAN_REVIEW
2. **Validation failed**: `validation_status` in {BLOCKED, INSUFFICIENT_EVIDENCE}
3. **Option mismatch**: Selected option not in field's available options
4. **High-risk + no explicit approval**: Category in {WORK_AUTHORIZATION, COMPENSATION, DEMOGRAPHICS, LEGAL_DECLARATION} and `requires_human_review = true`
4. **Country mismatch**: Work authorization for wrong country
5. **Polarity uncertainty**: Boolean question where Yes/No meaning ambiguous
6. **Consent without policy**: `confirm_accuracy = false` or `marketing_communications = true` without explicit approval
7. **Length exceeded**: Answer exceeds `max_length` (word/char limit)

When blocked:
- Set `validation_status = "BLOCKED"` or `"NEEDS_HUMAN_REVIEW"`
- Set `requires_human_review = true`
- Set `review_reason` with specific reason
- Log blocking event with `application_id`, `question_id`, `reason`

---

## 5. Consent & Declaration Policy

| Consent Type | Policy |
|--------------|--------|
| Information accuracy confirmation | Auto-check ONLY if `candidate.preferences.confirm_accuracy = true` AND all answers validated READY |
| Marketing communications | **NEVER** auto-check. Default false. Only if `marketing_communications = true` |
| Background check authorization | HUMAN_REVIEW required |
| Non-compete acknowledgment | HUMAN_REVIEW required |
| AI/ML training data consent | **NEVER** auto-check |
| Terms of service / privacy policy | HUMAN_REVIEW required |

---

## 6. Resume-Specific Policy

See separate document: `browser_form_mapping.md` and `persistence_and_audit_design.md`

**Key Rules**:
- Never modify master resume
- Only upload verified tailored resume
- Verify PDF extraction before upload
- Associate exact tailored resume with application
- If resume generation fails → block upload step

---

## 7. Configuration

```yaml
# config/automation.yaml
risk_policy:
  critical_categories:
    - WORK_AUTHORIZATION
    - LEGAL_DECLARATION
  high_categories:
    - COMPENSATION
    - DEMOGRAPHICS
  block_on_critical_unresolved: true
  block_on_high_unresolved: true
  require_explicit_consent_for:
    - background_check
    - non_compete
    - marketing_communications
    - accuracy_confirmation
  default_consent_values:
    accuracy_confirmation: true
    marketing_communications: false
```

---

## 8. Audit Requirements

Every answer decision must be logged with:
- `application_id`, `job_id`, `question_id`
- `risk_level`, `category`, `subcategory`
- `strategy_selected`, `evidence_ids`
- `validation_status`, `blocked_reason` (if any)
- `requires_human_review`, `review_reason`
- `auto_filled` (boolean)
- `timestamp`, `schema_version`

This enables post-hoc audit of every auto-filled field.
