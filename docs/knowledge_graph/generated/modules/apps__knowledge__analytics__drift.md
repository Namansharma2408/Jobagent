---
kind: source-module
source_path: apps/knowledge/analytics/drift.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 2c574ac445e8186fd678189ab76e0ab78c3259b96669a60b7e99f1d5c7385e25
---

# apps/knowledge/analytics/drift.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/drift.py` (sha256 `2c574ac445e8186f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/drift.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10732 bytes |
| Source sha256 | `2c574ac445e8186fd678189ab76e0ab78c3259b96669a60b7e99f1d5c7385e25` |

## Entry points

- `DriftMetrics` (public_class, line 14) — via `dataclass`
- `ResolutionDistribution` (public_class, line 65) — via `dataclass`
- `DriftAnalyzer` (public_class, line 81)
- `create_drift_analyzer` (public_function, line 258)

## Classes

- `DriftMetrics` (line 14) — Metrics for knowledge drift detection.
  - methods: `to_dict`
- `ResolutionDistribution` (line 65) — Resolution path distribution analysis.
  - methods: `to_dict`
- `DriftAnalyzer` (line 81) — Analyzes knowledge drift over time.
  - methods: `__init__`, `analyze_drift`, `get_resolution_distribution`, `track_resolution_trend`, `check_drift_alerts`

## Functions

- `create_drift_analyzer(core: KnowledgeCore)` (line 258) — Create a drift analyzer.

## Imports (first-party)

- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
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

