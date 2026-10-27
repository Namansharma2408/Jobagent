---
kind: source-module
source_path: scripts/migrate_applied_jobs.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 95061a306efb0cdb77cde4fb25d743a994f10df3a9586f8734068eab434845b0
---

# scripts/migrate_applied_jobs.py

> Migration script to move applied_jobs.json to SQLite database.

Generated structural note. Source file is authoritative: `scripts/migrate_applied_jobs.py` (sha256 `95061a306efb0cdb…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/migrate_applied_jobs.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 533 bytes |
| Source sha256 | `95061a306efb0cdb77cde4fb25d743a994f10df3a9586f8734068eab434845b0` |

## Entry points

- `main` (public_function, line 7)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `main()` (line 7)

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `data/applied_jobs.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

