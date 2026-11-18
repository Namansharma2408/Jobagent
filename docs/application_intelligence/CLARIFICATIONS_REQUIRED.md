# Clarifications Required for Phase 2B

**Last Updated**: 2026-11-03
**Purpose**: Track unresolved questions that block production integration decisions.

---

## CL-001: Job Page JD Extraction Selectors

**Status**: PARTIALLY RESOLVED (implemented for LinkedIn, Greenhouse, Lever, generic)

**Question**: What is the canonical source for job page JD extraction selectors for all supported ATS/platforms?

**Current State**: Implemented extraction for:
- LinkedIn (multiple selector fallbacks)
- Greenhouse (iframe and direct)
- Lever
- Generic fallback (h1, main, article, etc.)

**Missing**:
- Workday
- iCIMS
- SmartRecruiters
- Eightfold
- Phenom People
- Career pages (company-specific)
- Ashby
- BambooHR
- Jobvite

**Impact**: JD extraction will fail silently (empty description) for unsupported platforms.

**Decision Needed**:
1. Priority list of platforms to support
2. Whether to invest in platform-specific selectors vs. improved generic extraction
3. Whether to use LLM-based extraction as primary for unsupported platforms

Try to extract dom to get the job description and use beautiful soup in order to get the job description properly, and then use llm. Initially do this for linkedin only and after that we will scale this for others.
---

## CL-002: CandidateIntelligenceOrchestrator Lifecycle

**Status**: OPEN

**Question**: Should `CandidateIntelligenceOrchestrator` be instantiated per-application or as singleton?

**Current State**: Instantiated per-application in `ApplicationIntelligenceEngine.start_application()`

**Considerations**:
- Profile loading is expensive (reads JSON, builds evidence repo)
- Evidence repo is built from profile each time
- Approved answers memory is loaded each time

**Decision Needed**:
- Cache orchestrator globally with profile version checking?
- Or keep per-application for isolation?

Get the best of both world, use singleton to reduce the load time, db time but please make sure that each application is independent in itself so that there is no mixture of applications
---

## CL-003: Approved Answers Memory Path

**Status**: OPEN

**Question**: What is the approved answer memory path for production?

**Current State**: Defaults to `/home/naman/CodeFiles/Jobagent/data/approved_answers.jsonl` in `CandidateIntelligenceOrchestrator.__init__()`

**Decision Needed**:
- Production path in config?
- Environment variable?
- Should be configurable via settings?

production path in config
---

## CL-004: Multi-Step Form Question Deduplication

**Status**: PARTIALLY IMPLEMENTED

**Question**: How should multi-step form question deduplication work?

**Current State**:
- `_merge_question_sets()` merges by canonical question text
- Tracks `source_steps` on merged questions
- Keeps higher confidence classification

**Open Questions**:
- Exact text match vs semantic equivalence?
- What if same question has different options on different steps?
- What if required status differs between steps?

**Decision Needed**:
- Define semantic equivalence criteria
- Handle option differences
- Handle required status conflicts

Create a hybrid system for this, for each application have the complete application context. and please label the question as ambigous or not, suppose they ask for name then its same for all, but if they ask for minimum wage its different for every application, so please analyse the question and have a weightage of how much this actually matter for what.
---

## CL-005: Submission Policy for High-Risk Unresolved Questions

**Status**: OPEN

**Question**: What is the submission policy for applications with unresolved high-risk questions?

**Current State**:
- High-risk questions (work auth, sponsorship, salary, demographics) are flagged
- HITL triggered for required unresolved fields
- But high-risk optional fields may not block submission

**Decision Needed**:
- Should ANY high-risk unresolved question block submission?
- Should there be a "risk threshold" config?
- Per-question policy or category-based?

Do not submit any application with complete resolution

---

## CL-006: FormEngine Replacement vs Wrapper

**Status**: ARCHITECTURAL DECISION NEEDED

**Question**: Should the existing `FormEngine` be replaced or wrapped by the new intelligence pipeline?

**Current State**:
- New pipeline wraps `FormEngine` - scans first, generates answers, then calls `FormEngine.process()` with resolver hints
- Legacy resolver still runs as fallback for fields not covered by intelligence

**Considerations**:
- Two resolver systems running (legacy + new)
- Potential conflicts
- Legacy resolver has verified-cache, LLM cache, country resolver
- New pipeline has candidate evidence, validation, risk policies

**Decision Needed**:
- Full replacement of FormEngine resolver?
- Or clear separation of concerns (legacy for optional, intelligence for required)?
- Migration path?

Properly replace things but make sure to maintain them as history in git, before changing anything commit what you are changing and after that commit what you have changed. This code is unstable we all know, so no need to go for sablility now work fast on feature development. and new implementation, if something break will fix that.
---

## CL-007: Intelligence Schema Version

**Status**: OPEN

**Question**: What schema version should be used for persisted intelligence objects?

**Current State**:
- `FormDetectionOutput.schema_version = "1.0"`
- `ValidatedAnswer.schema_version = "1.0"`
- No versioning on JobContext, QuestionSet, etc.

**Decision Needed**:
- Single version for all intelligence objects?
- Version per object type?
- Migration strategy?

use version per object type
---

## CL-008: Persistence Schema for Intelligence Data

**Status**: OPEN

**Question**: Is the `ApplicationQuestion` model the correct place for intelligence metadata, or are new tables needed?

