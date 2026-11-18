# Candidate Intelligence and JD-Adaptive Resume Generation - Architecture Audit

## Implementation Progress (as of 2026-11-05)

### ✅ Phase 1: Repository Audit - COMPLETED
- Full repository audit completed and documented in this file.

### ✅ Phase 2: Candidate Profile Architecture - COMPLETED
**Implemented:**
- Enhanced `CandidateProfile` schema with versioning (`ProfileVersion` model)
- Added `add_version`, `get_current_version`, `previous_version`, `set_current_version` methods
- Made `IdentityInfo.first_name` and `last_name` optional (with defaults)
- Made `ContactInfo.email` optional (Optional[EmailStr])
- Enhanced `ProfileLoader` with PDF/DOCX/TXT ingestion pipeline:
  - `_ingest_pdf()` - Extracts text using pdfplumber
  - `_ingest_docx()` - Extracts text using python-docx
  - `_ingest_txt()` - Reads plain text files
  - `_parse_resume_file()` - Unified parsing entry point
  - `_parse_text_into_profile()` - Parses text using existing ResumeParser
  - `_merge_profiles()` - Merges parsed data with base profile (config sources take priority)
  - `ingest_resume_file()` - Main entry point that loads base profile, parses file, merges, creates version
- Added version tracking: each ingestion creates a new `ProfileVersion` snapshot
- All existing tests pass (test_profile_facts.py, test_role_classification.py, test_django_models.py, test_integration_flow.py)
- Knowledge graph rebuilt and validated

**Files Modified:**
- `apps/candidate_intelligence/profile/schemas.py` - Added ProfileVersion, versioning methods, optional fields
- `apps/candidate_intelligence/profile/loader.py` - Added ingestion pipeline, version management

---

## Repository Overview

### Existing Django Application Structure

The JobAgent repository is organized into multiple Django apps:

| App | Purpose |
|-----|---------|
| `apps.candidate_intelligence` | Candidate profile loading, evidence management, intelligence orchestrator |
| `apps.profile` | Django database models for applicant facts (ApplicantFact, etc.) |
| `apps.application_intelligence` | Resume tailoring, rendering, job matching |
| `apps.applications` | Application tracking (Application, ApplicationQuestion, UserQuestion) |
| `apps.jobboards` | Job discovery and board integration |
| `apps.browser` | Playwright-based web browsing |
| `apps.external_applications` | External application submission |
| `apps.authagent` | Authentication agent |

### Existing Database Architecture

- **Django `default` database** with tables: `profile_applicantfact`, `profile_applicantfacthistory`, `profile_factconflict`, `profile_questionstatus`, `profile_document`
- `ApplicantFact` model: key-value store with JSON transport, one canonical row per (applicant_id, canonical_key, context)
- `ProfileDocument` model: canonical document metadata, file bytes stored externally
- No dedicated tables for resumes, job analyses, or resume plans yet

### Existing Candidate/User Models

The candidate profile is loaded from three sources (in order of priority):
1. `config/profile.json` - Primary candidate data (name, contact, education, employment, skills, projects, achievements, preferences)
2. `config/facts.json` - Secondary facts source
3. `config/knowledge.json` - Knowledge base with answers to structured questions

The `ProfileLoader` in `apps/candidate_intelligence/profile/loader.py` merges these sources with conflict detection.

**Pydantic schemas** already exist in `apps/candidate_intelligence/profile/schemas.py`:
- `IdentityInfo`, `ContactInfo`, `LocationInfo`
- `EducationRecord`, `EmploymentRecord`, `ProjectRecord`, `SkillRecord`, `AchievementRecord`
- `WorkAuthorizationRecord`, `PreferencesRecord`, `ApplicationPreferencesRecord`
- `CandidateProfile` (root model)
- `ExperienceCalculation`

**Django models** in `apps/profile/models.py`:
- `ApplicantFact` - canonical facts store
- `ApplicantFactHistory` - audit trail
- `FactConflict` - unresolved conflicts
- `ProfileQuestionStatus` - questionnaire workflow state
- `ProfileDocument` - document metadata

### Existing Job Description Storage

- `Application` model (`apps/applications/models.py`): stores `job_description` as `TextField`
- `ApplicationQuestion` model: stores canonical keyed questions and answers for each application
- JD extraction pipeline in `apps/application_intelligence/context/`:
  - `jd_extractor.py` - Extracts structured JobContext from raw text (deterministic + LLM)
  - `job_classifier.py` - Classifies jobs into families, seniority, skills, etc.
  - `schemas.py` - Comprehensive JobContext, JobClassification, TechnicalRequirements, SkillRequirement models

