---
kind: source-module
source_path: apps/application_intelligence/matching/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 24957c0d0bb44900e35dd81143d4f5f112cf70d7bc5dc0a7610a8c4b1f668981
---

# apps/application_intelligence/matching/__init__.py

> Candidate-JD Matching Engine — Evidence-First Matching System. This module implements the core matching logic that compares the complete candidate profile against the complete job description, producing: - Requirement-to-evidence mappings - Transparent relevance scoring - Project/experience selection with evidence strength - Configurable weighting system

Generated structural note. Source file is authoritative: `apps/application_intelligence/matching/__init__.py` (sha256 `24957c0d0bb44900…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/matching/__init__.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 26100 bytes |
| Source sha256 | `24957c0d0bb44900e35dd81143d4f5f112cf70d7bc5dc0a7610a8c4b1f668981` |

## Entry points

- `RequirementEvidenceMatch` (public_class, line 25) — via `dataclass`
- `MatchingResult` (public_class, line 73) — via `dataclass`
- `MatchingConfig` (public_class, line 126)
- `CandidateJDMatcher` (public_class, line 149)
- `match_candidate_to_job` (public_function, line 707)

## Classes

- `RequirementEvidenceMatch` (line 25) — Mapping between a JD requirement and candidate evidence.
  - methods: `__post_init__`
- `MatchingResult` (line 73) — Complete result of candidate-JD matching.
  - methods: `__post_init__`
- `MatchingConfig` (line 126) — Configuration for matching weights.
  - methods: `__init__`
- `CandidateJDMatcher` (line 149) — Matches candidate evidence to job requirements.
  - methods: `__init__`, `match`, `_match_requirement`, `_calc_skill_match`, `_calc_experience_match`, `_calc_project_match`, `_calc_confidence`, `_select_experiences`, `_select_projects`, `_select_skills`, `_priority_weight`, `_calculate_dimension_scores`, `_score_technical_skills`, `_score_experience_relevance`, `_score_project_relevance`, `_score_responsibility_alignment`, `_score_domain_alignment`, `_score_architecture_relevance`, `_score_ownership_relevance`, `_score_quantifiable_impact`, `_score_preferred_skills`, `_score_evidence_strength`, `_calculate_final_score`, `_identify_gaps`

## Functions

- `match_candidate_to_job(candidate_profile: CandidateProfile, evidence_repo: EvidenceRepository, job_analysis: JobAnalysis, weights: dict[str, float]=None)` (line 707) — Convenience function to match candidate to job.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__management__commands__resume_generation_report|apps/candidate_intelligence/management/commands/resume_generation_report.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

