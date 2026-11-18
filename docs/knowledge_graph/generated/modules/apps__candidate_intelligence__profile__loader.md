---
kind: source-module
source_path: apps/candidate_intelligence/profile/loader.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 1ba2f560bb795e89e98c431f732f39e53a35cea5e9021bf860be6f587f39c1b2
---

# apps/candidate_intelligence/profile/loader.py

> Candidate Intelligence — Profile Loader. Loads and consolidates candidate data from existing sources: - config/profile.json - config/facts.json - config/knowledge.json - Django ApplicantFact models - PDF/DOCX/TXT resume ingestion

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/profile/loader.py` (sha256 `1ba2f560bb795e89…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/profile/loader.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 53450 bytes |
| Source sha256 | `1ba2f560bb795e89e98c431f732f39e53a35cea5e9021bf860be6f587f39c1b2` |

## Entry points

- `ProfileLoader` (public_class, line 51)
- `load_candidate_profile` (public_function, line 1133)

## Classes

- `ProfileLoader` (line 51) — Loads candidate profile from multiple sources with conflict resolution.
  - methods: `__init__`, `load_profile`, `_load_json`, `_build_identity`, `_build_contact`, `_build_location`, `_build_education`, `_build_employment`, `_build_projects`, `_build_skills`, `_build_achievements`, `_build_work_authorization`, `_build_preferences`, `_build_application_preferences`, `_detect_conflicts`, `_parse_date`, `_parse_percentage`, `_parse_float`, `_years_to_proficiency`, `ingest_resume_file`, `_parse_resume_file`, `_extract_pdf_text`, `_merge_profiles`, `_parse_text_into_profile`, `load_profile`, `_load_json`

## Functions

- `load_candidate_profile(base_path: str | None=None)` (line 1133) — Load the canonical candidate profile.

## Imports (first-party)

- [[apps__application_intelligence__resume__parser|apps/application_intelligence/resume/parser.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__experience__calculator|apps/candidate_intelligence/experience/calculator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__generate_tailored_resume|apps/candidate_intelligence/management/commands/generate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__import_candidate_profile|apps/candidate_intelligence/management/commands/import_candidate_profile.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__resume_generation_report|apps/candidate_intelligence/management/commands/resume_generation_report.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_candidate_profile|apps/candidate_intelligence/management/commands/validate_candidate_profile.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_tailored_resume|apps/candidate_intelligence/management/commands/validate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/facts.json`
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

