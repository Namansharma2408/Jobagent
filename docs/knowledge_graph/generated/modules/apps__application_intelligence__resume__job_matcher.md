---
kind: source-module
source_path: apps/application_intelligence/resume/job_matcher.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 21a1165638af2ba6ad643db069e7a874ead4ef9abf8cdf4525c7954b5ad322cd
---

# apps/application_intelligence/resume/job_matcher.py

> Application Intelligence — Job-Resume Matcher. Analyzes job requirements against master resume to guide tailoring decisions.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/job_matcher.py` (sha256 `21a1165638af2ba6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/job_matcher.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15794 bytes |
| Source sha256 | `21a1165638af2ba6ad643db069e7a874ead4ef9abf8cdf4525c7954b5ad322cd` |

## Entry points

- `JobResumeMatcher` (public_class, line 13)

## Classes

- `JobResumeMatcher` (line 13) — Matches job requirements to resume content for tailoring.
  - methods: `__init__`, `analyze_match`, `_match_skills`, `_skills_match`, `_find_relevant_employment`, `_find_relevant_projects`, `_infer_domain`, `_identify_experience_gaps`, `_recommend_section_order`, `_recommend_emphasis`, `_recommend_deemphasis`, `_identify_bullets_to_rewrite`, `_calculate_match_score`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

