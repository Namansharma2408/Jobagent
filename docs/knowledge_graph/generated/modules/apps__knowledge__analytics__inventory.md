---
kind: source-module
source_path: apps/knowledge/analytics/inventory.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: cf27dd5cd9b1cc510a7044b22e31e90a721a2c368aacb8dd4ee9c0398d09f5ec
---

# apps/knowledge/analytics/inventory.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/inventory.py` (sha256 `cf27dd5cd9b1cc51…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/inventory.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9461 bytes |
| Source sha256 | `cf27dd5cd9b1cc510a7044b22e31e90a721a2c368aacb8dd4ee9c0398d09f5ec` |

## Entry points

- `InventoryCounts` (public_class, line 10) — via `dataclass`
- `KnowledgeInventory` (public_class, line 61) — via `dataclass`
- `KnowledgeInventoryBuilder` (public_class, line 97)
- `create_knowledge_inventory` (public_function, line 239)

## Classes

- `InventoryCounts` (line 10) — Counts for all knowledge types.
  - methods: `to_dict`
- `KnowledgeInventory` (line 61) — Unified inventory of all knowledge in the system.
  - methods: `to_dict`
- `KnowledgeInventoryBuilder` (line 97) — Builds a unified knowledge inventory from all components.
  - methods: `__init__`, `build`, `_compute_knowledge_version`

## Functions

- `create_knowledge_inventory(core: KnowledgeCore)` (line 239) — Create a knowledge inventory from the core.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

