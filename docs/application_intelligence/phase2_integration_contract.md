# Phase 2 Integration Contract — Candidate Intelligence & Application Intelligence

**Date:** 2026-11-03
**Version:** 1.0
**Status:** DRAFT — For parallel development coordination

---

## 1. Purpose

This document defines the integration contracts between two parallel workstreams:

| Workstream | Responsibility | Key Outputs |
|------------|----------------|-------------|
| **WS1: Job & Question Intelligence** | Job description extraction, JobContext, question extraction, normalization, classification, ontology | `JobContext`, `ClassifiedQuestionCollection`, `QuestionOntology` |
| **WS2: Candidate Intelligence & Answer Engine** (THIS) | Candidate evidence repository, retrieval, answer generation, validation, resume tailoring | `EvidencePacket`, `GeneratedAnswer`, `TailoredResume`, `AnswerAuditTrail` |

Both workstreams must operate independently and integrate via **versioned adapters** without blocking each other.

---

## 2. Schema Versioning

All schemas carry explicit versions. Consumers MUST check version compatibility.

```python
# Every schema includes:
class BaseSchema(BaseModel):
    schema_version: str = "1.0"  # MAJOR.MINOR
    schema_name: str

# Breaking changes = MAJOR version bump
# Additive changes = MINOR version bump
```

### Current Schema Versions (WS1)

| Schema | Version | Location |
|--------|---------|----------|
| `JobContext` | 1.0 | `apps/application_intelligence/context/schemas.py` |
| `JobLocation` | 1.0 | Same |
| `ExperienceRequirements` | 1.0 | Same |
| `TechnicalRequirements` | 1.0 | Same |
| `LegalEligibility` | 1.0 | Same |
| `CompanyInfo` | 1.0 | Same |
| `Compensation` | 1.0 | Same |
| `JobClassification` | 1.0 | Same |

### WS2 Schemas (To Be Created)

| Schema | Version | Location |
|--------|---------|----------|
| `CandidateProfile` | 1.0 | `apps/candidate_intelligence/profile/schemas.py` |
| `EvidenceRecord` | 1.0 | `apps/candidate_intelligence/evidence/schemas.py` |
| `EvidencePacket` | 1.0 | `apps/candidate_intelligence/retrieval/schemas.py` |
| `GeneratedAnswer` | 1.0 | `apps/candidate_intelligence/answering/schemas.py` |
| `AnswerValidationResult` | 1.0 | `apps/candidate_intelligence/validation/schemas.py` |
| `ApprovedAnswer` | 1.0 | `apps/candidate_intelligence/memory/schemas.py` |
| `TailoredResume` | 1.0 | `apps/application_intelligence/resume/schemas.py` |

---

## 3. Integration Points

### 3.1 WS1 → WS2: JobContext Consumption

**When:** After WS1 extracts and classifies a job posting
**What:** WS2 receives `JobContext` to drive evidence retrieval and answer generation

```python
# Adapter interface (WS2 implements)
class JobContextAdapter:
    """WS2's adapter for consuming WS1's JobContext."""

    def __init__(self, job_context: JobContext):
        self.job_context = job_context
        self._validate_version()

    def _validate_version(self):
        if not self.job_context.schema_version.startswith("1."):
            raise VersionMismatchError(f"Unsupported JobContext version: {self.job_context.schema_version}")

    # Extraction helpers for answer generation
    def get_required_skills(self) -> list[str]:
        return [s.name for s in self.job_context.technical.required_skills()]

    def get_preferred_skills(self) -> list[str]:
        return [s.name for s in self.job_context.technical.preferred_skills()]

    def get_experience_requirements(self) -> dict:
        return {
            "minimum_years": self.job_context.experience.minimum_years,
            "maximum_years": self.job_context.experience.maximum_years,
            "description": self.job_context.experience.experience_description,
            "domain": self.job_context.experience.domain_experience,
        }

    def get_location_requirements(self) -> dict:
        return {
            "country": self.job_context.location.country,
            "city": self.job_context.location.city,
            "work_mode": self.job_context.location.work_mode.value,
            "remote_eligibility": self.job_context.location.remote_eligibility.value,
            "relocation": self.job_context.location.relocation_requirements,
        }

    def get_legal_requirements(self) -> dict:
        return {
            "sponsorship_status": self.job_context.legal.sponsorship_status.value,
            "work_auth_requirements": [w.value for w in self.job_context.legal.work_authorization_requirements],
            "citizenship_restrictions": self.job_context.legal.citizenship_restrictions,
            "geographic_hiring": self.job_context.legal.geographic_hiring_restrictions,
        }

    def get_job_classification(self) -> dict:
        if not self.job_context.classification:
            return {}
        c = self.job_context.classification
        return {
            "job_family": c.job_family.value,
            "seniority": c.seniority.value,
            "employment_type": c.employment_type.value,
            "domain": c.domain,
            "technical_specialization": c.technical_specialization,
        }
```

