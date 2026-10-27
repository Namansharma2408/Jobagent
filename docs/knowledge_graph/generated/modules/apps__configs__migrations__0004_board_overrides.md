---
kind: source-module
source_path: apps/configs/migrations/0004_board_overrides.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: 65503f90d1c739a3c9d6c16780261494318c3a8b0bcd706fbd0ca790647c09d7
---

# apps/configs/migrations/0004_board_overrides.py

Generated structural note. Source file is authoritative: `apps/configs/migrations/0004_board_overrides.py` (sha256 `65503f90d1c739a3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/migrations/0004_board_overrides.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 627 bytes |
| Source sha256 | `65503f90d1c739a3c9d6c16780261494318c3a8b0bcd706fbd0ca790647c09d7` |

## Entry points

- `Migration` (public_class, line 6)

## Classes

- `Migration` (line 6) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

