---
kind: source-module
source_path: apps/knowledge/compilation/pipeline.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 0276a44cb508591c9d1b7ae146e9a4551106827b32415cb3aeeb70ffe868353b
---

# apps/knowledge/compilation/pipeline.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/pipeline.py` (sha256 `0276a44cb508591c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/pipeline.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3543 bytes |
| Source sha256 | `0276a44cb508591c9d1b7ae146e9a4551106827b32415cb3aeeb70ffe868353b` |

## Entry points

- `build` (public_function, line 18)

## Classes

- None.

## Functions

- `_read_questions(questions_path: Path)` (line 13)
- `build(harvest_dir: Path, out_dir: Path)` (line 18)

## Imports (first-party)

- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__report|apps/knowledge/compilation/report.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__rules|apps/knowledge/compilation/rules.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__validate|apps/knowledge/compilation/validate.py]] — evidence: `static_import`

## Dependents

- [[scripts__compile_question_ontology|scripts/compile_question_ontology.py]] — evidence: `static_import`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

