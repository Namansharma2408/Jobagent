# Candidate Profile Audit — JobAgent Phase 2

**Date:** 2026-11-03
**Purpose:** Document existing candidate data sources, identify conflicts, and establish authoritative evidence baseline before implementing the Candidate Intelligence subsystem.

---

## 1. Existing Candidate Data Sources

### 1.1 Primary Sources

| Source | Path | Format | Last Updated | Scope |
|--------|------|--------|--------------|-------|
| Profile JSON | `config/profile.json` | JSON | 2026-10-01 (backup) | Core profile, skills, experience, preferences |
| Facts DB | `config/facts.json` | JSON (provenance-aware) | 2026-09-12 | Canonical facts with provenance, confidence, verification |
| Knowledge Base | `config/knowledge.json` | JSON (Q&A with semantic keys) | 2026-10-31 | 200+ pre-approved answers with semantic matching |
| Resume PDF | `config/resume.pdf` | PDF | Unknown | Formatted resume |
| Django Models | `apps/profile/models.py` | Python/DB | Runtime | `ApplicantFact`, `ApplicantFactHistory`, `FactConflict` |

### 1.2 Data Coverage Summary

| Category | Profile JSON | Facts DB | Knowledge Base | Notes |
|----------|--------------|----------|----------------|-------|
| Identity | ✅ Complete | ✅ Verified | ✅ 3 entries | Name, DOB, nationality, citizenship |
| Contact | ✅ Complete | ✅ Verified | ✅ 3 entries | Email, phone, LinkedIn, GitHub |
| Location | ✅ Complete | ✅ Verified | ✅ 6 entries | Current, permanent, college, birth |
| Education | ✅ Complete | ✅ CV-supported | ✅ 12 entries | IIT Bhilai, B.Tech CSE, CGPA 7.46 |
| Employment | ✅ Partial | ✅ CV-supported | ✅ 10 entries | Ecera Systems (Jul 2026), IIT Intern (May-Oct 2025), Freelance (Aug 2025+) |
| Skills | ✅ 59 skills | ❌ List only | ✅ 27 experience entries | Skill years in profile, descriptions in knowledge |
| Projects | ⚠️ Summary only | ❌ | ✅ 6 project entries | Causal AI, Brom, Intern project, freelance sites |
| Preferences | ✅ Complete | ❌ | ✅ 8 entries | Remote, relocation, notice period, salary |
| Work Auth | ✅ Complete | ❌ | ✅ 4 entries | India authorized, no sponsorship needed |
| Experience Years | ✅ 1 year total | ✅ Verified | ✅ 1 entry | **CONFLICT: Python 2 years vs 1 year total** |

---

## 2. Conflicts and Discrepancies

### 2.1 Critical Conflicts

| # | Field | Profile JSON | Facts DB | Knowledge Base | Analysis |
|---|-------|--------------|----------|----------------|----------|
| 1 | **Total Professional Experience** | `experience_years: 1` | `experience.total_years: 1` (verified_profile) | `experience_years: "1"` | **Consistent but potentially undercounted** — Current role started Jul 2026 (4 months), Internship May-Oct 2025 (6 months), Freelance Aug 2025+ (14+ months). Calendar span ≈ 1.5 years. Overlapping periods need proper calculation. |
| 2 | **Python Experience** | `skill_experience_years.Python: "2"` | Not directly stored | `python_experience`: "extensively used... internship, Inter IIT, personal projects" | **Conflict: 2 years Python vs 1 year total experience**. Python experience includes academic/personal projects, not just professional. Must distinguish. |
| 3 | **Current Location** | `current_city: "Bhilai"`, `current_state: "Chhattisgarh"`, `current_country: "India"` | `location.current_city: "Bhilai"`, `location.current_state: "Chhattisgarh"`, `location.current_country: "India"` | `city: "Bhilai"`, `state: "Chhattisgarh"`, `country: "India"` | **Consistent**. But `current_living_city` in facts DB also "Bhilai" — redundant. |
| 4 | **Work Authorization — India** | `work_authorized: true`, `sponsorship_required: false`, `legal.work_authorized_in_india: true` | `authorization.work_authorized: true`, `authorization.sponsorship_required: false` | `work_authorization: "Yes"`, `sponsorship_required_legend: "No"`, `legally_authorized_to_work_in_india: "Yes"` | **Consistent for India**. No data for other countries (US, EU, etc.). |
| 5 | **Sponsorship** | `requires_sponsorship: false`, `application_preferences.work_authorization_country: "India"` | Same | `sponsorship_required_legend: "No"` | **Consistent but incomplete** — Only addresses India. US H-1B, Canada, EU sponsorship questions unanswered. |
| 6 | **Currently Employed** | `currently_employed: true` | `experience.currently_employed: true` | `currently_employed: "No"` | **CONFLICT**: Profile/Facts say YES, Knowledge says NO. Knowledge base entry may be stale (from before Jul 2026 role). |
| 7 | **Current Role Start** | `current_role_start: "July 2026"` | `experience.current_role_start: "July 2026"` | `current_role_start: "None"` (unanswered) | Knowledge base missing this fact. |
| 8 | **Notice Period** | `notice_period_days: 0`, `availability.notice_period_days: 0`, `serving_notice_period: "No"` | `availability.notice_period_days: 0`, `availability.serving_notice_period: "No"` | Not in knowledge base | **Consistent** — Available immediately. |
| 9 | **Graduation Year** | `graduation_year: "2027"`, `expected_graduation: ""`, `degree_completed: false` | `education.graduation_year: 2027` | `graduation_year: "2027"`, `graduation_date: "May 2027"` | **Consistent** — Expected May 2027. |
| 10 | **CGPA** | `cgpa: "7.46"`, `cgpa_scale: "10"` | `education.cgpa: 7.46` | `cgpa: "7.46"` | **Consistent**. |

