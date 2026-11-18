---
kind: source-module
source_path: apps/candidate_intelligence/orchestrator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: b9b93863f3b0cc8c15b06d11eca7434b2b2151b228823d213147d876b2aa0c8e
---

# apps/candidate_intelligence/orchestrator.py

> Candidate Intelligence — Main Orchestrator. Coordinates the complete candidate intelligence pipeline: profile loading → evidence building → retrieval → answer generation → validation

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/orchestrator.py` (sha256 `b9b93863f3b0cc8c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/orchestrator.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12213 bytes |
| Source sha256 | `b9b93863f3b0cc8c15b06d11eca7434b2b2151b228823d213147d876b2aa0c8e` |

## Entry points

- `CandidateIntelligenceOrchestrator` (public_class, line 27)
- `create_orchestrator` (public_function, line 277)
- `quick_answer` (public_function, line 288)

## Classes

- `CandidateIntelligenceOrchestrator` (line 27) — Main orchestrator for candidate intelligence operations.
  - methods: `__init__`, `generate_answer`, `generate_answers_batch`, `create_tailored_resume`, `approve_answer`, `get_approved_answer`, `get_profile_summary`, `get_evidence_summary`, `search_evidence`

## Functions

- `create_orchestrator(ollama_model: str='qwen3.5:9b', approved_answers_path: str='/home/naman/CodeFiles/Jobagent/data/approved_answers.jsonl')` (line 277) — Create a fully initialized orchestrator.
- `quick_answer(question: str, category: str='TECHNICAL_EXPERIENCE', subcategory: str='PROGRAMMING_LANGUAGE', job_context: JobContext=None)` (line 288) — Quick answer generation for testing.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__memory__approved_answers|apps/candidate_intelligence/memory/approved_answers.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__retrieval__retriever|apps/candidate_intelligence/retrieval/retriever.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__validation__validator|apps/candidate_intelligence/validation/validator.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

