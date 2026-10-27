---
kind: source-module
source_path: apps/knowledge/analytics/health.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: c6437aba0297be76ce361720b3bbd171a3fdc95841d43cd3098fc38ceaa92543
---

# apps/knowledge/analytics/health.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/health.py` (sha256 `c6437aba0297be76…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/health.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19254 bytes |
| Source sha256 | `c6437aba0297be76ce361720b3bbd171a3fdc95841d43cd3098fc38ceaa92543` |

## Entry points

- `HealthMetrics` (public_class, line 18) — via `dataclass`
- `PotentialAction` (public_class, line 45) — via `dataclass`
- `KnowledgeHealthReport` (public_class, line 66) — via `dataclass`
- `HealthReportGenerator` (public_class, line 185)
- `create_health_report` (public_function, line 452)

## Classes

- `HealthMetrics` (line 18) — Computed health metrics.
  - methods: `to_dict`
- `PotentialAction` (line 45) — A recommended curation action.
  - methods: `to_dict`
- `KnowledgeHealthReport` (line 66) — Complete knowledge health report.
  - methods: `to_dict`, `to_text`
- `HealthReportGenerator` (line 185) — Generates comprehensive knowledge health reports.
  - methods: `__init__`, `generate`, `_compute_metrics`, `_generate_recommendations`, `_determine_overall_health`

## Functions

- `create_health_report(core: KnowledgeCore)` (line 452) — Create a health report from the knowledge core.

## Imports (first-party)

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__indexes|apps/knowledge/analytics/indexes.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__inventory|apps/knowledge/analytics/inventory.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__orphans|apps/knowledge/analytics/orphans.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__cli|apps/knowledge/analytics/cli.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__maintenance|apps/knowledge/analytics/maintenance.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

