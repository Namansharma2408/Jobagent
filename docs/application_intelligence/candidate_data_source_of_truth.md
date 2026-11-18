# Candidate Data Source of Truth — Candidate Intelligence Phase 2A

**Date:** 2026-11-03
**Version:** 1.0
**Status:** Architecture defined, implementation in progress

---

## Single Canonical Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    CANDIDATE MASTER PROFILE                         │
│  (config/profile.json — Authoritative Structured Data)             │
│  - Identity, Contact, Location, Education, Employment              │
│  - Projects, Skills, Achievements, Work Authorization              │
│  - Preferences, Application Preferences                            │
│  - Known Conflicts (tracked, not resolved)                         │
└─────────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
┌─────────────────────┐ ┌──────────────┐ ┌──────────────────┐
│  FACTS LEDGER       │ │  EVIDENCE    │ │  QUESTION MEMORY │
│  (config/facts.json)│ │  REPOSITORY  │ │  (config/        │
│                     │ │  (Built from │ │  knowledge.json)  │
│  - Atomic facts     │ │  Profile)    │ │                  │
│  - Provenance       │ │              │ │  - Raw questions │
│  - Verification     │ │  - Records   │ │  - Canonical map │
│  - Status           │ │  - Indices   │ │  - Approved ans  │
└─────────────────────┘ └──────────────┘ └──────────────────┘
              │               │               │
              └───────────────┼───────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│              ANSWER GENERATION PIPELINE                             │
│  Retrieval → Strategy → Generation → Validation → Approval         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## A. Candidate Master Profile (`config/profile.json`)

**Role:** Single source of structured candidate information.

**Schema:** `CandidateProfile` (Pydantic, `apps/candidate_intelligence/profile/schemas.py`)

**Sections:**
```json
{
  "identity": { "first_name", "last_name", "full_name", "date_of_birth", "nationality", "citizenship" },
  "contact": { "email", "phone", "phone_country_code", "linkedin", "github", "portfolio", "resume_path", "resume_link" },
  "location": {
    "current_city", "current_state", "current_country", "current_postal_code", "timezone",
    "permanent_city", "permanent_state", "permanent_country", "permanent_postal_code", "permanent_address_line",
    "college_city", "college_state", "college_country",
    "birth_city", "birth_state", "birth_country",
    "willing_to_relocate", "preferred_locations", "remote_preference"
  },
  "education": [{ "education_id", "qualification", "degree", "field_of_study", "institution", "institution_location",
    "start_date", "completion_date", "expected_graduation_date", "graduation_year",
    "currently_enrolled", "completion_status", "cgpa", "cgpa_scale", "percentage" }],
  "employment": [{ "experience_id", "company", "role", "experience_type", "employment_status",
    "start_date", "end_date", "is_current", "location", "work_mode",
    "responsibilities", "technologies", "achievements", "verified_metrics" }],
  "projects": [{ "project_id", "name", "description", "project_type", "domain",
    "start_date", "end_date", "is_ongoing", "problem_statement", "architecture",
    "technologies", "my_contribution", "team_size", "my_role",
    "outcomes", "verified_metrics", "github_url", "employment_id" }],
  "skills": [{ "skill_id", "name", "category", "years_experience", "proficiency",
    "professional_years", "project_years", "academic_years", "evidence_ids" }],
  "achievements": [{ "achievement_id", "title", "description", "category", "date", "issuer", "verification_url" }],
  "work_authorization": [{ "country", "citizenship", "authorization_status", "current_visa_type",
    "visa_expiry", "sponsorship_required", "sponsorship_details", "permanent_residency" }],
  "preferences": { "remote_preference", "hybrid_preference", "onsite_preference",
    "willing_to_relocate", "willing_to_travel", "preferred_locations", "timezone_flexible",
    "preferred_job_types", "employment_types", "desired_job_titles", "preferred_industries",
    "company_size_preference", "current_ctc", "expected_ctc", "expected_hourly_rate",
    "currency", "salary_negotiable", "salary_period", "notice_period_days",
    "serving_notice_period", "available_immediately", "earliest_start" },
  "application_preferences": { "work_authorization_country", "requires_sponsorship",
    "willing_to_relocate", "salary_expectation", "confirm_information_accuracy",
    "marketing_communications", "job_source", "employee_referral", "interest_level" },
  "known_conflicts": [{ "field", "profile_value", "knowledge_value", "severity", "resolution", "clar_id" }]
}
```

