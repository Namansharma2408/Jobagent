---
kind: source-module
source_path: apps/knowledge/compilation/validate.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: f7990b9890f08ac9d25510aa091d1cd7db0071ffe8e07c0a004a6f146fd035ad
---

# apps/knowledge/compilation/validate.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/validate.py` (sha256 `f7990b9890f08ac9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/validate.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2755 bytes |
| Source sha256 | `f7990b9890f08ac9d25510aa091d1cd7db0071ffe8e07c0a004a6f146fd035ad` |

## Entry points

- `validate_compiled` (public_function, line 11)

## Classes

- None.

## Functions

- `validate_compiled(artifacts: dict)` (line 11)

## Imports (first-party)

- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `static_import`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

