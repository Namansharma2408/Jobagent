---
kind: source-module
source_path: apps/candidate_intelligence/profile/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: c904781fd2e21f556ef0e17fd69db2841105e24325468e40f024cf42b27c9d3d
---

# apps/candidate_intelligence/profile/schemas.py

> Candidate Intelligence — Profile Schemas. Canonical Pydantic models for structured candidate information. All facts traceable to evidence sources.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/profile/schemas.py` (sha256 `c904781fd2e21f55…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/profile/schemas.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18523 bytes |
| Source sha256 | `c904781fd2e21f556ef0e17fd69db2841105e24325468e40f024cf42b27c9d3d` |

## Entry points

- `ExperienceType` (public_class, line 19)
- `EmploymentStatus` (public_class, line 32)
- `WorkModePreference` (public_class, line 38)
- `WorkAuthorizationStatus` (public_class, line 46)
- `SkillProficiency` (public_class, line 54)
- `EvidenceSource` (public_class, line 62)
- `VerificationStatus` (public_class, line 72)
- `LocationInfo` (public_class, line 84)
- `ContactInfo` (public_class, line 118)
- `IdentityInfo` (public_class, line 132)
- `EducationRecord` (public_class, line 146)
- `EmploymentRecord` (public_class, line 194)
- `ProjectRecord` (public_class, line 237)
- `SkillRecord` (public_class, line 282)
- `AchievementRecord` (public_class, line 309)
- `WorkAuthorizationRecord` (public_class, line 328)
- `PreferencesRecord` (public_class, line 345)
- `ApplicationPreferencesRecord` (public_class, line 392)
- `ProfileVersion` (public_class, line 413)
- `CandidateProfile` (public_class, line 430)
- `ExperienceCalculation` (public_class, line 520)

## Classes

- `ExperienceType` (line 19) — inherits str, Enum — Type of experience — MUST be distinguished.
- `EmploymentStatus` (line 32) — inherits str, Enum
- `WorkModePreference` (line 38) — inherits str, Enum
- `WorkAuthorizationStatus` (line 46) — inherits str, Enum
- `SkillProficiency` (line 54) — inherits str, Enum
- `EvidenceSource` (line 62) — inherits str, Enum
- `VerificationStatus` (line 72) — inherits str, Enum
- `LocationInfo` (line 84) — inherits BaseModel — Geographic location with explicit separation of current vs permanent vs birth.
- `ContactInfo` (line 118) — inherits BaseModel
- `IdentityInfo` (line 132) — inherits BaseModel
- `EducationRecord` (line 146) — inherits BaseModel — Single education entry — each stored independently.
- `EmploymentRecord` (line 194) — inherits BaseModel — Single employment/experience entry with explicit type classification.
- `ProjectRecord` (line 237) — inherits BaseModel — Detailed project record with atomic evidence.
- `SkillRecord` (line 282) — inherits BaseModel — Skill with experience tracking and evidence.
- `AchievementRecord` (line 309) — inherits BaseModel — Verifiable achievement with evidence.
- `WorkAuthorizationRecord` (line 328) — inherits BaseModel — Work authorization by country — kept distinct.
- `PreferencesRecord` (line 345) — inherits BaseModel — Candidate preferences for job matching.
- `ApplicationPreferencesRecord` (line 392) — inherits BaseModel — Preferences specific to application flow.
- `ProfileVersion` (line 413) — inherits BaseModel — A versioned snapshot of a candidate profile.
- `CandidateProfile` (line 430) — inherits BaseModel — Complete candidate profile — authoritative source of truth.
  - methods: `get_current_employment`, `get_total_professional_experience_months`, `get_skill_professional_years`, `get_work_authorization`, `add_version`, `get_current_version`, `previous_version`, `set_current_version`
- `ExperienceCalculation` (line 520) — inherits BaseModel — Deterministic experience calculation with breakdown.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__matching__init|apps/application_intelligence/matching/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__job_matcher|apps/application_intelligence/resume/job_matcher.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__experience__calculator|apps/candidate_intelligence/experience/calculator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_candidate_profile|apps/candidate_intelligence/management/commands/validate_candidate_profile.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`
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