**Principles:**
1. **Explicit separation** — current ≠ permanent ≠ college ≠ birth location
2. **Country-specific auth** — work_authorization array per country
3. **Null for unknown** — no 0.0 placeholders for salary
4. **Experience typed** — FULL_TIME, INTERNSHIP, FREELANCE, ACADEMIC, etc.
5. **Conflicts tracked** — `known_conflicts` array with CLAR-IDs

---

## B. Candidate Facts Ledger (`config/facts.json`)

**Role:** Atomic facts with full provenance for audit trail.

**Schema:** Each fact has:
```json
{
  "fact_id": "education.cgpa",
  "value": 7.46,
  "value_type": "float",
  "provenance": {
    "source": "verified_profile|cv|user|derived|llm_inferred",
    "confidence": 1.0,
    "created_at": "2026-09-06T12:37:42Z",
    "updated_at": "2026-09-12T09:28:13Z",
    "verified_at": "2026-09-06T12:37:42Z",
    "verified_by": "user|candidate|system",
    "derivation_rule": null,
    "editable": false
  },
  "version": 1,
  "status": "active|needs_clarification|conflict|expired|revoked",
  "valid_from": "2026-01-01",
  "valid_to": null,
  "supersedes": null,
  "clarification_id": "CLAR-0001"
}
```

**Fact Statuses:**
- `VERIFIED` — Independently confirmed
- `USER_CONFIRMED` — Candidate explicitly confirmed
- `CV_SUPPORTED` — In resume/CV
- `SELF_REPORTED` — Candidate claim
- `DERIVED` — Computed from other facts
- `INFERRED` — LLM inferred (flagged)
- `UNKNOWN` — No information
- `CONTRADICTORY` — Multiple sources disagree
- `EXPIRED` — Time-bounded fact expired
- `REVOKED` — Explicitly withdrawn

**Key Difference from Profile:** Facts Ledger is **append-only** with versioning. Profile is **current state**.

---

## C. Evidence Repository (Runtime, Built from Profile)

**Role:** Queryable evidence for answer generation.

**Schema:** `EvidenceRecord` (`apps/candidate_intelligence/evidence/schemas.py`)

**Entity Types:**
- `EMPLOYMENT` — Jobs, internships, freelance
- `PROJECT` — Personal, academic, work projects
- `EDUCATION` — Degrees, certifications
- `SKILL` — Technical skills with experience breakdown
- `ACHIEVEMENT` — Awards, publications, leadership
- `CERTIFICATION` — Formal certifications
- `WORK_AUTHORIZATION` — Per-country auth status
- `PREFERENCE` — Work preferences
- `APPROVED_ANSWER` — Approved answer evidence

**Verification Levels:**
- `VERIFIED` — Third-party confirmed (offer letter, cert, public URL)
- `CV_SUPPORTED` — In resume
- `SELF_REPORTED` — Candidate claim
- `UNVERIFIED` — No verification
- `CONFLICT` — Sources disagree
- `UNKNOWN` — Not assessed

---

## D. Question Memory (`config/knowledge.json`)

**Role:** Observed application questions + approved answer templates.

**Schema:** Per canonical question:
```json
{
  "canonical_question_id": "python_experience",
  "question": "Describe your Python experience.",
  "answer": "2 years professional, plus project experience...",
  "source": "profile|user|approved",
  "confidence": 0.9,
  "semantic_key": "python_experience",
  "answer_status": "answered|unanswered|needs_clarification",
  "category": "technical_experience",
  "subcategory": "programming_language",
  "semantic_terms": ["python_experience", "experience with python", ...],
  "aliases": ["Describe your Python experience.", "Outline your Python experience..."],
  "keywords": ["python", "experience", "software", ...]
}
```

