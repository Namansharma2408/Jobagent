---
kind: source-module
source_path: apps/application_intelligence/resume/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 05f9de61f22a6091e170eb5d7887c99cc9851bcea116a3bb4a97e970fb8641ce
---

# apps/application_intelligence/resume/schemas.py

> Application Intelligence — Resume Tailoring Schemas.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/schemas.py` (sha256 `05f9de61f22a6091…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/schemas.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5770 bytes |
| Source sha256 | `05f9de61f22a6091e170eb5d7887c99cc9851bcea116a3bb4a97e970fb8641ce` |

## Entry points

- `ResumeSection` (public_class, line 10)
- `TailoringAction` (public_class, line 21)
- `BulletOptimization` (public_class, line 31)
- `SectionTailoring` (public_class, line 44)
- `TailoredResume` (public_class, line 57)
- `ResumeVerificationReport` (public_class, line 95)
- `MasterResume` (public_class, line 132)
- `JobResumeMatch` (public_class, line 152)

## Classes

- `ResumeSection` (line 10) — inherits str, Enum
- `TailoringAction` (line 21) — inherits str, Enum
- `BulletOptimization` (line 31) — inherits BaseModel — Optimization for a single resume bullet.
- `SectionTailoring` (line 44) — inherits BaseModel — Tailoring plan for a resume section.
- `TailoredResume` (line 57) — inherits BaseModel — Complete tailored resume variant.
  - methods: `get_section_text`
- `ResumeVerificationReport` (line 95) — inherits BaseModel — Verification report for tailored resume.
- `MasterResume` (line 132) — inherits BaseModel — Master resume — NEVER modified, only used as source.
- `JobResumeMatch` (line 152) — inherits BaseModel — Analysis of job-resume match for tailoring decisions.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__job_matcher|apps/application_intelligence/resume/job_matcher.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__parser|apps/application_intelligence/resume/parser.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__renderer|apps/application_intelligence/resume/renderer.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__renderers|apps/application_intelligence/resume/renderers.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_tailored_resume|apps/candidate_intelligence/management/commands/validate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

