---
kind: source-module
source_path: scripts/migrate_knowledge_to_graph.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: be26228cb6eeede691f2ecabada3a5f6b6fb30b50b450add50aeb0f9c28f69cc
---

# scripts/migrate_knowledge_to_graph.py

> Migrate knowledge.json + profile.json into the SQLite knowledge graph. Idempotent: entities are deduped by (entity_type, normalized_name), facts by (subject, predicate, object). Re-running only updates values. Usage: python scripts/migrate_knowledge_to_graph.py # live DB python scripts/migrate_knowledge_to_graph.py --db PATH # dry-run copy

Generated structural note. Source file is authoritative: `scripts/migrate_knowledge_to_graph.py` (sha256 `be26228cb6eeede6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/migrate_knowledge_to_graph.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 14095 bytes |
| Source sha256 | `be26228cb6eeede691f2ecabada3a5f6b6fb30b50b450add50aeb0f9c28f69cc` |

## Entry points

- `migrate_profile` (public_function, line 61)
- `migrate_knowledge` (public_function, line 297)
- `seed_defaults` (public_function, line 386)
- `main` (public_function, line 393)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `_as_float(value)` (line 40)
- `_clean(value)` (line 49)
- `migrate_profile(session, repo: GraphRepository)` (line 61)
- `migrate_knowledge(session, repo: GraphRepository)` (line 297)
- `seed_defaults(session)` (line 386)
- `main()` (line 393)

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`
- [[tests__test_graph_migration|tests/test_graph_migration.py]] — evidence: `name_heuristic`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

