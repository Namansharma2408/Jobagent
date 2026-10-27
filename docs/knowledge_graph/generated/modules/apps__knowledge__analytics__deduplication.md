---
kind: source-module
source_path: apps/knowledge/analytics/deduplication.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 8ba6f03066d901a8118cfad5f0f5f2ebb7c2c562e73fd104fd3aedc6f817a693
---

# apps/knowledge/analytics/deduplication.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/deduplication.py` (sha256 `8ba6f03066d901a8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/deduplication.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14258 bytes |
| Source sha256 | `8ba6f03066d901a8118cfad5f0f5f2ebb7c2c562e73fd104fd3aedc6f817a693` |

## Entry points

- `DuplicateGroup` (public_class, line 13) — via `dataclass`
- `DuplicateDetector` (public_class, line 31)
- `create_duplicate_detector` (public_function, line 365)

## Classes

- `DuplicateGroup` (line 13) — A group of duplicate items.
  - methods: `to_dict`
- `DuplicateDetector` (line 31) — Detects exact and semantic duplicates across all knowledge types.
  - methods: `__init__`, `find_all_duplicates`, `_find_fact_duplicates`, `_find_mapping_duplicates`, `_find_alias_duplicates`, `_find_pattern_duplicates`, `_find_cluster_duplicates`, `_find_option_semantic_duplicates`, `_find_semantic_mapping_duplicates`, `_mappings_semantically_equivalent`, `_normalize_parameters`, `_normalize_for_comparison`, `_patterns_semantically_similar`, `_find_semantic_pattern_duplicates`, `_patterns_semantically_equivalent`

## Functions

- `create_duplicate_detector(core: KnowledgeCore)` (line 365) — Create a duplicate detector.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__init|apps/knowledge/analytics/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__curation|apps/knowledge/analytics/curation.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__health|apps/knowledge/analytics/health.py]] — evidence: `static_import`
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

