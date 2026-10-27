---
kind: source-module
source_path: apps/knowledge/facts/entities.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: a760d502c453b48367b8091f191d2aa9d763a66712d1725ac818b4c4b890bf51
---

# apps/knowledge/facts/entities.py

Generated structural note. Source file is authoritative: `apps/knowledge/facts/entities.py` (sha256 `a760d502c453b483…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/facts/entities.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17906 bytes |
| Source sha256 | `a760d502c453b48367b8091f191d2aa9d763a66712d1725ac818b4c4b890bf51` |

## Entry points

- `EntityType` (public_class, line 8)
- `EntityAlias` (public_class, line 29) — via `dataclass`
- `CanonicalEntity` (public_class, line 40) — via `dataclass`
- `EntityRegistry` (public_class, line 124)
- `get_entity_registry` (public_function, line 437)

## Classes

- `EntityType` (line 8) — inherits str, Enum
- `EntityAlias` (line 29)
- `CanonicalEntity` (line 40)
  - methods: `add_alias`, `get_all_names`, `get_authoritative_names`, `get_candidate_names`, `promote_alias`, `suspend_alias`, `matches`
- `EntityRegistry` (line 124) — Registry of canonical entities with aliases. Provides deterministic entity normalization.
  - methods: `__init__`, `initialize_defaults`, `get`, `get_by_name`, `resolve`, `find_in_text`, `add_entity`, `add_alias`, `promote_alias`, `suspend_alias`, `all_entities`, `get_by_type`

## Functions

- `get_entity_registry()` (line 437)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

