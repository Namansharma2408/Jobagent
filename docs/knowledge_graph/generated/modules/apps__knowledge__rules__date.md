---
kind: source-module
source_path: apps/knowledge/rules/date.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 671f8979760e6ab04375524b7b5b28d58816b6e6788fa4c223a2fe90a39ba458
---

# apps/knowledge/rules/date.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/date.py` (sha256 `671f8979760e6ab0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/date.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4052 bytes |
| Source sha256 | `671f8979760e6ab04375524b7b5b28d58816b6e6788fa4c223a2fe90a39ba458` |

## Entry points

- `DateRule` (public_class, line 10)
- `age_years` (public_function, line 107)
- `years_since` (public_function, line 115)

## Classes

- `DateRule` (line 10) — inherits BaseRule — Rules for date-based calculations.
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`, `_parse_date`, `_calculate_years`

## Functions

- `age_years(date_of_birth: str, fact_store, entity_registry, clock)` (line 107)
- `years_since(start_date: str, fact_store, entity_registry, clock)` (line 115)

## Imports (first-party)

- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__rules__init|apps/knowledge/rules/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`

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

