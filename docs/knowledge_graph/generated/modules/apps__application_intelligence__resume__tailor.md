---
kind: source-module
source_path: apps/application_intelligence/resume/tailor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 0f15d2fc2ea5d952236f53eb389fbb86684bdd8d2a1739ee2b7ac1b84b9c9640
---

# apps/application_intelligence/resume/tailor.py

> Application Intelligence — Resume Tailoring Engine. Creates job-specific resume variants from master resume using candidate evidence.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/tailor.py` (sha256 `0f15d2fc2ea5d952…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/tailor.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 38583 bytes |
| Source sha256 | `0f15d2fc2ea5d952236f53eb389fbb86684bdd8d2a1739ee2b7ac1b84b9c9640` |

## Entry points

- `ResumeTailor` (public_class, line 39)

## Classes

- `ResumeTailor` (line 39) — Creates tailored resume variants for specific jobs.
  - methods: `__init__`, `load_master_resume`, `_build_master_from_profile`, `tailor_for_job`, `_tailor_section`, `_tailor_summary`, `_tailor_experience`, `_optimize_bullet`, `_parse_experience_entries`, `_tailor_projects`, `_parse_project_entries`, `_tailor_skills`, `_tailor_education`, `_calculate_section_relevance`, `verify_tailored_resume`, `_extract_companies`, `_extract_roles`, `_extract_technologies`, `_calculate_ats_score`, `_format_verification_report`, `tailor_with_intelligence`, `_build_tailored_from_plan`, `_format_experiences_for_plan`, `_format_projects_for_plan`, `_format_education`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__evidence_selector|apps/application_intelligence/resume/evidence_selector.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__job_matcher|apps/application_intelligence/resume/job_matcher.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__parser|apps/application_intelligence/resume/parser.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__renderer|apps/application_intelligence/resume/renderer.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__generate_tailored_resume|apps/candidate_intelligence/management/commands/generate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

