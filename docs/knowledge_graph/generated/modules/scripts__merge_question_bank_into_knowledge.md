---
kind: source-module
source_path: scripts/merge_question_bank_into_knowledge.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: bca2754d7cabdf2e800e343e32c19b72aa19470a0d50cce67d2b1dab96761dfc
---

# scripts/merge_question_bank_into_knowledge.py

> Merge the generated career question bank into knowledge.json. Input: data/question_bank/questions.json Existing knowledge: config/knowledge.json Output: config/knowledge.json Backup: config/knowledge.backup.<timestamp>.json The script NEVER overwrites an existing non-empty answer. Existing knowledge takes priority over the generated question bank.

Generated structural note. Source file is authoritative: `scripts/merge_question_bank_into_knowledge.py` (sha256 `bca2754d7cabdf2e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/merge_question_bank_into_knowledge.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 25180 bytes |
| Source sha256 | `bca2754d7cabdf2e800e343e32c19b72aa19470a0d50cce67d2b1dab96761dfc` |

## Entry points

- `normalize` (public_function, line 47)
- `is_empty_answer` (public_function, line 77)
- `load_json` (public_function, line 90)
- `write_json` (public_function, line 98)
- `get_answers_container` (public_function, line 133)
- `extract_entry_answer` (public_function, line 167)
- `find_existing_question` (public_function, line 182)
- `generate_key` (public_function, line 402)
- `create_entry` (public_function, line 669)
- `main` (public_function, line 763)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `normalize(text: Any)` (line 47)
- `is_empty_answer(value: Any)` (line 77)
- `load_json(path: Path)` (line 90)
- `write_json(path: Path, data: Any)` (line 98)
- `get_answers_container(knowledge: dict[str, Any])` (line 133) — Your knowledge.json normally has: { "version": "...", "answers": {...}, ... } Return the answers dictionary, creating it if necessary.
- `extract_entry_answer(entry: Any)` (line 167)
- `find_existing_question(question: dict[str, Any], answers: dict[str, Any])` (line 182) — Try to determine whether this canonical question already exists in knowledge.json. Matching priority: 1. semantic_key 2. canonical key 3. exact canonical question text 4. normalized question text 5.…
- `generate_key(question: dict[str, Any], answers: dict[str, Any])` (line 402) — Prefer meaningful semantic keys. Example: What is your salary expectation? -> salary_expectation If the generated question already has a useful question_id, we keep that only as a fallback.
- `create_entry(question: dict[str, Any], key: str)` (line 669)
- `main()` (line 763)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `name_heuristic`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `data/question_bank/questions.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

