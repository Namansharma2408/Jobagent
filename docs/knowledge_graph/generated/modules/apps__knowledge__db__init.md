---
kind: source-module
source_path: apps/knowledge/db/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ff1a053bfd57606bed5f7557e3c17618917111b702c4ab05130890e315dda3df
---

# apps/knowledge/db/__init__.py

Generated structural note. Source file is authoritative: `apps/knowledge/db/__init__.py` (sha256 `ff1a053bfd57606b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/db/__init__.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1342 bytes |
| Source sha256 | `ff1a053bfd57606bed5f7557e3c17618917111b702c4ab05130890e315dda3df` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`
- [[apps__knowledge__db__fts|apps/knowledge/db/fts.py]] — evidence: `static_import`
- [[apps__knowledge__db__models|apps/knowledge/db/models.py]] — evidence: `static_import`
- [[apps__knowledge__db__repository|apps/knowledge/db/repository.py]] — evidence: `static_import`

## Dependents

- [[apps__questions__apps|apps/questions/apps.py]] — evidence: `static_import`
- [[scripts__migrate_knowledge_db|scripts/migrate_knowledge_db.py]] — evidence: `static_import`
- [[scripts__migrate_knowledge_to_graph|scripts/migrate_knowledge_to_graph.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `static_import`
- [[tests__test_graph_migration|tests/test_graph_migration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `test_reference`
- [[tests__test_graph_migration|tests/test_graph_migration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

