---
kind: source-module
source_path: apps/candidate_intelligence/validation/validator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 9d9e94a231a9bdcee2f534791278bf87e00682b868a60e3e3824e737fd433f8d
---

# apps/candidate_intelligence/validation/validator.py

> Candidate Intelligence — Answer Validation. Validates generated answers against evidence, job context, and form constraints.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/validation/validator.py` (sha256 `9d9e94a231a9bdce…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/validation/validator.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13290 bytes |
| Source sha256 | `9d9e94a231a9bdcee2f534791278bf87e00682b868a60e3e3824e737fd433f8d` |

## Entry points

- `AnswerValidator` (public_class, line 22)
- `ConsistencyValidator` (public_class, line 253)
- `ClaimValidator` (public_class, line 311)

## Classes

- `AnswerValidator` (line 22) — Validates generated answers for factual accuracy and compliance.
  - methods: `__init__`, `validate`, `_validate_evidence_support`, `_claims_match`, `_validate_job_relevance`, `_validate_length`, `_validate_options`, `_validate_format`, `_validate_factual_consistency`, `_determine_status`
- `ConsistencyValidator` (line 253) — Validates consistency across multiple answers in an application.
  - methods: `__init__`, `add_answer`, `validate_consistency`
- `ClaimValidator` (line 311) — Uses LLM to validate claims against evidence (secondary check).
  - methods: `__init__`, `validate_claims`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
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