### 2.2 Definition Differences (Not True Conflicts)

| Field | Profile JSON | Facts DB | Knowledge Base | Resolution |
|-------|--------------|----------|----------------|------------|
| Experience calculation | Simple integer (1) | Same | Same | Need deterministic calculator that handles overlapping periods, distinguishes professional vs internship vs freelance vs academic |
| Skill years | Self-reported years per skill | Not stored | Descriptive answers | Must separate "years using skill" from "years professional experience with skill" |
| Freelance status | `freelance_experience: true`, `freelance_status: "Not doing now"` | Not in facts | `freelance_experience: "Yes"`, `freelance_start: "August 2025"`, `freelance_status: "Not doing now"` | Freelance is historical (Aug 2025 – ?), not current. Need end date. |

### 2.3 Missing Information

| Category | Missing Fields | Impact |
|----------|----------------|--------|
| Employment | Previous company end date (IIT internship ended Oct 2025), freelance end date, employment type for each role | Cannot calculate exact experience durations |
| Work Authorization | US work authorization, Canada work authorization, EU work authorization, visa types held | Cannot answer country-specific sponsorship questions |
| Projects | Detailed project records with dates, technologies, individual contributions, metrics | Limited evidence for technical questions |
| Education | 10th/12th board, percentage, school names (in knowledge but not profile) | Some applications ask for these |
| Certifications | `certifications: "No"` in knowledge, but none listed | Need explicit confirmation |
| Salary | `current_ctc: "0.0"`, `expected_ctc: "0.0"` | Cannot answer compensation questions accurately |

---

## 3. Evidence Quality Assessment

### 3.1 Provenance Distribution (from facts.json)

| Provenance | Count | Confidence | Notes |
|------------|-------|------------|-------|
| `verified_profile` | ~70 | 1.0 | High — from profile.json import |
| `cv` | ~25 | 0.95 | High — from resume parsing |
| `user` | ~15 | 1.0 | Highest — direct user input |
| `knowledge_base` | ~5 | 0.6 | Lower — derived from knowledge.json |

### 3.2 Verification Status

| Status | Count | Notes |
|--------|-------|-------|
| `verified` | ~80 | From verified_profile, cv, user |
| `unverified` | ~20 | From knowledge_base, derivation |
| `cv_supported` | ~15 | From CV with source_reference |
| `active` | ~5 | Historical (internship) |

---

## 4. Recommended Authoritative Values

### 4.1 Resolved Values

| Field | Recommended Value | Source | Confidence | Notes |
|-------|-------------------|--------|------------|-------|
| Full Name | Naman Sharma | verified_profile, cv | 1.0 | Consistent across all sources |
| Email | namansharma.techwork@gmail.com | verified_profile | 1.0 | |
| Phone | +91 8708450013 | verified_profile | 1.0 | |
| Current Location | Bhilai, Chhattisgarh, India | verified_profile | 1.0 | Distinct from college location (same city) |
| Permanent Address | 54/3 Chotta Bazar, Thanesar, Kurukshetra, Haryana, India | verified_profile | 1.0 | |
| Nationality | Indian | verified_profile | 1.0 | |
| Citizenship | India | verified_profile | 1.0 | |
| University | Indian Institute of Technology (IIT), Bhilai | cv, verified_profile | 0.95 | |
| Degree | Bachelor of Technology in Computer Science and Engineering | cv, verified_profile | 0.95 | |
| Graduation | May 2027 (expected) | profile, knowledge | 0.95 | |
| CGPA | 7.46/10 | verified_profile | 1.0 | |
| Current Role | Software Developer at Ecera Systems | cv, verified_profile | 0.95 | Started July 2026 |
| Internship | Software Development Intern, IIT Bhilai, May–Oct 2025 | cv, verified_profile | 0.95 | 6 months |
| Freelance | Full-Stack Developer, Aug 2025 – Present (paused) | cv, knowledge | 0.9 | End date unclear |
| Total Professional Experience | **1 year** (calendar) / **~10 months** (non-overlapping full-time equivalent) | Calculated | 0.8 | See calculation below |
| Python Experience | 2 years (academic + project + internship) | profile, knowledge | 0.8 | **Not professional years** |
| Work Authorized (India) | Yes | verified_profile | 1.0 | |
| Sponsorship Required (India) | No | verified_profile | 1.0 | |
| Notice Period | 0 days (immediate) | verified_profile | 1.0 | |
| Remote Preference | Yes | verified_profile | 1.0 | |
| Relocation Willingness | Yes | verified_profile | 1.0 | |

