---
kind: source-module
source_path: scripts/migrate_knowledge_db.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 68ef75324b42da99b8061cbef0f0a842530d2ceaaeb64456060e273e2f271fcb
---

# scripts/migrate_knowledge_db.py

Generated structural note. Source file is authoritative: `scripts/migrate_knowledge_db.py` (sha256 `68ef75324b42da99…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/migrate_knowledge_db.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 16390 bytes |
| Source sha256 | `68ef75324b42da99b8061cbef0f0a842530d2ceaaeb64456060e273e2f271fcb` |

## Entry points

- `embedding_to_blob` (public_function, line 37)
- `generate_embedding` (public_function, line 54)
- `build_embedding_text` (public_function, line 111)
- `as_int` (public_function, line 162)
- `as_float` (public_function, line 171)
- `answer_to_string` (public_function, line 180)
- `load_json` (public_function, line 194)
- `migrate` (public_function, line 209)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `embedding_to_blob(embedding: list[float] | None)` (line 37)
- `generate_embedding(text: str)` (line 54)
- `build_embedding_text(question: Question)` (line 111)
- `as_int(value)` (line 162)
- `as_float(value)` (line 171)
- `answer_to_string(answer)` (line 180)
- `load_json(path: Path)` (line 194)
- `migrate()` (line 209)

## Imports (first-party)

- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`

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