**Compatibility Handling:**
- If `JobContext` missing fields → WS2 uses `missing_fields` list from JobContext to request clarification
- If `JobContext.completeness == "minimal"` → WS2 flags for human review before generating answers
- WS2 NEVER modifies JobContext — read-only consumption

---

### 3.2 WS1 → WS2: ClassifiedQuestion Consumption

**When:** After WS1 extracts and classifies application form questions
**What:** WS2 receives classified questions to generate answers

```python
# Expected WS1 output (to be defined by WS1)
class ClassifiedQuestion(BaseModel):
    schema_version: str = "1.0"
    question_id: str                          # Stable ID within application
    canonical_question_id: str                # Ontology ID (e.g., "python_experience")
    original_question: str                    # Raw question text
    field_kind: str                           # "text", "select", "radio", "checkbox", "textarea", "number", "date"
    required: bool
    options: list[str] = []                   # For select/radio/checkbox
    max_length: int | None = None             # Character/word limit

    # Classification (from WS1 ontology)
    category: str                             # e.g., "TECHNICAL_EXPERIENCE", "PROFESSIONAL_EXPERIENCE"
    subcategory: str                          # e.g., "PROGRAMMING_LANGUAGE", "BACKEND_DEVELOPMENT"
    risk_level: str                           # "LOW", "MEDIUM", "HIGH", "LEGAL"
    evidence_required: list[str]              # Evidence types needed
    answer_type: str                          # "FACTUAL", "NARRATIVE", "OPTION_SELECTION", "CALCULATED"

    # Context
    job_context_version: str                  # JobContext schema version used
    form_section: str | None = None
    form_step: int | None = None

class ClassifiedQuestionCollection(BaseModel):
    schema_version: str = "1.0"
    application_id: str
    job_context_id: str
    questions: list[ClassifiedQuestion]
    extracted_at: datetime
```

**WS2 Adapter:**

```python
class ClassifiedQuestionAdapter:
    """WS2's adapter for consuming WS1's classified questions."""

    def __init__(self, collection: ClassifiedQuestionCollection):
        self.collection = collection
        self._validate_version()

    def _validate_version(self):
        if not self.collection.schema_version.startswith("1."):
            raise VersionMismatchError(f"Unsupported question collection version: {self.collection.schema_version}")

    def get_questions_by_category(self, category: str) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.category == category]

    def get_high_risk_questions(self) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.risk_level in ("HIGH", "LEGAL")]

    def get_questions_needing_evidence(self, evidence_type: str) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if evidence_type in q.evidence_required]
```

---

### 3.3 WS2 → WS1: Answer Output (for Form Filling)

**When:** WS2 generates verified answers
**What:** WS1's form filler consumes structured answers

