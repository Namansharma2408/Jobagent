---
kind: source-module
source_path: apps/knowledge/analytics/usage.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: dfa343df5c045288c5e4a5fdd35ea46869802437a03a18bd64ffaf3194d74e1d
---

# apps/knowledge/analytics/usage.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/usage.py` (sha256 `dfa343df5c045288…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/usage.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9786 bytes |
| Source sha256 | `dfa343df5c045288c5e4a5fdd35ea46869802437a03a18bd64ffaf3194d74e1d` |

## Entry points

- `UsageStats` (public_class, line 12) — via `dataclass`
- `KnowledgeTemperature` (public_class, line 38) — via `dataclass`
- `UsageAnalyzer` (public_class, line 83)
- `create_usage_analyzer` (public_function, line 256)

## Classes

- `UsageStats` (line 12) — Usage statistics for a knowledge item.
  - methods: `success_rate`, `is_stale`
- `KnowledgeTemperature` (line 38) — Temperature classification for knowledge items.
  - methods: `classify`
- `UsageAnalyzer` (line 83) — Analyzes usage patterns across all knowledge types.
  - methods: `__init__`, `collect_usage_stats`, `get_temperature_distribution`, `get_hot_knowledge`, `get_cold_knowledge`, `get_stale_candidates`, `get_usage_summary`

## Functions

- `create_usage_analyzer(core: KnowledgeCore)` (line 256) — Create a usage analyzer.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__drift|apps/knowledge/analytics/drift.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__gaps|apps/knowledge/analytics/gaps.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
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