**JD Extraction pipeline:**
1. Deterministic regex-based extraction (`apps/application_intelligence/context/parser.py`)
2. LLM extraction via Ollama for gaps
3. Normalization and validation
4. Evidence bundling

**Job classification categories** (from `JobFamily` enum):
`software_engineering`, `backend_engineering`, `frontend_engineering`, `full_stack_engineering`, `ai_engineering`, `ml_engineering`, `data_engineering`, `devops_sre`, `cloud_engineering`, `security_engineering`, `mobile_development`, `qa_testing`, `product_engineering`, `technical_support`, `data_science`, `engineering_management`, `other`

### Existing LLM Provider Abstraction

- Ollama-based local LLM via `apps/knowledge/resolution/ollama.py` (import path observed)
- JD extraction uses Ollama directly with `urllib.request`
- Configuration in `config/automation.yaml` for provider pacing, retry, circuit breaker
- No abstracted provider interface currently - Ollama is hardcoded

### Existing Question-Answering and Question Ontology

- `apps/profile/` has questionnaire workflow with `ProfileQuestionStatus` states
- `ApplicantFact` stores answers keyed by `canonical_key`
- `ProfileQuestionStatus` tracks: PENDING, ANSWERED, SKIPPED, RESOLVED_EXISTING, CONFLICT, INVALIDATED, EXPIRED
- `knowledge.json` contains extracted answers from previous questionnaire runs

### Existing Application Preparation and Submission Pipeline

- `apps/applications/management/commands/` with commands: `application_dry_run`, `application_submit`, `application_worker`, `approval_ledger`, `explore_applications`
- `Application.submit()` method (implicit through workflow)
- Readiness gate in `apps/applications/readiness.py`
- Submission state machine with: `discovered`, `ready`, `submitted`, `unknown_submission_state`
- Human approval via `approval_ledger`
- `--dry-run` and `--auto-submit` flags controlled by `JOBAGENT_ALLOW_SUBMIT`

### Existing File Storage Mechanisms

- `data/` directory for config, snapshots, backups
- `data/browser_profile/` (git-ignored) for persistent browser profile
- `config/resume.pdf` - Sample resume PDF
- Generated files stored in `data/resume.pdf` (observed)
- No structured resume storage in database

### Existing Logging and Error-Handling Conventions

- Standard Python `logging` throughout
- No centralized error handling framework
- Retry logic in pacing (`automation.yaml`) with maxAttempts=3, baseBackoffMs=30000
- Circuit breaker pattern in `automation.yaml`

### Existing Test Organization

- `tests/` directory at root
- `pytest.ini` with markers: `fast`, `integration`, `regression`, `soak`, `e2e`
- `conftest.py` assigns markers
- `make test-fast`, `make test-integration`, `make test-soak`, `make test-e2e`, `make test-full`
- Tests use `venv/bin/python`

### Existing Resume-Related Functionality

**Existing resume tailoring** (`apps/application_intelligence/resume/`):
- `ResumeTailor` - Creates tailored resume variants
- `ResumeRenderer` - Renders to PDF via LaTeX or HTML
- `ResumeVerifier` - Verifies PDF content
- `ResumeParser` - Parses master resume text
- `JobResumeMatcher` - Matches job requirements to resume
- `ResumeEvidenceSelector` - Selects evidence for tailoring
- `BulletOptimization`, `SectionTailoring`, `TailoredResume`, `ResumeVerificationReport` schemas

**Existing limitations:**
1. Tailoring is mostly reordering and simple bullet optimization (adding skills mentioned in JD)
2. No aggressive sentence-level rewriting according to JD language
3. Factual validation is basic (checks for invented companies/roles/technologies)
4. No evidence-first architecture - LLM can rewrite without constraints
5. No PDF validation (page count, ATS compatibility)
6. No two-page constraint enforcement
7. LaTeX template is expected but not yet supplied
8. No profile ingestion from PDF/DOCX/TXT formats
9. No profile versioning or evidence traceability for resume generation

### Integration Points

