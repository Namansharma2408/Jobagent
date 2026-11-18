---
kind: source-module
source_path: apps/candidate_intelligence/retrieval/retriever.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 034fdd83fe2c8f538e5dd95f5ed4b05939b99f51734abf2485763d32741cc3aa
---

# apps/candidate_intelligence/retrieval/retriever.py

> Candidate Intelligence — Evidence Retrieval Engine. Hybrid retrieval combining category filtering, keyword matching, skill matching, and job-context-aware ranking.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/retrieval/retriever.py` (sha256 `034fdd83fe2c8f53…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/retrieval/retriever.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 26558 bytes |
| Source sha256 | `034fdd83fe2c8f538e5dd95f5ed4b05939b99f51734abf2485763d32741cc3aa` |

## Entry points

- `RetrievalConfig` (public_class, line 36) — via `dataclass`
- `EvidenceRetriever` (public_class, line 86)
- `create_evidence_repository` (public_function, line 467)

## Classes

- `RetrievalConfig` (line 36)
- `EvidenceRetriever` (line 86) — Hybrid evidence retrieval for question answering.
  - methods: `__init__`, `_build_keyword_index`, `_tokenize`, `retrieve`, `_get_target_entity_types`, `_get_candidates_by_type`, `_filter_by_job_context`, `_score_by_keywords`, `_score_by_skills`, `_rank_candidates`, `_build_retrieved_evidence`, `_identify_missing_evidence`

## Functions

- `create_evidence_repository(profile: CandidateProfile)` (line 467) — Build EvidenceRepository from CandidateProfile.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__generate_tailored_resume|apps/candidate_intelligence/management/commands/generate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__resume_generation_report|apps/candidate_intelligence/management/commands/resume_generation_report.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_candidate_profile|apps/candidate_intelligence/management/commands/validate_candidate_profile.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_tailored_resume|apps/candidate_intelligence/management/commands/validate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

