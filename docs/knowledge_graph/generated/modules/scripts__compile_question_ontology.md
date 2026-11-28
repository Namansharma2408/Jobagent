---
kind: source-module
source_path: scripts/compile_question_ontology.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: d5f6c19864f3df6ad0d2eaa417680322cab41a78b06579c1e7fb41549b502c7f
---

# scripts/compile_question_ontology.py

Generated structural note. Source file is authoritative: `scripts/compile_question_ontology.py` (sha256 `d5f6c19864f3df6a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/compile_question_ontology.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 921 bytes |
| Source sha256 | `d5f6c19864f3df6ad0d2eaa417680322cab41a78b06579c1e7fb41549b502c7f` |

## Entry points

- `main` (public_function, line 14)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `main()` (line 14)

## Imports (first-party)

- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `name_heuristic`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