| Component | Integration Point |
|-----------|------------------|
| `orchestrator.py` | Calls `ResumeTailor.tailor_for_job()` with `JobContext` |
| `Application.submit()` | Could trigger resume generation |
| `ApplicationQuestion.answer` | Could be resumes for application questions |
| `ProfileLoader.load_profile()` | Entry point for candidate data |
| `EvidenceRepository` | Evidence indexing for retrieval |
| `JDExporter.extract()` | Entry point for JD analysis |
| `JobClassifier.classify()` | Job family/seniority classification |

### Reusable Functionality

- `ProfileLoader` - Profile loading from multiple sources with conflict detection
- `EvidenceRepository` - Evidence indexing and retrieval
- `JobResumeMatcher` - Skill/employment/project matching
- `ResumeEvidenceSelector` - Evidence selection for resume sections
- `JobClassifier` - Job family/seniority classification
- `JDExporter` - JD structure extraction
- `ResumeRenderer` - PDF rendering (needs template)

### Architectural Conflicts and Opportunities

**Conflicts:**
1. Two profile architectures: Django `ApplicantFact` (key-value) + Pydantic `CandidateProfile` (nested models)
2. Resume tailoring in `application_intelligence` operates on `MasterResume` (text-based) rather than structured `CandidateProfile`
3. JD analysis in `application_intelligence` vs candidate intelligence in `candidate_intelligence` are somewhat siloed

**Opportunities:**
1. Unify under evidence-first architecture
2. Enhance existing resume tailor to meet "aggressive JD-aware" requirements
3. Build on existing JD extraction infrastructure
4. Leverage existing Django models where they make sense, add new models for resume-specific data
5. Use existing LLM infrastructure (Ollama) for structured extraction

### Proposed Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Candidate Intelligence Layer                │
│  1. Profile Ingestion → Structured CandidateProfile           │
│  2. Evidence Extraction & Versioning                          │
│  3. Factual Claim Validation                                  │
│  4. Profile Version History                                   │
└─────────────────────────────────────────────────────────────────┘
                ↑
                │
┌─────────────────────────────────────────────────────────────────┐
│                    Job Intelligence Layer                      │
│  1. JD Analysis → JobAnalysis                                 │
│  2. Requirement Classification                                │
│  3. Keyword Extraction                                        │
│  4. Structured Output Validation                              │
└─────────────────────────────────────────────────────────────────┘
                ↑                                    ↑
                │                                    │
    Candidate-JD Matching                                JD Storage
                │                                    │
┌─────────────────────────────────────────────────────────────────┐
│                    Matching Layer                              │
│  1. Evidence-to-Requirement Mapping                          │
│  2. Relevance Scoring                                         │
│  3. Project/Experience Selection                              │
│  4. Evidence Strength Assessment                              │
└─────────────────────────────────────────────────────────────────┘
                ↑
                │
┌─────────────────────────────────────────────────────────────────┐
│                    Resume Intelligence Layer                   │
│  1. Summary Generation (JD-specific)                         │
│  2. Bullet Rewriting (aggressive JD-aware)                   │
│  3. Keyword Optimization                                      │
│  4. Role-Specific Emphasis                                    │
│  5. Multiple Phrasing Alternatives                           │
│  6. Factual Claim Validation                                 │
│  7. ResumePlan                                                 │
└─────────────────────────────────────────────────────────────────┘
                ↑
                │
┌─────────────────────────────────────────────────────────────────┐
│                    LaTeX & PDF Layer                           │
│  1. Template Loading                                         │
│  2. Content Mapping (deterministic)                          │
│  3. LaTeX Escaping                                           │
│  4. PDF Compilation (Tectonic)                               │
│  5. PDF Validation (page count, ATS)                        │
│  6. Two-Page Constraint                                      │
└─────────────────────────────────────────────────────────────────┘
                ↑
                │