```python
class VerifiedAnswer(BaseModel):
    """Answer ready for form entry. Produced by WS2, consumed by WS1 form executor."""
    schema_version: str = "1.0"
    question_id: str                          # Matches ClassifiedQuestion.question_id
    canonical_question_id: str

    # The answer
    answer_text: str                          # For text/textarea fields
    answer_value: str | int | float | bool | list[str]  # Typed value for programmatic entry
    selected_options: list[str] = []          # For select/radio/checkbox (must match available options)

    # Metadata
    answer_strategy: str                      # "DIRECT_RETRIEVAL", "CALCULATED", "APPROVED_REUSE", "TEMPLATE", "LLM_GENERATION", "HUMAN_REVIEW"
    evidence_ids: list[str]                   # EvidenceRecord IDs supporting this answer
    confidence: float                         # 0.0 - 1.0
    validation_status: str                    # "READY", "READY_WITH_REVIEW", "NEEDS_HUMAN_REVIEW", "BLOCKED", "INSUFFICIENT_EVIDENCE"

    # Traceability
    generated_at: datetime
    generator_version: str                    # WS2 component version
    prompt_version: str | None = None         # If LLM used
    model_used: str | None = None             # Ollama model

    # Human review
    requires_human_review: bool = False
    review_reason: str | None = None
    human_approved: bool = False
    human_approved_at: datetime | None = None
    human_approved_by: str | None = None
```

---

## 4. Data Flow Contracts

### 4.1 Complete Flow

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│   WS1: Job      │     │   WS2: Evidence  │     │   WS2: Answer       │
│   Intelligence  │────▶│   Retrieval      │────▶│   Generation        │
│                 │     │                  │     │                     │
│ JobContext      │     │ EvidencePacket   │     │ GeneratedAnswer     │
│ ClassifiedQs    │     │                  │     │ VerifiedAnswer      │
└─────────────────┘     └──────────────────┘     └──────────┬──────────┘
                                                             │
                                              ┌──────────────▼──────────────┐
                                              │   WS2: Validation         │
                                              │                           │
                                              │ AnswerValidationResult    │
                                              └──────────────┬────────────┘
                                                             │
                                              ┌──────────────▼──────────────┐
                                              │   WS1: Form Executor      │
                                              │   (fills VerifiedAnswer)  │
                                              └───────────────────────────┘
```

### 4.2 EvidencePacket Contract

```python
class EvidencePacket(BaseModel):
    """Retrieved evidence for a single question. Produced by WS2 retriever."""
    schema_version: str = "1.0"
    question_id: str
    canonical_question_id: str

    retrieved_evidence: list[RetrievedEvidence]
    missing_evidence: list[MissingEvidence]
    retrieval_strategy: str  # "CATEGORY_FILTER", "KEYWORD", "SKILL_MATCH", "SEMANTIC", "HYBRID"
    retrieval_status: str    # "SUCCESS", "PARTIAL", "NO_EVIDENCE", "ERROR"

    # For debugging
    total_candidates: int
    filtered_count: int
    retrieval_latency_ms: int

class RetrievedEvidence(BaseModel):
    evidence_id: str                    # Stable ID from EvidenceRecord
    evidence_type: str                  # "EMPLOYMENT", "PROJECT", "EDUCATION", "SKILL", "ACHIEVEMENT", "APPROVED_ANSWER"
    entity_name: str                    # e.g., "Ecera Systems", "Causal AI Project"
    relevance: str                      # "HIGH", "MEDIUM", "LOW"
    supporting_facts: list[str]         # Atomic claims from this evidence
    source: str                         # "profile", "cv", "knowledge_base", "approved_answer"
    verification_status: str            # "VERIFIED", "UNVERIFIED", "CV_SUPPORTED"
    date_range: str | None = None       # When this experience occurred
    technologies: list[str] = []        # Relevant technologies

class MissingEvidence(BaseModel):
    evidence_type: str
    description: str
    reason: str                         # "NOT_IN_PROFILE", "DATE_UNKNOWN", "UNVERIFIED"
    suggested_action: str               # "ASK_CANDIDATE", "SKIP", "USE_DEFAULT"
```

---

## 5. Compatibility Adapters

### 5.1 WS1 Not Ready? — WS2 Fixtures

WS2 development must not block on WS1. WS2 will implement **fixture adapters** that simulate WS1 outputs:

```python
# apps/candidate_intelligence/adapters/ws1_fixtures.py
class JobContextFixtureAdapter(JobContextAdapter):
    """Fixture adapter for development when WS1 JobContext unavailable."""

    @staticmethod
    def create_backend_engineer_job() -> JobContextAdapter:
        # Returns a realistic JobContext for a backend role
        ...

    @staticmethod
    def create_ai_engineer_job() -> JobContextAdapter:
        ...

    @staticmethod
    def create_fullstack_job() -> JobContextAdapter:
        ...

