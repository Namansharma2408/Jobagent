---
kind: source-module
source_path: apps/knowledge/rules/engine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: d08ccde3a8096b73764980159c04e35c2f241a95dfd21baaee12efcfb283005d
---

# apps/knowledge/rules/engine.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/engine.py` (sha256 `d08ccde3a8096b73…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/engine.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8298 bytes |
| Source sha256 | `d08ccde3a8096b73764980159c04e35c2f241a95dfd21baaee12efcfb283005d` |

## Entry points

- `RuleResult` (public_class, line 13) — via `dataclass`
- `Rule` (public_class, line 23) — via `dataclass`
- `RuleEngine` (public_class, line 35)
- `BaseRule` (public_class, line 204)
- `RuleRegistry` (public_class, line 252)
- `get_rule_registry` (public_function, line 275)

## Classes

- `RuleResult` (line 13)
- `Rule` (line 23)
- `RuleEngine` (line 35) — Deterministic rule engine for deriving answers from canonical facts. Rules are pure functions that take fact values and parameters, return computed answers.
  - methods: `__init__`, `_register_builtin_rules`, `register`, `get_rule`, `list_rules`, `_match_fact_keys`, `evaluate`, `evaluate_with_fallback`, `get_current_date`
- `BaseRule` (line 204) — inherits ABC
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`
- `RuleRegistry` (line 252) — Central registry for rule discovery.
  - methods: `__init__`, `register`, `get`, `get_by_intent`, `all_rules`

## Functions

- `get_rule_registry()` (line 275)

## Imports (first-party)

- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`
- [[apps__knowledge__rules__authorization|apps/knowledge/rules/authorization.py]] — evidence: `static_import`
- [[apps__knowledge__rules__country|apps/knowledge/rules/country.py]] — evidence: `static_import`
- [[apps__knowledge__rules__date|apps/knowledge/rules/date.py]] — evidence: `static_import`
- [[apps__knowledge__rules__experience|apps/knowledge/rules/experience.py]] — evidence: `static_import`
- [[apps__knowledge__rules__profile|apps/knowledge/rules/profile.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__rules__init|apps/knowledge/rules/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__rules__authorization|apps/knowledge/rules/authorization.py]] — evidence: `static_import`
- [[apps__knowledge__rules__country|apps/knowledge/rules/country.py]] — evidence: `static_import`
- [[apps__knowledge__rules__date|apps/knowledge/rules/date.py]] — evidence: `static_import`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `static_import`
- [[apps__knowledge__rules__experience|apps/knowledge/rules/experience.py]] — evidence: `static_import`
- [[apps__knowledge__rules__profile|apps/knowledge/rules/profile.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