┌─────────────────────────────────────────────────────────────────┐
│                    Integration Layer                           │
│  1. JobApplication association                               │
│  2. Artifact persistence                                     │
│  3. Management commands                                      │
│  4. Regeneration support                                     │
│  5. Historical artifact preservation                         │
└─────────────────────────────────────────────────────────────────┘
```

### Files to Create

| File | Purpose |
|------|---------|
| `docs/candidate_intelligence/architecture_audit.md` | This audit (already done) |
| `docs/candidate_intelligence/implementation_plan.md` | Detailed implementation roadmap |
| `docs/candidate_intelligence/test_plan.md` | Test strategy and coverage plan |
| `apps/candidate_intelligence/ingestion/` | Profile ingestion from PDF/DOCX/TXT |
| `apps/candidate_intelligence/profile/models.py` | Persistent storage models for CandidateProfile, Version, Evidence |
| `apps/candidate_intelligence/evidence/models.py` | Extended evidence models (if needed) |
| `apps/candidate_intelligence/matching/` | Evidence-to-JD matching engine |
| `apps/application_intelligence/resume/intelligence.py` | Core resume intelligence (rewriting, summary, planning) |
| `apps/application_intelligence/resume/validators.py` | Factual claim validators |
| `apps/application_intelligence/resume/renderers.py` | LaTeX renderer with safety |
| `apps/application_intelligence/resume/validators_pdf.py` | PDF validation (page count, ATS) |
| `apps/application_intelligence/resume/management/` | Management commands |
| `config/candidate_intelligence.yaml` | Configuration for resume intelligence |
| `tests/candidate_intelligence/` | Unit and integration tests |

### Files to Modify

| File | Modification |
|------|-------------|
| `apps/candidate_intelligence/profile/loader.py` | Enhance ingestion, add profile versioning |
| `apps/candidate_intelligence/profile/schemas.py` | Add versioning, validation fields |
| `apps/candidate_intelligence/evidence/schemas.py` | Add resume-generation fields |
| `apps/application_intelligence/resume/schemas.py` | Enhance TailoredResume, add ResumePlan, TailoredBullet |
| `apps/application_intelligence/resume/tailor.py` | Rewrite to aggressive JD-aware tailoring |
| `apps/application_intelligence/resume/renderer.py` | Full LaTeX safety, two-page validation, ATS checks |
| `apps/application_intelligence/resume/job_matcher.py` | Enhanced matching with responsibility analysis |
| `apps/application_intelligence/context/schemas.py` | Add JD analysis output fields |
| `apps/application_intelligence/context/jd_extractor.py` | Enhance extraction for resume intelligence |
| `apps/profile/models.py` | Add resume generation models (ResumePlan, TailoredResume, etc.) |
| `config/automation.yaml` | Add resume intelligence configuration |
| `manage.py` / `apps/*/management/commands/` | Add management commands |

### Database Changes

**New Django models needed** (in `apps/profile/models.py` or new app):

1. `CandidateProfile` - Persistent snapshot of candidate profile (linked to ApplicantFact)
2. `CandidateProfileVersion` - Version history of candidate profiles
3. `CandidateExperience` - Normalized experience records (or reuse EmploymentRecord mapping)
4. `CandidateProject` - Normalized project records
5. `CandidateSkill` - Normalized skill records with evidence
6. `CandidateAchievement` - Achievement records
7. `CandidateMetric` - Metric records (users_served, etc.)
8. `CandidateEvidence` - Evidence records with claims/metrics
9. `JobAnalysis` - JD analysis snapshot + structured output
10. `RequirementEvidenceMatch` - Matching between JD requirements and candidate evidence
11. `ResumePlan` - Structured resume generation plan
12. `TailoredResume` - Generated tailored resume metadata
13. `ResumeGenerationRun` - Generation run metadata
14. `ResumeValidationReport` - Validation report storage

**New tables** (migrations):
- `profile_candidateprofile` - Persistent candidate profile snapshots
- `profile_candidateprofileversion` - Version history
- `profile_candidateproject` - Project records
- `profile_candidateskill` - Skill records
- `profile_candidateachievement` - Achievement records
- `profile_candidatmetric` - Metric records
- `profile_candidateevidence` - Evidence records
- `profile_jobanalysis` - JD analysis
- `profile_requirementevidencematch` - Evidence-req matching
- `profile_resumeplan` - Resume plans
- `profile_tailoredresume` - Tailored resumes
- `profile_resumegenerationrun` - Generation runs
- `profile_resumevalidationreport` - Validation reports

**Index requirements**:
- `CandidateProfileVersion.profile_id`, `valid_from`, `valid_to`
- `RequirementEvidenceMatch.resume_generation_run`, `evidence_id`, `requirement_id`
- `ResumePlan.job_id`, `profile_version`
- `TailoredResume.job_id`, `profile_version`
- `ResumeGenerationRun.profile_id`, `job_id`, `status`
- `ResumeValidationReport.resume_generation_run`

### Dependency Changes

**New dependencies** (stdlib-first where possible):
- `pdfplumber` or `PyPDF2` - PDF text extraction (already used in renderer)
- `tectonic` - PDF compiler (or fall back to `pdflatex`)
- `jinja2` - Already used in renderer
- `weasyprint` or `pdfkit` - HTML-to-PDF fallback
- `python-docx` - DOCX ingestion
- `reportlab` - Alternative PDF generation (optional)

**Stdlib-only alternatives considered**:
- `xml.etree.ElementTree` - For simple XML/DOCX parsing
- `json` - Already used
- `re` - Already used
- `datetime`, `enum`, `typing` - Already used

No new runtime dependencies needed if we use existing `pdfplumber`/`PyPDF2` and `tectonic`/`pdflatex`.

### Testing Strategy

**Unit Tests** (target: `make test-fast` compatible):
- Profile parsing and normalization
- Evidence creation and duplicate detection
- JD parsing and requirement classification
- Skill matching (deterministic, no LLM)
- Project matching
- Experience matching
- Scoring
- Resume planning
- Bullet rewriting (deterministic alternatives)
- Claim validation
- LaTeX escaping
- Template loading
- PDF compilation
- PDF text extraction
- Page-count validation
- Keyword coverage

**Factual Integrity Tests** (adversarial):
- LLM attempts to invent metrics → rejected
- Add technology not in profile → rejected
- Change internship title → rejected
- Change employment dates → rejected
- Claim leadership without evidence → rejected
- Convert personal project → professional experience → rejected
- Exaggerate project scale → rejected
- Claim production deployment without support → rejected
- Add unsupported years of experience → rejected

**JD Variation Tests**:
- Python Backend Engineer → emphasizes Python, Django, PostgreSQL
- AI Agent Engineer → emphasizes LLM, agents, tool use, RAG
- Full-Stack Engineer → emphasizes React, Node, full stack
- Frontend Engineer → emphasizes React, CSS, UI/UX
- Platform Engineer → emphasizes concurrency, APIs, reliability
- DevOps Engineer → emphasizes Docker, Kubernetes, CI/CD

Verify generated resumes differ meaningfully while facts remain unchanged.

**Regression Tests**:
- Job discovery not broken
- Job persistence not broken
- Candidate data not broken
- Application tracking not broken
- Question ontology not broken
- Existing LLM provider integration not broken
- Existing application workflows not broken

### Risks and Mitigation

| Risk | Mitigation |
|------|------------|
| LLM invents facts during bullet rewriting | Strict factual validation layer; reject/un-support unsupported claims; correction before acceptance |
| Profile ingestion loses important details | Structured extraction with deterministic fallback; preserve source references; version history |
| LaTeX template not compatible with 2-page constraint | Controlled content selection process; remove low-relevance items first; report conflicts |
| PDF compilation fails on certain systems | Use Tectonic (guaranteed) or pdflatex with proper error handling; fallback to HTML-to-PDF |
| Two-page constraint too restrictive | Prioritized content selection; report which bullets/sections were removed; never shrink fonts/compress margins |
| Evidence traceability broken | Every generated bullet must reference evidence IDs; validation reports must include evidence references |
| JD analysis misses subtle requirements | Multi-dimensional analysis (skills, responsibilities, domain, architecture, ownership, impact); configurable weights |
| Configuration drift between environments | Centralized config in `config/candidate_intelligence.yaml`; environment variables for overrides; document every value |
| Orchestrator conflicts with existing workflow | New commands as optional additions; existing workflows unaffected; `--dry-run` always wins |

## Summary

The existing codebase provides a solid foundation with:
- Profile loading from multiple sources with conflict detection
- JD extraction and classification infrastructure
- Resume tailoring with basic rewriting
- Evidence management and retrieval
- Django database architecture for facts

The primary gaps to fill are:
1. **Aggressive JD-aware bullet rewriting** - Currently only adds skills, needs full sentence-level rewriting
2. **Evidence-first factual validation** - Currently basic; needs strict claim verification against master profile
3. **Profile ingestion from multiple formats** - Currently only JSON-based
4. **LaTeX rendering with safety** - Needs proper escaping and template integration
5. **PDF validation** - Needs page count, ATS, and layout checks
6. **Two-page constraint enforcement** - Not currently implemented
7. **Management commands and configuration** - Not yet provided
8. **Profile versioning and regeneration support** - Not currently implemented

The proposed architecture builds on existing modules while adding the required intelligence layers. The key design principle is: **evidence-first, LLM-second** - every generated statement must be traceable to the master candidate profile.