class ClassifiedQuestionFixtureAdapter(ClassifiedQuestionAdapter):
    """Fixture adapter for development when WS1 questions unavailable."""

    @staticmethod
    def create_standard_application() -> ClassifiedQuestionAdapter:
        # Returns typical application questions: name, experience, skills, sponsorship, etc.
        ...
```

### 5.2 Version Negotiation

```python
def negotiate_version(consumer_version: str, producer_version: str) -> bool:
    """Check if versions are compatible (same MAJOR)."""
    consumer_major = int(consumer_version.split(".")[0])
    producer_major = int(producer_version.split(".")[0])
    return consumer_major == producer_major

# Usage in adapters:
if not negotiate_version(self.job_context.schema_version, "1.0"):
    raise VersionMismatchError(...)
```

---

## 6. Database Migration Coordination

### 6.1 WS1 Migrations (Job Intelligence)

| Migration | Table | Description |
|-----------|-------|-------------|
| `0001_initial` | `application_jobcontext` | JobContext JSON storage |
| `0002_question_classification` | `application_questionclassification` | ClassifiedQuestion storage |

### 6.2 WS2 Migrations (Candidate Intelligence) — ISOLATED

| Migration | Table | Description |
|-----------|-------|-------------|
| `0001_initial` | `candidate_profile` | CandidateProfile |
| `0002_evidence` | `candidate_evidence` | EvidenceRecord |
| `0003_answers` | `candidate_generatedanswer` | GeneratedAnswer |
| `0004_memory` | `candidate_approvedanswer` | ApprovedAnswer |
| `0005_resume` | `application_tailoredresume` | TailoredResume |

**Rules:**
- WS2 migrations use separate Django app: `candidate_intelligence`
- No foreign keys to WS1 tables (only `job_id`/`application_id` as CharField)
- Migrations can be applied independently
- No `RunSQL` that touches WS1 tables

---

## 7. Testing Contracts

### 7.1 WS2 Unit Test Fixtures (WS1 Independent)

```python
# tests/fixtures/ws1_mock.py
@pytest.fixture
def mock_job_context() -> JobContextAdapter:
    return JobContextFixtureAdapter.create_backend_engineer_job()

@pytest.fixture
def mock_classified_questions() -> ClassifiedQuestionAdapter:
    return ClassifiedQuestionFixtureAdapter.create_standard_application()
