---
kind: source-module
source_path: apps/knowledge/rules/profile.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 70f1ab6f1bf5c8cc9f25bb24c112d6ec8a994951e9248913513c43e8faa9ad7b
---

# apps/knowledge/rules/profile.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/profile.py` (sha256 `70f1ab6f1bf5c8cc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/profile.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2121 bytes |
| Source sha256 | `70f1ab6f1bf5c8cc9f25bb24c112d6ec8a994951e9248913513c43e8faa9ad7b` |

## Entry points

- `ProfileDirectRule` (public_class, line 9)
- `get_direct_profile_fact` (public_function, line 71)

## Classes

- `ProfileDirectRule` (line 9) — inherits BaseRule — Rules for direct profile fact lookups.
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`

## Functions

- `get_direct_profile_fact(fact_key: str, fact_store, entity_registry, clock)` (line 71) — Convenience function for direct profile fact lookup.

## Imports (first-party)

- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__rules__init|apps/knowledge/rules/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

