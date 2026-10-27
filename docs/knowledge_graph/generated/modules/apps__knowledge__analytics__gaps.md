---
kind: source-module
source_path: apps/knowledge/analytics/gaps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 2a588f7b8dcdb10936c335f8e526d8fe7291c937008a52beea4f3bbfbbc0bd52
---

# apps/knowledge/analytics/gaps.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/gaps.py` (sha256 `2a588f7b8dcdb109…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/gaps.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13569 bytes |
| Source sha256 | `2a588f7b8dcdb10936c335f8e526d8fe7291c937008a52beea4f3bbfbbc0bd52` |

## Entry points

- `GapRecommendation` (public_class, line 12) — via `dataclass`
- `GapAnalyzer` (public_class, line 38)
- `create_gap_analyzer` (public_function, line 343)

## Classes

- `GapRecommendation` (line 12) — A prioritized knowledge gap recommendation.
  - methods: `to_dict`
- `GapAnalyzer` (line 38) — Analyzes missing knowledge gaps and prioritizes them by ROI.
  - methods: `__init__`, `analyze_gaps`, `_analyze_missing_rules`, `_analyze_missing_entities`, `_analyze_missing_facts`, `_estimate_rule_impact`, `_estimate_entity_impact`, `_estimate_fact_impact`, `_calculate_priority`, `generate_roi_report`, `get_learning_prioritization`

## Functions

- `create_gap_analyzer(core: KnowledgeCore)` (line 343) — Create a gap analyzer.

## Imports (first-party)

- [[apps__knowledge__analytics__usage|apps/knowledge/analytics/usage.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`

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

