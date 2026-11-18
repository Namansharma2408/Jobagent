# Target Architecture

**Date**: 2026-11-03
**Version**: 1.0
**Status**: DRAFT - For Wave 1 Review
**Purpose**: Define the target architectural layers and boundaries for JobAgent refactoring.

---

## 1. Architectural Principles

1. **Platform Autonomy**: Each platform (LinkedIn, Wellfound, Indeed) owns its DOM logic, selectors, workflow, and session management completely.
2. **Layer Separation**: Data → Intelligence → Application → Platform, with strict dependency direction.
3. **Shared Semantics Only**: Common contracts exist only at semantic boundaries (JobContext, Question, Answer), never at DOM level.
4. **Capability-Based Integration**: Platforms declare capabilities; orchestrator uses capabilities, not assumptions.
5. **No Universal Form Engine**: Each platform handles its own form scanning/filling. Shared form utilities are opt-in.
6. **Fail-Closed by Default**: All automation requires explicit opt-in. Safety gates are non-negotiable.
7. **Schema Versioning**: All persisted objects carry explicit schema versions (per CL-007).

---

## 2. Target Layer Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                    ENTRY POINTS                                     │
│  main.py (CLI) ◄── manage.py (Django) ◄── scripts/* (specialized runners)          │
└─────────────────────────────────────────────────────────────────────────────────────┘
                                              │
                                              ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              APPLICATION ORCHESTRATION                              │
│  apps/application/orchestration/                                                    │
│  - WorkflowOrchestrator (coordinates, doesn't dictate platform internals)           │
│  - PlatformSelector (capability-based)                                              │
│  - ApplicationLifecycle (state machine at workflow boundary)                        │
│  - ReviewCoordinator (HITL)                                                         │
│  - SubmissionPolicy (safety gates)                                                  │
│  - RetryCoordinator (pacing integration)                                            │
│  - IdempotencyCoordinator                                                           │
│  - OutcomePersister (audit trail)                                                   │
└─────────────────────────────────────────────────────────────────────────────────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
┌─────────────────────────────┐ ┌─────────────────────────┐ ┌─────────────────────────┐
│      DATA LAYER             │ │   INTELLIGENCE LAYER    │ │  PLATFORM ADAPTERS      │
│  apps/data/                 │ │  apps/intelligence/     │ │  apps/platforms/        │
│  - repositories/            │ │  - job/                 │ │  - linkedin/            │
│  - persistence/             │ │  - questions/           │ │  - wellfound/           │
│  - models/                  │ │  - candidate/           │ │  - indeed/              │
│  - migrations/              │ │  - retrieval/           │ │  - ats/                 │
│  - serialization/           │ │  - answering/           │ │      - greenhouse/      │
│                             │ │  - validation/          │ │      - lever/           │
│  DEPENDENCIES:              │ │  - memory/              │ │      - ashby/           │
│  - Domain contracts only    │ │  - experience/          │ │      - workday/         │
│  - Standard library         │ │  - resume/              │ │      - generic/         │
│                             │ │  - providers/           │ │                         │
│  NEVER imports:             │ │                         │ │  DEPENDENCIES:          │
│  - Playwright               │ │  DEPENDENCIES:          │ │  - Domain contracts     │
│  - Browser pages            │ │  - Domain contracts     │ │  - Intelligence svcs    │
│  - Platform DOM             │ │  - Data repo interfaces │ │  - Application svcs     │
│  - Ollama                   │ │  - LLM provider iface   │ │  - Own infrastructure   │
│  - Intelligence impl        │ │                         │ │                         │
│  - Application impl         │ │  NEVER imports:         │ │  NEVER imports:         │
│  - Platforms                │ │  - Playwright           │ │  - Other platform DOM   │
│                             │ │  - Browser pages        │ │  - Shared form engine   │
│                             │ │  - Platform DOM         │ │                         │
└─────────────────────────────┘ └─────────────────────────┘ └─────────────────────────┘
                    │                         │                         │
                    └─────────────────────────┼─────────────────────────┘
                                              ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                          INFRASTRUCTURE / SHARED SERVICES                           │
│  apps/infrastructure/                                                               │
│  - browser/ (lifecycle, storage, neutral utilities)                                │
│  - llm/ (provider abstraction: Ollama, Mistral, OpenRouter, OpenCode)              │
│  - filesystem/ (safe paths, atomic writes)                                          │
│  - logging/ (structured, PII-redacted)                                             │
│  - monitoring/ (metrics, health, tracing)                                           │
│  - config/ (centralized, validated)                                                 │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Layer Definitions

### 3.1 Data Layer (`apps/data/`)

**Purpose**: Canonical data models, persistence, repository interfaces.

**Responsibilities**:
- Candidate identity, profile, employment, education, skills, projects, work authorization, preferences
- Job records, JobContext persistence
- Application records, question observations, answer records
- Resume artifact metadata
- Workflow audit records
- Schema version management

**Exports**:
- Repository interfaces (protocols/ABCs)
- Domain models (Pydantic/Django)
- Serialization/deserialization
- Migration scripts

**Forbidden Imports**: Playwright, browser pages, platform DOM, Ollama, intelligence implementations, application logic, platform adapters.

### 3.2 Intelligence Layer (`apps/intelligence/`)

**Purpose**: Platform-independent semantic interpretation, evidence-grounded decisions.

**Responsibilities**:
- Job description interpretation → JobContext
- Job classification, requirement extraction
- Question classification, candidate fact mapping
- Evidence retrieval from candidate profile
- Answer strategy selection (DIRECT_RETRIEVAL, CALCULATED, TEMPLATE_GENERATION, LLM_GENERATION, HUMAN_REVIEW, APPROVED_REUSE)
- Answer generation with validation
- Approved answer memory
- Resume evidence selection and relevance analysis
- Candidate-job compatibility assessment

**Exports**:
- Input/output schemas (JobContext, ClassifiedQuestion, ValidatedAnswer, etc.)
- Service interfaces (JobIntelligenceService, QuestionIntelligenceService, CandidateIntelligenceService)
- Provider interface for LLMs

**Forbidden Imports**: Playwright, browser pages, platform DOM, platform selectors, platform workflow modules.

**LLM Access**: Only through explicit `LLMProvider` abstraction (configurable: Ollama, Mistral, etc.)

### 3.3 Application Layer (`apps/application/`)

**Purpose**: Workflow coordination, policy enforcement, lifecycle orchestration.

**Responsibilities**:
- Application lifecycle coordination (discovered → applied/failed/blocked)
- Platform adapter selection via capabilities
- Application identity management (Django Application PK)
- Human review coordination (HITL)
- Submission policy enforcement (approval gates, dry-run, unknown state)
- Retry/backoff coordination (via pacing)
- Idempotency coordination
- Outcome persistence (via data repositories)
- Resume artifact coordination
- Audit trail

**Exports**:
- Platform capability interfaces (ports)
- Application service interfaces
- Workflow event contracts
- Policy interfaces

**Forbidden Imports**: Platform DOM, CSS selectors, browser page implementations, platform-specific page objects.

### 3.4 Platform Adapters (`apps/platforms/`)

**Purpose**: Platform-native automation with semantic intelligence integration.

**Each Platform Owns**:
- Session handling (browser lifecycle, auth, cookies)
- Navigation (search, job detail, application entry)
- Job discovery (SERP parsing, pagination)
- Job detail extraction (JD, metadata)
- Application flow detection (native vs external ATS)
- Form scanning (platform-specific DOM)
- Question extraction (raw DOM → semantic question)
- Control mapping (semantic answer → platform control)
- Application state machine (platform-native)
- Field mapping (platform-specific)
- Failure handling (platform-specific)
- Pacing/rate limits (platform-specific)
- Outcome detection (platform-specific)
- Audit events (platform-specific)

**Shared Dependencies** (via interfaces only):
- Domain contracts (JobContext, ClassifiedQuestion, ValidatedAnswer)
- Intelligence services (via interfaces)
- Application services (via interfaces)
- Infrastructure (browser lifecycle, LLM provider, logging)

**Forbidden**: Importing other platforms' DOM modules, shared form engine, platform-specific code from other adapters.

---

## 4. Shared Contracts (Semantic Boundaries)

### 4.1 Job Input Contract

```python
# Provided by platform adapter
@dataclass
class JobObservation:
    platform: Platform  # LINKEDIN, WELLFOUND, INDEED, GREENHOUSE, LEVER, etc.
    native_job_id: str
    url: str
    extraction_timestamp: datetime
    raw_description: str
    structured_content: dict  # platform-specific
    platform_metadata: dict   # platform-specific extensions
    title: str | None
    company: str | None
    location: Location | None

# Produced by Job Intelligence Service
@dataclass
class JobContext:
    schema_version: str = "1.0"
    job_id: str
    title: str
    company: str
    location: Location
    work_mode: WorkMode
    employment_type: EmploymentType
    seniority: Seniority
    job_family: JobFamily
    experience: ExperienceRange
    skills: dict[SkillCategory, list[Skill]]
    legal: LegalRequirements
    compensation: CompensationRange | None
    extraction_confidence: float
    completeness: Completeness
    warnings: list[str]
    provenance: JobProvenance
```

### 4.2 Question Input Contract

```python
# Provided by platform adapter
@dataclass
class RawQuestion:
    platform: Platform
    native_field_id: str
    question_text: str
    field_type: FieldType
    options: list[QuestionOption]  # exact DOM values
    required: bool
    source_page: int
    source_step: int
    dom_snapshot_ref: str | None
    platform_metadata: dict

# Produced by Question Intelligence Service
@dataclass
class ClassifiedQuestion:
    schema_version: str = "1.0"
    question_id: str
    canonical_question: str
    category: QuestionCategory
    subcategory: QuestionSubcategory
    criticality: Criticality  # KNOCKOUT, REQUIRED, IMPORTANT, DEMOGRAPHIC, OPTIONAL
    answer_type: AnswerType
    profile_key: str | None
    profile_key_confidence: float
    job_context_dependency: bool
    options: list[QuestionOption]
    validation_rules: list[ValidationRule]
    knockout_values: list[str]
    evidence_requirement: EvidenceRequirement
    classification_method: ClassificationMethod
    confidence: float
    reasoning: str
```

### 4.3 Answer Output Contract

```python
# Produced by Candidate Intelligence Service
@dataclass
class ValidatedAnswer:
    schema_version: str = "1.0"
    question_id: str
    answer_text: str
    answer_value: Any  # JSON-serializable
    selected_options: list[str]
    answer_strategy: AnswerStrategy
    evidence_ids: list[str]
    supported_claims: list[str]
    confidence: float
    validation_status: ValidationStatus  # READY, READY_WITH_REVIEW, NEEDS_HUMAN_REVIEW, INSUFFICIENT_EVIDENCE, BLOCKED
    validation_errors: list[str]
    requires_human_review: bool
    review_reason: str | None
    risk_level: RiskLevel
```

### 4.4 Application Outcome Contract

```python
# Produced by platform adapter
@dataclass
class ApplicationOutcome:
    schema_version: str = "1.0"
    platform: Platform
    native_application_id: str | None
    job_id: str
    application_id: int  # Django PK
    workflow_events: list[WorkflowEvent]
    final_state: ApplicationFinalState  # SUBMITTED, UNKNOWN_SUBMISSION_STATE, NEEDS_REVIEW, FAILED, BLOCKED, SKIPPED
    fill_verification: FillVerificationResult
    submission_verification: SubmissionVerificationResult | None
    errors: list[PlatformError]
    platform_extensions: dict  # platform-specific diagnostics
```

---

## 5. Capability Model

```python
@dataclass
class PlatformCapabilities:
    platform: Platform
    job_discovery: bool
    job_detail_extraction: bool
    native_application: bool
    external_ats_handoff: bool
    form_scanning: bool
    resume_upload: bool
    human_review: bool
    application_status_verification: bool
    # Platform-specific capabilities
    linkedin_easy_apply: bool = False
    wellfound_modal_flow: bool = False
    indeed_authorized_browser: bool = False
    indeed_authorized_apply: bool = False
```

**Usage**: Orchestrator queries capabilities, doesn't assume all platforms support everything.

---

## 6. Directory Structure (Logical)

```
JobAgent/
├── apps/
│   ├── data/
│   │   ├── domain/
│   │   │   ├── candidate/
│   │   │   ├── jobs/
│   │   │   ├── applications/
│   │   │   ├── evidence/
│   │   │   └── contracts/
│   │   ├── repositories/
│   │   ├── persistence/
│   │   ├── models/
│   │   ├── migrations/
│   │   └── serialization/
│   │
│   ├── intelligence/
│   │   ├── job/
│   │   ├── questions/
│   │   ├── candidate/
│   │   ├── retrieval/
│   │   ├── answering/
│   │   ├── validation/
│   │   ├── memory/
│   │   ├── experience/
│   │   ├── resume/
│   │   └── providers/
│   │
│   ├── application/
│   │   ├── orchestration/
│   │   ├── lifecycle/
│   │   ├── policies/
│   │   ├── services/
│   │   ├── review/
│   │   └── submission/
│   │
│   ├── platforms/
│   │   ├── linkedin/
│   │   │   ├── session/
│   │   │   ├── discovery/
│   │   │   ├── extraction/
│   │   │   ├── dom/
│   │   │   ├── forms/
│   │   │   ├── execution/
│   │   │   ├── workflow/
│   │   │   ├── policies/
│   │   │   └── tests/
│   │   │
│   │   ├── wellfound/
│   │   │   ├── session/
│   │   │   ├── discovery/
│   │   │   ├── extraction/
│   │   │   ├── dom/
│   │   │   ├── forms/
│   │   │   ├── execution/
│   │   │   ├── workflow/
│   │   │   ├── policies/
│   │   │   └── tests/
│   │   │
│   │   ├── indeed/
│   │   │   ├── session/
│   │   │   ├── authorization/
│   │   │   ├── discovery/
│   │   │   ├── extraction/
│   │   │   ├── dom/
│   │   │   ├── forms/
│   │   │   ├── execution/
│   │   │   ├── workflow/
│   │   │   ├── policies/
│   │   │   └── tests/
│   │   │
│   │   └── ats/
│   │       ├── greenhouse/
│   │       ├── lever/
│   │       ├── ashby/
│   │       ├── workday/
│   │       └── generic/
│   │
│   └── infrastructure/
│       ├── browser/
│       ├── llm/
│       ├── filesystem/
│       ├── logging/
│       └── monitoring/
│
├── config/
├── docs/
├── scripts/
├── tests/
└── README.md
```

---

## 7. Migration Strategy

### 7.1 Phase 1: Contract Definition (Wave 1)
- Define all shared contracts (schemas, interfaces, capability model)
- Freeze contracts - no changes without integration lead approval
- Version contracts independently from implementation

### 7.2 Phase 2: Layer Extraction (Wave 2)
- Extract Data Layer with repository interfaces
- Extract Intelligence Layer with service interfaces
- Create Application Layer skeleton with orchestration contracts
- Platform adapters prepare isolated implementations

### 7.3 Phase 3: Platform Implementation (Wave 3)
- Implement LinkedIn, Wellfound, Indeed independently
- Each owns complete DOM workflow
- Integrate with intelligence services via contracts
- No shared form engine

### 7.4 Phase 4: Integration (Wave 4)
- Connect layers via contracts
- Orchestrator uses platform capabilities
- End-to-end dry-run validation

### 7.5 Phase 5: Cleanup (Wave 5)
- Remove legacy shared form engine
- Remove duplicate classifiers
- Clean up configuration drift
- Archive obsolete artifacts

### 7.6 Phase 6: Validation (Wave 6)
- Architecture boundary tests
- Layer isolation tests
- Platform isolation tests
- Contract tests
- Full regression suite

---

## 8. Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Contract changes during implementation | Frozen contracts, change proposal process |
| Platform adapter breaks shared workflow | Platform owns workflow; orchestrator only coordinates at boundary |
| Intelligence layer needs platform context | JobContext/Question contracts include platform provenance |
| Performance regression | Benchmark each layer independently |
| Test gaps | New isolation tests + existing regression suite |

---

## 9. Acceptance Criteria

- [ ] Data Layer imports zero platform/browser/intelligence modules
- [ ] Intelligence Layer imports zero Playwright/platform DOM modules
- [ ] Application Layer imports zero platform DOM modules
- [ ] LinkedIn imports zero Wellfound/Indeed DOM modules
- [ ] Wellfound imports zero LinkedIn/Indeed DOM modules
- [ ] Indeed imports zero LinkedIn/Wellfound DOM modules
- [ ] All persisted objects have schema_version
- [ ] All contracts versioned independently
- [ ] Capability model used for platform selection
- [ ] No universal FormEngine in critical path
- [ ] Existing safety gates preserved
- [ ] All regression tests pass

---

**Status**: DRAFT - Awaiting Wave 1 review and approval by Principal Architect.
