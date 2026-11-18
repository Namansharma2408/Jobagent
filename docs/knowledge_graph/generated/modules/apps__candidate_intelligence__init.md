---
kind: source-module
source_path: apps/candidate_intelligence/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: d754f1435e4f0b5578c57c323cabc3c03061e02f87500964d0cdfbca7057d226
---

# apps/candidate_intelligence/__init__.py

> Candidate Intelligence — Package Initialization.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/__init__.py` (sha256 `d754f1435e4f0b55…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/__init__.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3259 bytes |
| Source sha256 | `d754f1435e4f0b5578c57c323cabc3c03061e02f87500964d0cdfbca7057d226` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__candidate_intelligence__adapters__ws1_adapters|apps/candidate_intelligence/adapters/ws1_adapters.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__experience__calculator|apps/candidate_intelligence/experience/calculator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__memory__approved_answers|apps/candidate_intelligence/memory/approved_answers.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__profile__schemas|apps/candidate_intelligence/profile/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__retrieval__retriever|apps/candidate_intelligence/retrieval/retriever.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__validation__validator|apps/candidate_intelligence/validation/validator.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__management__commands__test_candidate_intelligence|apps/candidate_intelligence/management/commands/test_candidate_intelligence.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

