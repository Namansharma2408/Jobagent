---
kind: source-module
source_path: apps/knowledge/facts/store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ec87f699e0dc5352554ed7c9ff3586ae7bfa52bc6b7b56c5059cd82f96ecce38
---

# apps/knowledge/facts/store.py

Generated structural note. Source file is authoritative: `apps/knowledge/facts/store.py` (sha256 `ec87f699e0dc5352…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/facts/store.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23378 bytes |
| Source sha256 | `ec87f699e0dc5352554ed7c9ff3586ae7bfa52bc6b7b56c5059cd82f96ecce38` |

## Entry points

- `FactSource` (public_class, line 11)
- `FactStatus` (public_class, line 26)
- `FactType` (public_class, line 36)
- `FactProvenance` (public_class, line 81) — via `dataclass`
- `Fact` (public_class, line 125) — via `dataclass`
- `FactStore` (public_class, line 263)
- `create_fact_store` (public_function, line 506)
- `create_fact_from_profile` (public_function, line 510)
- `load_profile_into_fact_store` (public_function, line 604)

## Classes

- `FactSource` (line 11) — inherits str, Enum
- `FactStatus` (line 26) — inherits str, Enum
- `FactType` (line 36) — inherits str, Enum
- `FactProvenance` (line 81)
  - methods: `to_dict`, `from_dict`
- `Fact` (line 125)
  - methods: `to_dict`, `from_dict`, `is_active`, `get_value`, `get_typed_value`
- `FactStore` (line 263) — Canonical fact store for applicant facts. Stores explicit facts with provenance, types, and versioning. Does NOT store derived answers - those are computed by the rule engine.
  - methods: `__init__`, `_load`, `load`, `_save`, `get`, `get_value`, `set`, `get_active`, `get_by_context`, `supersede`, `delete`, `all_facts`, `get_by_prefix`, `get_by_type`, `get_by_source`, `iter_facts`, `count`, `clear`

## Functions

- `create_fact_store(path: str | Path='config/facts.json')` (line 506)
- `create_fact_from_profile(profile: dict[str, Any])` (line 510) — Create canonical facts from the existing profile.json.
- `load_profile_into_fact_store(profile_path: str | Path, facts_path: str | Path='config/facts.json')` (line 604) — Load profile.json into the canonical fact store.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__analytics__conflicts|apps/knowledge/analytics/conflicts.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__quality|apps/knowledge/analytics/quality.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__snapshots|apps/knowledge/analytics/snapshots.py]] — evidence: `static_import`
- [[apps__knowledge__canonical_seed|apps/knowledge/canonical_seed.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__facts__init|apps/knowledge/facts/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__facts__provenance|apps/knowledge/facts/provenance.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__rules__authorization|apps/knowledge/rules/authorization.py]] — evidence: `static_import`
- [[apps__knowledge__rules__country|apps/knowledge/rules/country.py]] — evidence: `static_import`
- [[apps__knowledge__rules__date|apps/knowledge/rules/date.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`
- [[apps__knowledge__rules__experience|apps/knowledge/rules/experience.py]] — evidence: `static_import`
- [[apps__knowledge__rules__profile|apps/knowledge/rules/profile.py]] — evidence: `static_import`
- [[scripts__migrate_truth_contract|scripts/migrate_truth_contract.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/facts.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