```

### 7.2 Integration Test Points

| Test | WS1 Dependency | WS2 Responsibility |
|------|----------------|---------------------|
| Evidence retrieval accuracy | JobContext schema | Retrieval engine |
| Answer generation quality | ClassifiedQuestion schema | Answer orchestrator |
| Option mapping correctness | Field options in ClassifiedQuestion | Option validator |
| Resume tailoring relevance | JobContext technical requirements | Resume tailor |

---

## 8. Communication Protocol

### 8.1 Shared Definitions (In This Document)

- Schema versions
- Field names and types
- Enum values (categories, risk levels, strategies)
- Error codes

### 8.2 Change Notification

When either workstream modifies a schema:
1. Bump version (MINOR for additive, MAJOR for breaking)
2. Update this document
3. Notify other workstream via GitHub issue/PR
4. Provide migration path (adapter update)

### 8.3 Breaking Change Examples

| Change | Version Impact | Adapter Action |
|--------|----------------|----------------|
| Add optional field to JobContext | MINOR | No adapter change needed |
| Rename `JobContext.technical` → `JobContext.skills` | MAJOR | Adapter must handle both |
| Change `ClassifiedQuestion.category` enum values | MAJOR | Adapter must map old→new |
| Remove `JobContext.classification` | MAJOR | WS2 must handle missing gracefully |

---

## 9. Current Status

| Component | WS1 Status | WS2 Status | Integration Ready |
|-----------|------------|------------|-------------------|
| JobContext schema | ✅ Defined (v1.0) | 🔄 Building adapter | After WS2 adapter |
| JobContext extraction | 🔄 In progress | — | N/A |
| Job classification | 🔄 In progress | — | N/A |
| Question extraction | 🔄 In progress | — | N/A |
| Question classification | 🔄 In progress | — | N/A |
| Question ontology | 🔄 In progress | — | N/A |
| CandidateProfile schema | — | 📋 Planned | Independent |
| EvidenceRecord schema | — | 📋 Planned | Independent |
| EvidenceRetrieval | — | 📋 Planned | Needs JobContext |
| AnswerGeneration | — | 📋 Planned | Needs ClassifiedQuestions |
| AnswerValidation | — | 📋 Planned | Independent |
| ApprovedAnswerMemory | — | 📋 Planned | Independent |
| ResumeTailoring | — | 📋 Planned | Needs JobContext |

---

## 10. Appendix: Enum Value Catalogs

### 10.1 Question Categories (WS1 Ontology — WS2 Consumes)

```
PERSONAL_INFO           # Name, contact, DOB
LOCATION                # Current city, relocation, remote preference
EDUCATION               # Degree, university, CGPA, graduation
PROFESSIONAL_EXPERIENCE # Employment history, roles, responsibilities
TECHNICAL_EXPERIENCE    # Skills, technologies, years per skill
PROJECT_EXPERIENCE      # Projects, contributions, outcomes
BEHAVIORAL              # STAR questions, challenges, teamwork
MOTIVATION              # Why company, why role, career goals
WORK_AUTHORIZATION      # Citizenship, visa, sponsorship, work permit
COMPENSATION            # Salary expectations, notice period
PREFERENCES             # Job type, team, industry, company size
LEGAL_DECLARATION       # Background check, non-compete, accuracy confirmation
DEMOGRAPHICS            # Gender, ethnicity, veteran, disability (optional)
```

### 10.2 Question Subcategories (WS1 Ontology)

```
# TECHNICAL_EXPERIENCE
PROGRAMMING_LANGUAGE
FRAMEWORK
DATABASE
CLOUD_PLATFORM
INFRASTRUCTURE
DEVOPS
ARCHITECTURE
TOOLS
METHODOLOGY

# PROFESSIONAL_EXPERIENCE
BACKEND_DEVELOPMENT
FRONTEND_DEVELOPMENT
FULL_STACK
AI_ML_ENGINEERING
DATA_ENGINEERING
DEVOPS_SRE
MOBILE_DEVELOPMENT
QA_TESTING
TECHNICAL_LEADERSHIP
PEOPLE_MANAGEMENT

# PROJECT_EXPERIENCE
PERSONAL_PROJECT
ACADEMIC_PROJECT
PROFESSIONAL_PROJECT
OPEN_SOURCE
FREELANCE_PROJECT

# WORK_AUTHORIZATION
CITIZENSHIP
VISA_STATUS
SPONSORSHIP_CURRENT
SPONSORSHIP_FUTURE
WORK_PERMIT
RELOCATION_AUTHORIZATION
```

### 10.3 Answer Strategies (WS2)

```
DIRECT_RETRIEVAL       # Profile fact lookup (name, email, etc.)
CALCULATED             # Deterministic computation (experience years)
APPROVED_REUSE         # Previously approved answer
TEMPLATE_GENERATION    # Structured template + evidence
LLM_GENERATION         # Ollama with evidence packet
HUMAN_REVIEW           # Escalate to candidate
```

### 10.4 Validation Statuses (WS2)

```
READY                  # Passed all checks, ready for form entry
READY_WITH_REVIEW      # Passed but flagged for human spot-check
NEEDS_HUMAN_REVIEW     # Requires candidate input before use
BLOCKED                # Failed validation, cannot use
INSUFFICIENT_EVIDENCE  # Not enough evidence to generate
```

---

## 11. Sign-Off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| WS1 Lead | — | — | — |
| WS2 Lead | — | — | — |
| Architecture Review | — | — | — |

*This contract is a living document. Update with each schema change.*
