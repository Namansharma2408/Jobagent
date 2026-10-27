---
kind: source-module
source_path: apps/knowledge/analytics/orphans.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: fa93960f4d4aa046812e120e82d7a77b9d43280deab07f6374f98ba8b761a982
---

# apps/knowledge/analytics/orphans.py

Generated structural note. Source file is authoritative: `apps/knowledge/analytics/orphans.py` (sha256 `fa93960f4d4aa046…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/analytics/orphans.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11005 bytes |
| Source sha256 | `fa93960f4d4aa046812e120e82d7a77b9d43280deab07f6374f98ba8b761a982` |

## Entry points

- `OrphanRecord` (public_class, line 10) — via `dataclass`
- `OrphanDetector` (public_class, line 30)
- `create_orphan_detector` (public_function, line 279)

## Classes

- `OrphanRecord` (line 10) — An orphaned reference in the knowledge base.
  - methods: `to_dict`
- `OrphanDetector` (line 30) — Detects orphaned references across all knowledge types.
  - methods: `__init__`, `find_all_orphans`, `_find_mapping_entity_orphans`, `_find_pattern_entity_orphans`, `_find_cluster_pattern_orphans`, `_find_option_semantic_concept_orphans`, `_find_candidate_mapping_orphans`, `_find_fact_dependency_orphans`, `_find_rule_fact_orphans`

## Functions

- `create_orphan_detector(core: KnowledgeCore)` (line 279) — Create an orphan detector.

## Imports (first-party)

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`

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

