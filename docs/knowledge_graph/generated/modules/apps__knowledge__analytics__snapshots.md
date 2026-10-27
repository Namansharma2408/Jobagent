---
kind: source-module
source_path: apps/knowledge/analytics/snapshots.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: e1bc796adc19e518315c47e644dc4a1d748c4b4cfa7031f9024a96248cbd6f93
---

# apps/knowledge/analytics/snapshots.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/snapshots.py` (sha256 `e1bc796adc19e518…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/snapshots.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 21054 bytes |
| Source sha256 | `e1bc796adc19e518315c47e644dc4a1d748c4b4cfa7031f9024a96248cbd6f93` |

## Entry points

- `KnowledgeSnapshot` (public_class, line 15) — via `dataclass`
- `SnapshotDiff` (public_class, line 100) — via `dataclass`
- `SnapshotManager` (public_class, line 177)
- `create_snapshot_manager` (public_function, line 503)

## Classes

- `KnowledgeSnapshot` (line 15) — A snapshot of the knowledge base at a point in time.
  - methods: `to_dict`, `from_dict`
- `SnapshotDiff` (line 100) — Diff between two snapshots.
  - methods: `to_dict`, `to_text`
- `SnapshotManager` (line 177) — Manages knowledge snapshots, diffs, and rollbacks.
  - methods: `__init__`, `create_snapshot`, `_save_snapshot`, `load_snapshot`, `list_snapshots`, `diff_snapshots`, `rollback_to_snapshot`, `delete_snapshot`, `cleanup_old_snapshots`

## Functions

- `create_snapshot_manager(core: KnowledgeCore, snapshot_dir: str='config/snapshots')` (line 503) — Create a snapshot manager.

## Imports (first-party)

- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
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

