---
kind: source-module
source_path: scripts/migrate_knowledge_to_sqlite.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: d26d4568494e0e9d9382d3246d5b27feba47d4d29bdc284029dff88817d8a14d
---

# scripts/migrate_knowledge_to_sqlite.py

> Migrate JobAgent knowledge.json -> SQLite. Usage from project root: python scripts/migrate_knowledge_to_sqlite.py Default: config/knowledge.json -> data/jobagent.db

Generated structural note. Source file is authoritative: `scripts/migrate_knowledge_to_sqlite.py` (sha256 `d26d4568494e0e9d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/migrate_knowledge_to_sqlite.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 9542 bytes |
| Source sha256 | `d26d4568494e0e9d9382d3246d5b27feba47d4d29bdc284029dff88817d8a14d` |

## Entry points

- `now` (public_function, line 88)
- `answer_to_text` (public_function, line 92)
- `int_value` (public_function, line 100)
- `float_value` (public_function, line 107)
- `migrate` (public_function, line 114)
- `main` (public_function, line 299)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `now()` (line 88)
- `answer_to_text(answer)` (line 92)
- `int_value(value)` (line 100)
- `float_value(value)` (line 107)
- `migrate(json_path: Path, db_path: Path, replace: bool)` (line 114)
- `main()` (line 299)

## Data model

- SQL table `question_aliases` created or referenced here.
- SQL table `question_keywords` created or referenced here.
- SQL table `questions` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

