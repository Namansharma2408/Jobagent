---
kind: source-module
source_path: apps/configs/migrations/0003_search_locations_and_budget.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: 625621892ba521eec4c5f70de2d88bcde34d883925718cae15f906a438199658
---

# apps/configs/migrations/0003_search_locations_and_budget.py

Generated structural note. Source file is authoritative: `apps/configs/migrations/0003_search_locations_and_budget.py` (sha256 `625621892ba521ee…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/migrations/0003_search_locations_and_budget.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1350 bytes |
| Source sha256 | `625621892ba521eec4c5f70de2d88bcde34d883925718cae15f906a438199658` |

## Entry points

- `populate_legacy_location` (public_function, line 4)
- `Migration` (public_class, line 12)

## Classes

- `Migration` (line 12) — inherits migrations.Migration

## Functions

- `populate_legacy_location(apps, schema_editor)` (line 4)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

