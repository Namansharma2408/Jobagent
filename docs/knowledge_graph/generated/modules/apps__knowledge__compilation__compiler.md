---
kind: source-module
source_path: apps/knowledge/compilation/compiler.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ca53b7789d0c10aa024ecb07d8526e9ad65ab0103605090b9f9d87f06cabeb99
---

# apps/knowledge/compilation/compiler.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/compiler.py` (sha256 `ca53b7789d0c10aa…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/compiler.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10863 bytes |
| Source sha256 | `ca53b7789d0c10aa024ecb07d8526e9ad65ab0103605090b9f9d87f06cabeb99` |

## Entry points

- `compile_questions` (public_function, line 93)

## Classes

- None.

## Functions

- `_sha(path: Path)` (line 46)
- `_extract_parameters(spec, normalized: str)` (line 50)
- `compile_questions(questions: list[dict], harvest_run_id: str)` (line 93)

## Imports (first-party)

- [[apps__knowledge__compilation__normalize|apps/knowledge/compilation/normalize.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__rules|apps/knowledge/compilation/rules.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__report|apps/knowledge/compilation/report.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__validate|apps/knowledge/compilation/validate.py]] — evidence: `static_import`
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

