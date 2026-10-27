---
kind: source-module
source_path: apps/knowledge/compilation/normalize.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: bbd8ccf7c449dfb74c97636dcaaf2cfeb4c72348a0faca85210cb5e740149bb2
---

# apps/knowledge/compilation/normalize.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/normalize.py` (sha256 `bbd8ccf7c449dfb7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/normalize.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 656 bytes |
| Source sha256 | `bbd8ccf7c449dfb74c97636dcaaf2cfeb4c72348a0faca85210cb5e740149bb2` |

## Entry points

- `normalize_text` (public_function, line 19)

## Classes

- None.

## Functions

- `normalize_text(text: str)` (line 19)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `static_import`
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

