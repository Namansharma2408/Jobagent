---
kind: source-module
source_path: apps/knowledge/mappings/patterns.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ee5a64ae8947403ac42bd965771b8a09d2c3677825c7ef3c92019294b0726297
---

# apps/knowledge/mappings/patterns.py

Generated structural note. Source file is authoritative: `apps/knowledge/mappings/patterns.py` (sha256 `ee5a64ae8947403a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/mappings/patterns.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20423 bytes |
| Source sha256 | `ee5a64ae8947403ac42bd965771b8a09d2c3677825c7ef3c92019294b0726297` |

## Entry points

- `QuestionPattern` (public_class, line 12) — via `dataclass`
- `SemanticCluster` (public_class, line 94) — via `dataclass`
- `OptionSemantic` (public_class, line 129) — via `dataclass`
- `RuleCandidate` (public_class, line 162) — via `dataclass`
- `EntityCandidate` (public_class, line 187) — via `dataclass`
- `FactRequirement` (public_class, line 212) — via `dataclass`
- `PatternNormalizer` (public_class, line 234)
- `PatternGeneralizer` (public_class, line 393)
- `PatternClusterer` (public_class, line 465)
- `get_pattern_normalizer` (public_function, line 535)
- `get_pattern_generalizer` (public_function, line 542)
- `get_pattern_clusterer` (public_function, line 549)

## Classes

- `QuestionPattern` (line 12) — Reusable semantic pattern for question interpretation. Represents: normalized_pattern -> intent + entity_slot + parameters
  - methods: `to_dict`, `from_dict`, `matches_question`, `record_usage`, `record_validation`
- `SemanticCluster` (line 94) — Cluster of equivalent question patterns mapping to same concept.
  - methods: `to_dict`
- `OptionSemantic` (line 129) — Learned semantic meaning of a form option in a specific concept context.
  - methods: `to_dict`
- `RuleCandidate` (line 162) — A missing rule discovered from repeated patterns.
  - methods: `to_dict`
- `EntityCandidate` (line 187) — A missing entity discovered from repeated mentions.
  - methods: `to_dict`
- `FactRequirement` (line 212) — A missing canonical fact required for a rule.
  - methods: `to_dict`
- `PatternNormalizer` (line 234) — Normalizes questions preserving semantics while removing noise.
  - methods: `normalize`, `extract_threshold`, `has_negation`, `extract_comparison`
- `PatternGeneralizer` (line 393) — Generalizes question patterns to parameterized templates.
  - methods: `__init__`, `generalize`, `_normalize_for_generalization`, `_identify_entity_slot`, `_create_parameterized_pattern`
- `PatternClusterer` (line 465) — Groups semantically equivalent patterns into clusters.
  - methods: `__init__`, `add_pattern`, `get_cluster`, `get_pattern_cluster`, `all_clusters`, `should_promote_cluster`

## Functions

- `get_pattern_normalizer()` (line 535)
- `get_pattern_generalizer(entity_registry=None)` (line 542)
- `get_pattern_clusterer()` (line 549)

## Imports (first-party)

- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__deduplication|apps/knowledge/analytics/deduplication.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__init|apps/knowledge/mappings/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`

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

