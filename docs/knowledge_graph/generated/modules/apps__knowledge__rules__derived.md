---
kind: source-module
source_path: apps/knowledge/rules/derived.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: aa53e5d4bc84daf4eb317e9ff221036dd328854acf67b37d425c4f418453325a
---

# apps/knowledge/rules/derived.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/derived.py` (sha256 `aa53e5d4bc84daf4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/derived.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7104 bytes |
| Source sha256 | `aa53e5d4bc84daf4eb317e9ff221036dd328854acf67b37d425c4f418453325a` |

## Entry points

- `DerivedAnswer` (public_class, line 12) — via `dataclass`
- `DerivedAnswerEngine` (public_class, line 25)
- `create_derived_answer_engine` (public_function, line 186)

## Classes

- `DerivedAnswer` (line 12)
- `DerivedAnswerEngine` (line 25) — Central engine for computing derived answers from canonical facts. Maps: concept + entity + parameters -> rule -> answer
  - methods: `__init__`, `_register_concept_mappings`, `derive`, `derive_experience_years`, `derive_experience_months`, `derive_country_code`, `derive_work_authorization`, `derive_sponsorship_required`, `_build_explanation`

## Functions

- `create_derived_answer_engine(fact_store: FactStore, entity_registry: EntityRegistry, clock: Any=None)` (line 186)

## Imports (first-party)

- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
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