### 4.2 Experience Calculation Detail

```
Timeline:
- May 2025 – Oct 2025: IIT Bhilai Internship (6 months, full-time)
- Aug 2025 – Present: Freelance (overlaps with internship for 3 months)
- Jul 2026 – Present: Ecera Systems Software Developer (4+ months, full-time)

Non-overlapping professional experience:
- Internship: 6 months (May–Oct 2025)
- Ecera: 4+ months (Jul 2026–present)
- Freelance (non-overlapping): Aug 2025–Apr 2026 = 9 months (part-time)

Total calendar span with professional work: ~17 months (May 2025 – present)
Full-time equivalent: ~10 months (internship + Ecera) + freelance part-time

RECOMMENDATION: Report "1 year" for simple forms, but maintain detailed breakdown internally.
```

---

## 5. Integration Contract Requirements

### 5.1 Required Adapters for Phase 2

The Candidate Intelligence subsystem must consume:

1. **JobContext** from `apps/application_intelligence/context/schemas.py` — structured job requirements
2. **Classified Questions** from the Question Intelligence workstream (not yet built) — question ontology with categories, risk levels, evidence requirements
3. **Form Fields** from `apps/forms/models.py` — `FormField` with kind, options, required, context

### 5.2 Output Contracts

The subsystem must produce:

1. **EvidencePacket** — retrieved candidate evidence for a question with relevance scores
2. **GeneratedAnswer** — structured answer with strategy, evidence IDs, confidence, verification status
3. **TailoredResume** — job-specific resume variant with evidence traceability
4. **Audit Trail** — complete trace from question → evidence → answer → validation

---

## 6. Action Items

### 6.1 Immediate (Before Implementation)

- [ ] Create deterministic experience calculator module
- [ ] Build canonical CandidateProfile schema (Pydantic) consolidating all sources
- [ ] Implement evidence repository with atomic evidence records
- [ ] Create experience type classifier (professional/internship/freelance/academic/personal)
- [ ] Resolve "currently_employed" conflict in knowledge base (update to "Yes")
- [ ] Add missing work authorization entries for US, Canada, EU
- [ ] Extract detailed project records from CV/knowledge for evidence repository

### 6.2 During Implementation

- [ ] Build retrieval engine with hybrid strategy (category + keyword + skill matching)
- [ ] Implement 6 answer strategies (direct, calculated, approved, template, LLM, human)
- [ ] Create Ollama prompts per answer category
- [ ] Build answer validator with evidence checking
- [ ] Implement approved answer memory with versioning
- [ ] Build dynamic resume tailoring engine
- [ ] Create integration adapters for JobContext and ClassifiedQuestion schemas

---

## 7. Appendix: Raw Data Samples

### 7.1 Profile JSON Keys (Top Level)
```json
{
  "name", "first_name", "last_name", "email", "phone_country_code", "phone",
  "location", "current_city", "current_state", "current_country",
  "college_city", "college_state", "college_country",
  "permanent_address", "permanent_city", "permanent_state", "permanent_country",
  "birth_city", "birth_state", "birth_country",
  "timezone", "timezone_flexible",
  "nationality", "date_of_birth", "dob", "date_of_birth_formatted", "citizenship",
  "linkedin", "github", "portfolio", "personal_website",
  "resume_path", "resume_link",
  "highest_qualification", "degree", "field_of_study", "education",
  "degree_completed", "university", "university_short", "university_location",
  "degree_start", "expected_graduation", "graduation_year", "currently_enrolled",
  "cgpa", "cgpa_scale",
  "experience_years", "current_role", "current_company", "current_role_start",
  "currently_employed", "previous_company", "previous_role",
  "software_development_intern_experience", "freelance_experience",
  "skills", "programming_languages", "projects", "algorithmic_problems_solved",
  "work_preferences", "remote_work", "onsite_work", "hybrid_work",
  "remote_interviews", "onsite_interviews", "willing_to_relocate", "willing_to_travel",
  "current_ctc", "expected_ctc", "employment_preferences", "availability",
  "notice_period_days", "serving_notice_period", "job_search",
  "application_preferences", "consent_policies", "salary_expectation",
  "expected_hourly_rate", "legal", "work_authorized", "sponsorship_required",
  "languages", "language", "personal_information", "references",
  "confirm_information_accuracy", "marketing_communications",
  "default_answers", "skill_experience_years", "generated_credentials"
}
```

### 7.2 Knowledge Base Answer Count by Category
- Personal/Contact: 15
- Location: 12
- Education: 18
- Employment: 15
- Skills/Experience: 35
- Projects: 12
- Preferences: 10
- Work Authorization: 8
- Leadership/Achievements: 8
- **Total: ~133 answered, ~20 unanswered**
