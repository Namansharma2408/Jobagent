---
kind: source-module
source_path: apps/application_intelligence/context/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 76d5ddd609aefd5ed87634923cbb9b681584a087291485dcab235250c8f747a4
---

# apps/application_intelligence/context/schemas.py

> Pydantic schemas for Job Intelligence Engine. Canonical data models for structured job understanding.

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/schemas.py` (sha256 `76d5ddd609aefd5e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/schemas.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17272 bytes |
| Source sha256 | `76d5ddd609aefd5ed87634923cbb9b681584a087291485dcab235250c8f747a4` |

## Entry points

- `WorkMode` (public_class, line 18)
- `EmploymentType` (public_class, line 26)
- `SeniorityLevel` (public_class, line 35)
- `JobFamily` (public_class, line 51)
- `RemoteEligibility` (public_class, line 71)
- `SponsorshipStatus` (public_class, line 81)
- `WorkAuthorizationRequirement` (public_class, line 89)
- `ExtractionMethod` (public_class, line 99)
- `EvidenceQuality` (public_class, line 105)
- `RequirementClassification` (public_class, line 111)
- `RequirementPriority` (public_class, line 120)
- `ExtractedFact` (public_class, line 132)
- `EvidenceBundle` (public_class, line 149)
- `CompanyInfo` (public_class, line 170)
- `JobLocation` (public_class, line 187)
- `CandidateLocation` (public_class, line 204)
- `ExperienceRequirements` (public_class, line 222)
- `SkillRequirement` (public_class, line 240)
- `TechnicalRequirements` (public_class, line 250)
- `EducationRequirement` (public_class, line 295)
- `EducationRequirements` (public_class, line 304)
- `LegalEligibility` (public_class, line 319)
- `Compensation` (public_class, line 337)
- `JobClassification` (public_class, line 355)
- `JobRequirement` (public_class, line 387)
- `JobAnalysis` (public_class, line 402)
- `JobContext` (public_class, line 428)

## Classes

- `WorkMode` (line 18) — inherits str, Enum
- `EmploymentType` (line 26) — inherits str, Enum
- `SeniorityLevel` (line 35) — inherits str, Enum
- `JobFamily` (line 51) — inherits str, Enum
- `RemoteEligibility` (line 71) — inherits str, Enum
- `SponsorshipStatus` (line 81) — inherits str, Enum
- `WorkAuthorizationRequirement` (line 89) — inherits str, Enum
- `ExtractionMethod` (line 99) — inherits str, Enum
- `EvidenceQuality` (line 105) — inherits str, Enum
- `RequirementClassification` (line 111) — inherits str, Enum
- `RequirementPriority` (line 120) — inherits str, Enum
- `ExtractedFact` (line 132) — inherits BaseModel — A single extracted fact with provenance.
- `EvidenceBundle` (line 149) — inherits BaseModel — Collection of evidence for a compound field.
  - methods: `add_fact`
- `CompanyInfo` (line 170) — inherits BaseModel
- `JobLocation` (line 187) — inherits BaseModel — Job/work location (where the work is performed).
- `CandidateLocation` (line 204) — inherits BaseModel — Candidate's current location (separate from job location).
- `ExperienceRequirements` (line 222) — inherits BaseModel
- `SkillRequirement` (line 240) — inherits BaseModel
- `TechnicalRequirements` (line 250) — inherits BaseModel
  - methods: `all_skills`, `required_skills`, `preferred_skills`
- `EducationRequirement` (line 295) — inherits BaseModel
- `EducationRequirements` (line 304) — inherits BaseModel
- `LegalEligibility` (line 319) — inherits BaseModel
- `Compensation` (line 337) — inherits BaseModel
- `JobClassification` (line 355) — inherits BaseModel
- `JobRequirement` (line 387) — inherits BaseModel — Individual job requirement with classification and priority.
- `JobAnalysis` (line 402) — inherits BaseModel — Complete JD analysis output for resume generation.
- `JobContext` (line 428) — inherits BaseModel — Complete structured understanding of a job posting.
  - methods: `to_summary_dict`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__init|apps/application_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__init|apps/application_intelligence/context/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__jd_intelligence|apps/application_intelligence/context/jd_intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__job_classifier|apps/application_intelligence/context/job_classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__job_normalizer|apps/application_intelligence/context/job_normalizer.py]] — evidence: `static_import`
- [[apps__application_intelligence__matching__init|apps/application_intelligence/matching/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__evidence_selector|apps/application_intelligence/resume/evidence_selector.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__job_matcher|apps/application_intelligence/resume/job_matcher.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__adapters__ws1_adapters|apps/candidate_intelligence/adapters/ws1_adapters.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__retrieval__retriever|apps/candidate_intelligence/retrieval/retriever.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__validation__validator|apps/candidate_intelligence/validation/validator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

