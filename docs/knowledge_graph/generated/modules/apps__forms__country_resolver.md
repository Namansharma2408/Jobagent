---
kind: source-module
source_path: apps/forms/country_resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: e60c9cdb560b5ed2a367d6bdd287a992cdc255fe91799fd952c38712244eca77
---

# apps/forms/country_resolver.py

Generated structural note. Source file is authoritative: `apps/forms/country_resolver.py` (sha256 `e60c9cdb560b5ed2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/country_resolver.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10996 bytes |
| Source sha256 | `e60c9cdb560b5ed2a367d6bdd287a992cdc255fe91799fd952c38712244eca77` |

## Entry points

- `CountryCodeResult` (public_class, line 10) — via `dataclass`
- `CountryCodeResolver` (public_class, line 17)
- `create_country_resolver` (public_function, line 320)

## Classes

- `CountryCodeResult` (line 10)
- `CountryCodeResolver` (line 17) — Specialized deterministic handler for country and country-code selectors. Recognizes from: - question, label, placeholder - option list - profile location - profile phone country information Does NOT…
  - methods: `__init__`, `_get_profile_country`, `classify_field`, `_options_look_like_country_codes`, `_options_look_like_countries`, `resolve`, `_resolve_country_code`, `_resolve_country`

## Functions

- `create_country_resolver(profile: dict[str, Any])` (line 320)

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

