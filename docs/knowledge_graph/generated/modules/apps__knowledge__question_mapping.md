---
kind: source-module
source_path: apps/knowledge/question_mapping.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ff06c7a0ccd3b1849eeb1f021f2b9d0e7e9cd581abeef42c39a396c5d457188f
---

# apps/knowledge/question_mapping.py

> Question → canonical fact-key mapping (contract §§3, 15). Questions resolve to facts, never to independent static truth. Each mapping returns the canonical fact keys plus the context needed to select the active/temporal fact.

Generated structural note. Source file is authoritative: `apps/knowledge/question_mapping.py` (sha256 `ff06c7a0ccd3b184…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/question_mapping.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5462 bytes |
| Source sha256 | `ff06c7a0ccd3b1849eeb1f021f2b9d0e7e9cd581abeef42c39a396c5d457188f` |

## Entry points

- `map_question_to_facts` (public_function, line 17)
- `map_question_to_concept` (public_function, line 100)

## Classes

- None.

## Functions

- `map_question_to_facts(question: str)` (line 17) — Return (fact_keys, mapping_reason) for a question.
- `map_question_to_concept(question: str)` (line 100) — Match a question against the compiled ontology's concept matchers. Returns ``(canonical_id, source_type, source_key)``. The answer source is the ontology's own answer source for that concept, so a pr…

## Imports (first-party)

- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__compilation__rules|apps/knowledge/compilation/rules.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`
- [[apps__knowledge__truth_resolver|apps/knowledge/truth_resolver.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `static_import`

## Related tests

- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `name_heuristic`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

