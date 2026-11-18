---
kind: source-module
source_path: apps/candidate_intelligence/answering/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: a07bccafe0268843ec08686b0dc53d6312428bc9b889078724368b74afec1e4f
---

# apps/candidate_intelligence/answering/schemas.py

> Candidate Intelligence — Answer Generation Schemas.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/answering/schemas.py` (sha256 `a07bccafe0268843…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/answering/schemas.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5310 bytes |
| Source sha256 | `a07bccafe0268843ec08686b0dc53d6312428bc9b889078724368b74afec1e4f` |

## Entry points

- `AnswerStrategy` (public_class, line 11)
- `ValidationStatus` (public_class, line 20)
- `AnswerType` (public_class, line 28)
- `GeneratedAnswer` (public_class, line 42)
- `AnswerValidationResult` (public_class, line 101)
- `ApprovedAnswer` (public_class, line 123)
- `HumanReviewRequest` (public_class, line 152)

## Classes

- `AnswerStrategy` (line 11) — inherits str, Enum
- `ValidationStatus` (line 20) — inherits str, Enum
- `AnswerType` (line 28) — inherits str, Enum
- `GeneratedAnswer` (line 42) — inherits BaseModel — Structured generated answer with full traceability.
  - methods: `get_final_answer`, `is_ready_for_submission`
- `AnswerValidationResult` (line 101) — inherits BaseModel — Result of answer validation.
- `ApprovedAnswer` (line 123) — inherits BaseModel — Previously approved answer for reuse.
  - methods: `matches_context`
- `HumanReviewRequest` (line 152) — inherits BaseModel — Request for human clarification.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__adapters__ws1_adapters|apps/candidate_intelligence/adapters/ws1_adapters.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__test_candidate_intelligence|apps/candidate_intelligence/management/commands/test_candidate_intelligence.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__memory__approved_answers|apps/candidate_intelligence/memory/approved_answers.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__validation__validator|apps/candidate_intelligence/validation/validator.py]] — evidence: `static_import`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

