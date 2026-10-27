---
kind: source-module
source_path: apps/knowledge/truth_resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 7c7ec58da64edabad58f371538a963a5f1882691d04b598805af26ab6e3d89f8
---

# apps/knowledge/truth_resolver.py

> Truth-first resolution pipeline (contract §21). 1. Normalize question 2. Classify question type (AnswerMode) 3. Retrieve semantic question matches (via question_mapping) 4. Retrieve candidate facts 5. Retrieve application/job context (caller-supplied) 6. Apply deterministic rules 7. Generate candidate answer 8. Run contradiction validator 9. Run confidence validator 10. Apply answer-mode policy 1…

Generated structural note. Source file is authoritative: `apps/knowledge/truth_resolver.py` (sha256 `7c7ec58da64edaba…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/truth_resolver.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8980 bytes |
| Source sha256 | `7c7ec58da64edabad58f371538a963a5f1882691d04b598805af26ab6e3d89f8` |

## Entry points

- `resolve_truth` (public_function, line 52)

## Classes

- None.

## Functions

- `resolve_truth(question: str, *, job_context: dict[str, Any] | None=None, allowed_options: list[str] | None=None, field_kind: str='')` (line 52) — Deterministic truth-first resolver. Never invents personal facts.

## Imports (first-party)

- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `static_import`

## Related tests

- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

