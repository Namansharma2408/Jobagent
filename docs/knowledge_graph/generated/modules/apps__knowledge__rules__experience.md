---
kind: source-module
source_path: apps/knowledge/rules/experience.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 33696cb52419387da6b8f0d7f6f4c152cc3a0b5036643c7a29141d21fa224f7b
---

# apps/knowledge/rules/experience.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/experience.py` (sha256 `33696cb52419387d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/experience.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9481 bytes |
| Source sha256 | `33696cb52419387da6b8f0d7f6f4c152cc3a0b5036643c7a29141d21fa224f7b` |

## Entry points

- `ExperienceRule` (public_class, line 10)
- `experience_years` (public_function, line 217)
- `experience_months` (public_function, line 227)
- `experience_days` (public_function, line 235)

## Classes

- `ExperienceRule` (line 10) — inherits BaseRule — Rules for calculating experience duration from start dates or direct years.
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`, `_extract_skill_years`, `_parse_date`, `_calculate_years`, `_calculate_months`

## Functions

- `experience_years(skill: str, fact_store, entity_registry, clock)` (line 217) — Convenience function for experience years.
- `experience_months(skill: str, fact_store, entity_registry, clock)` (line 227)
- `experience_days(skill: str, fact_store, entity_registry, clock)` (line 235)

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

