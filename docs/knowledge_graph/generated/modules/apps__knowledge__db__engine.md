---
kind: source-module
source_path: apps/knowledge/db/engine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: dcce85e584e375ee7abd3aeff813a107b86ba238218c9f8c72baef2dc24ddc28
---

# apps/knowledge/db/engine.py

Generated structural note. Source file is authoritative: `apps/knowledge/db/engine.py` (sha256 `dcce85e584e375ee…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/db/engine.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 671 bytes |
| Source sha256 | `dcce85e584e375ee7abd3aeff813a107b86ba238218c9f8c72baef2dc24ddc28` |

## Entry points

- `Base` (public_class, line 37)
- `get_session` (public_function, line 41)

## Classes

- `Base` (line 37) — inherits DeclarativeBase

## Functions

- `get_session()` (line 41)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__models|apps/knowledge/db/models.py]] — evidence: `static_import`
- [[apps__questions__apps|apps/questions/apps.py]] — evidence: `static_import`
- [[scripts__migrate_knowledge_db|scripts/migrate_knowledge_db.py]] — evidence: `static_import`
- [[scripts__migrate_knowledge_to_graph|scripts/migrate_knowledge_to_graph.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

