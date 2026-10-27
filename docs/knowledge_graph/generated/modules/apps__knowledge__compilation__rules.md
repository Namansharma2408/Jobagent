---
kind: source-module
source_path: apps/knowledge/compilation/rules.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: b242d84464aa837b6953e49ee3c0dcd2d5f80e5ace70bdf7e5c624b65712e738
---

# apps/knowledge/compilation/rules.py

Generated structural note. Source file is authoritative: `apps/knowledge/compilation/rules.py` (sha256 `b242d84464aa837b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/compilation/rules.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14946 bytes |
| Source sha256 | `b242d84464aa837b6953e49ee3c0dcd2d5f80e5ace70bdf7e5c624b65712e738` |

## Entry points

- `ConceptSpec` (public_class, line 9) — via `dataclass(frozen=True)`

## Classes

- `ConceptSpec` (line 9)

## Functions

- `_m(*patterns: str)` (line 24)
- `_skill_extractor(raw_norm: str)` (line 58)
- `_generic_skill(raw_norm: str)` (line 77)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

