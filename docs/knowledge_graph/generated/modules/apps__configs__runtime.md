---
kind: source-module
source_path: apps/configs/runtime.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: 290101d1fc4b5551c419d50c0af86577485e597be91a6fffc81941f186c448dd
---

# apps/configs/runtime.py

Generated structural note. Source file is authoritative: `apps/configs/runtime.py` (sha256 `290101d1fc4b5551…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/runtime.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2853 bytes |
| Source sha256 | `290101d1fc4b5551c419d50c0af86577485e597be91a6fffc81941f186c448dd` |

## Entry points

- `get_runtime_config` (public_function, line 8)

## Classes

- None.

## Functions

- `get_runtime_config()` (line 8) — Return the canonical JobAgent configuration in the dictionary format currently expected by main.py and run_board().

## Imports (first-party)

- [[apps__configs__models|apps/configs/models.py]] — evidence: `static_import`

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