**Current State**:
- `ApplicationQuestion` has fields for: `canonical_key`, `graph_fact_ids_json`, `answer_source`, `confidence`, `reasoning`, `warnings_json`
- Intelligence data (JobContext, QuestionSet, EvidencePacket, ValidatedAnswer) not persisted

**Decision Needed**:
- Extend `ApplicationQuestion` with JSON fields for intelligence metadata?
- New tables: `JobIntelligence`, `QuestionIntelligence`, `AnswerValidation`?
- Use existing `metadata_json` on `Application` model?

model the current tables properly and migrate data, no need to adding new tables, the goal is to get the data with very less actual data, if we create new tables for everything then this will create a mess
---

## CL-009: LLM Generation for Answer Composition

**Status**: STUB IMPLEMENTED

**Question**: Should LLM be used for composing natural-language answers from evidence?

**Current State**:
- `AnswerOrchestrator._llm_generation()` returns stub with `NEEDS_HUMAN_REVIEW`
- `_build_evidence_based_answer()` creates template-based answers

**Decision Needed**:
- Enable Ollama for answer composition?
- Only for specific categories (motivation, behavioral)?
- Cost/latency budget?

We will use very small models of ollama, maximum of 2.5B parameter models, so what we will do is we will create the template for each  kindof section, then use llm for classification and orchestration, and check after if that is properly good or not, if not then generate a new answer with the proper context. this will be better
---

## CL-010: Resume Tailoring Integration Point

**Status**: MODULE EXISTS, NOT INTEGRATED

**Question**: Where in the pipeline should resume tailoring happen?

**Current State**:
- `CandidateIntelligenceOrchestrator.create_tailored_resume(job_context)` exists
- Not called anywhere in application workflow

**Decision Needed**:
- Trigger on resume upload field detection?
- Before review step?
- Only for applications requiring resume?

Check the complete application first, JD, question, company then go for resume tailoring if the upload of resume option available there. if there already a resume in cache then remove that and properly update the new one, if the option not available to remove then use the cache one. One thing to check that is the resume actually required or not, if not then don't create that if thats not needed
---

## CL-011: Country-Specific Work Authorization Matching

**Status**: PARTIALLY IMPLEMENTED

**Question**: How to enforce country-specific authorization matching?

**Current State**:
- `CandidateProfile.get_work_authorization(country)` exists
- QuestionClassifier doesn't receive job context for work auth questions
- `_determine_criticality` marks WORK_AUTHORIZED as KNOCKOUT

**Decision Needed**:
- Pass JobContext to QuestionClassifier (partially done in integration)
- Validate work auth answer against job country
- Block if mismatch

See i am in india and i am a student of 2027 passing batch, so currently i want global opportunities with sponsorship and visa help, but i don't have any authorisation or permit to work there, please properly analyse this sentence and answer the question accordingly.
---

## CL-012: EEO/Demographic Question Policy

**Status**: PARTIALLY IMPLEMENTED

**Question**: What is the policy for EEO/demographic questions?

**Current State**:
- Classified as DEMOGRAPHIC criticality
- `candidate.profile.preferences.decline_demographics` exists
- No automatic answer generation for EEO

**Decision Needed**:
- Always decline if preference set?
- Require explicit candidate answer per question?
- Never infer from other profile data?

I am Male,brown indian, not disable, not veteran and hindu religion. please infer this accordingly.
---

## CL-013: Consent Checkbox Policy

**Status**: OPEN

**Question**: When should consent checkboxes be auto-checked?

**Current State**:
- `confirm_information_accuracy` preference exists
- `marketing_communications` preference exists (default False)
- No automatic consent handling in pipeline

**Decision Needed**:
- Auto-check accuracy consent if preference True?
- Never auto-check marketing consent?
- Require explicit candidate action for all consent?

the current state is okay, if thats necessary then go for true, if not then use the false for marketing and all.

---

## CL-014: Integration Test Command Interface

**Status**: OPEN

**Question**: What should the integration test command interface look like?

**Spec Requirement**:
```bash
python manage.py test_application_intelligence \
    --mode integration \
    --submit-disabled \
    --report-dir data/application_intelligence/integration_runs/
```

**Decision Needed**:
- Exact command signature
- Report format (JSON + Markdown)
- What to verify in each step

This is okay, no need to work as such on testing currently
---

## Resolution Tracking

| ID | Status | Resolved Date | Resolution |
|----|--------|---------------|------------|
| CL-001 | PARTIAL | 2026-11-03 | Implemented for LinkedIn, Greenhouse, Lever, generic |
| CL-002 | OPEN | | |
| CL-003 | OPEN | | |
| CL-004 | PARTIAL | 2026-11-03 | Implemented merge by canonical text |
| CL-005 | OPEN | | |
| CL-006 | OPEN | | |
| CL-007 | OPEN | | |
| CL-008 | OPEN | | |
| CL-009 | STUB | 2026-11-03 | Stub returns NEEDS_HUMAN_REVIEW |
| CL-010 | OPEN | | |
| CL-011 | PARTIAL | 2026-11-03 | JobContext passed to classifier |
| CL-012 | PARTIAL | 2026-11-03 | DEMOGRAPHIC criticality, decline preference exists |
| CL-013 | OPEN | | |
| CL-014 | OPEN | | |

---

**Note**: Do not guess resolutions. Each clarification must be explicitly resolved by the user or architect before dependent functionality is implemented.
