---
kind: source-module
source_path: apps/knowledge/rules/country.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: d95bdf3eab0d0a0cc64e1006eb449af9fffa1997b6c67a8f20c9c338311b77f8
---

# apps/knowledge/rules/country.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/country.py` (sha256 `d95bdf3eab0d0a0c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/country.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3843 bytes |
| Source sha256 | `d95bdf3eab0d0a0cc64e1006eb449af9fffa1997b6c67a8f20c9c338311b77f8` |

## Entry points

- `CountryRule` (public_class, line 38)
- `country_code_from_country` (public_function, line 120)
- `country_from_code` (public_function, line 126)

## Classes

- `CountryRule` (line 38) — inherits BaseRule — Rules for country and country code resolution.
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`, `_get_country_code`, `_get_country_from_code`

## Functions

- `country_code_from_country(country: str)` (line 120) — Get country code from country name.
- `country_from_code(code: str)` (line 126) — Get country name from country code.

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