**Rules:**
1. **Raw question preserved** — Never modify original application question
2. **Canonical ID stable** — `python_experience` not `python_experience_v2`
3. **Aliases = candidate mappings** — Not proof of equivalence
4. **One alias → one canonical per context** — Disambiguate by country, job_family, field_type
5. **No auto-approval** — LLM aliases require human review
6. **Categories normalized** — See `knowledge_memory_audit.md` for taxonomy

---

## Data Flow Rules

### Load Order (Priority)
1. **config/profile.json** — Master profile (authoritative)
2. **config/facts.json** — Atomic facts (provenance, conflicts)
3. **config/knowledge.json** — Question memory (aliases, approved answers)
4. **Django ApplicantFact models** — Runtime facts (future)

### Conflict Resolution
| Conflict | Resolution |
|----------|------------|
| Profile vs Facts | Profile wins for structure; Facts wins for provenance |
| Profile vs Knowledge | Profile wins for current state; Knowledge for historical Q&A |
| Facts vs Knowledge | Facts wins for atomic values; Knowledge for question context |
| Unresolved | Record in `known_conflicts` with CLAR-ID; do not auto-resolve |

### Migration Rules
1. **Idempotent** — Re-run safe
2. **Backed up** — Timestamped backups before migration
3. **Audited** — Every change logged with CLAR-ID
4. **Non-destructive** — Conflicts preserved, not resolved

---

## What Each Layer Does NOT Do

| Layer | Does NOT |
|-------|----------|
| **Master Profile** | Store raw application questions, aliases, or LLM inferences |
| **Facts Ledger** | Store narrative answers, templates, or question classifications |
| **Evidence Repo** | Store approved answers (separate memory) |
| **Question Memory** | Redefine candidate fact values (references only) |

---

## Access Patterns

```python
# 1. Get structured candidate data
from apps.candidate_intelligence import load_candidate_profile
profile = load_candidate_profile()
profile.identity.full_name
profile.get_work_authorization("United States")

# 2. Get atomic fact with provenance
from apps.candidate_intelligence.profile.loader import ProfileLoader
loader = ProfileLoader()
facts = loader._load_json("/path/to/facts.json")
facts["education.cgpa"]["provenance"]

# 3. Get evidence for answer generation
from apps.candidate_intelligence.retrieval.retriever import EvidenceRetriever, create_evidence_repository
repo = create_evidence_repository(profile)
retriever = EvidenceRetriever(repo)
packet = retriever.retrieve(...)

# 4. Get approved answer for reuse
from apps.candidate_intelligence.memory.approved_answers import ApprovedAnswerMemory
memory = ApprovedAnswerMemory()
approved = memory.find_applicable("python_experience", job_family="backend_engineering", seniority="mid")

# 5. Get question classification
from apps.candidate_intelligence.adapters.ws1_adapters import ClassifiedQuestionFixtureAdapter
adapter = ClassifiedQuestionFixtureAdapter.create_standard_application()
questions = adapter.get_questions_by_category("TECHNICAL_EXPERIENCE")
```

---

## Validation Gates

Before any answer is generated:
- [ ] Master profile loads without errors
- [ ] Facts ledger provenance complete
- [ ] Evidence repository built with ≥1 record per employment/project
- [ ] Knowledge aliases validated (no cross-category contamination)
- [ ] Work authorization country-specific (no global flags)
- [ ] No credentials in any config file
- [ ] Salary fields null (not 0) when unknown
- [ ] Current address ≠ Permanent address in profile
- [ ] Known conflicts have CLAR-IDs

---

## File Locations

| Layer | File | Backup Location |
|-------|------|-----------------|
| Master Profile | `config/profile.json` | `data/backups/profile.json.YYYYMMDD_HHMMSS` |
| Facts Ledger | `config/facts.json` | `data/backups/facts.json.YYYYMMDD_HHMMSS` |
| Question Memory | `config/knowledge.json` | `data/backups/knowledge.json.YYYYMMDD_HHMMSS` |
| Approved Answers | `data/approved_answers.jsonl` | `data/backups/approved_answers.jsonl.YYYYMMDD_HHMMSS` |
| Migration Logs | `data/migrations/` | — |
