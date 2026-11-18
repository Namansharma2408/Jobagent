---
kind: source-module
source_path: apps/candidate_intelligence/answering/orchestrator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 0668e5723b777b4f831c6b00fc1bb2732e94e4e2d6c1e828e9dfd704d57b9cd5
---

# apps/candidate_intelligence/answering/orchestrator.py

> Candidate Intelligence — Answer Orchestrator. Routes questions to appropriate answer strategies based on category, evidence, and risk.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/answering/orchestrator.py` (sha256 `0668e5723b777b4f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/answering/orchestrator.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 29648 bytes |
| Source sha256 | `0668e5723b777b4f831c6b00fc1bb2732e94e4e2d6c1e828e9dfd704d57b9cd5` |

## Entry points

- `AnswerOrchestrator` (public_class, line 21)

## Classes

- `AnswerOrchestrator` (line 21) — Main orchestrator for answer generation.
  - methods: `__init__`, `generate_answer`, `_select_strategy`, `_execute_strategy`, `_direct_retrieval`, `_calculated`, `_approved_reuse`, `_template_generation`, `_llm_generation`, `_build_evidence_based_answer`, `_human_review`, `_enforce_length_limits`, `_validate_options`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__experience__calculator|apps/candidate_intelligence/experience/calculator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

