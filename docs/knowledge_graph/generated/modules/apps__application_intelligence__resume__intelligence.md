---
kind: source-module
source_path: apps/application_intelligence/resume/intelligence.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 06e35fa59671c925c5854d16717ce4abfae5dcb5aaed7fc1504c566dda1d887d
---

# apps/application_intelligence/resume/intelligence.py

> Resume Intelligence Engine — Core Tailoring Logic. This module implements the aggressive JD-aware resume tailoring: - JD-specific professional summary generation - Bullet rewriting with role-specific emphasis - Keyword optimization - Multiple phrasing alternatives with evaluation - ResumePlan generation with evidence mapping - Factual claim validation

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/intelligence.py` (sha256 `06e35fa59671c925…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/intelligence.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 38708 bytes |
| Source sha256 | `06e35fa59671c925c5854d16717ce4abfae5dcb5aaed7fc1504c566dda1d887d` |

## Entry points

- `TailoredBullet` (public_class, line 31) — via `dataclass`
- `ResumePlan` (public_class, line 45) — via `dataclass`
- `FactualValidator` (public_class, line 67)
- `BulletRewriter` (public_class, line 192)
- `SummaryGenerator` (public_class, line 447)
- `ResumeIntelligenceEngine` (public_class, line 606)
- `create_resume_intelligence` (public_function, line 957)

## Classes

- `TailoredBullet` (line 31) — A tailored bullet with full traceability.
- `ResumePlan` (line 45) — Complete structured resume generation plan.
- `FactualValidator` (line 67) — Conservative evidence-backed validator for generated resume claims. This validator is intentionally fail-closed: a bullet without resolvable evidence cannot be marked VERIFIED. Lexical support is a d…
  - methods: `__init__`, `_tokens`, `_collect_profile_technologies`, `_resolve_evidence`, `_evidence_text`, `validate_claim`, `validate_bullet`
- `BulletRewriter` (line 192) — Rewrites bullets with JD-specific emphasis.
  - methods: `__init__`, `_extract_responsibility_keywords`, `rewrite_bullet`, `_emphasize_technical`, `_emphasize_product_impact`, `_emphasize_architecture`, `_emphasize_jd_terminology`, `_emphasize_ownership`, `_evaluate_alternatives`
- `SummaryGenerator` (line 447) — Generates JD-specific professional summaries.
  - methods: `__init__`, `generate`, `_generate_role_skills_summary`, `_generate_experience_impact_summary`, `_generate_domain_summary`, `_generate_senior_summary`, `_evaluate_summaries`
- `ResumeIntelligenceEngine` (line 606) — Main engine for generating tailored resumes.
  - methods: `__init__`, `create_resume_plan`, `_select_experiences_for_plan`, `_select_projects_for_plan`, `_select_skills_for_plan`, `_determine_section_order`, `_rewrite_all_bullets`, `_identify_omissions`, `_identify_missing_requirements`, `_calculate_keyword_coverage`, `_generate_rationale`

## Functions

- `create_resume_intelligence(candidate_profile: CandidateProfile, evidence_repo: EvidenceRepository, job_analysis: JobAnalysis)` (line 957) — Create resume intelligence engine.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__resume_generation_report|apps/candidate_intelligence/management/commands/resume_generation_report.py]] — evidence: `static_import`
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

