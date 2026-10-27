---
kind: source-module
source_path: apps/knowledge/rules/authorization.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 2e1d1216a108ae1133b698d10b977bc6bed7933b2f3b31639b5cbc51bce82b35
---

# apps/knowledge/rules/authorization.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/authorization.py` (sha256 `2e1d1216a108ae11…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/authorization.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3448 bytes |
| Source sha256 | `2e1d1216a108ae1133b698d10b977bc6bed7933b2f3b31639b5cbc51bce82b35` |

## Entry points

- `AuthorizationRule` (public_class, line 9)
- `work_authorization` (public_function, line 92)
- `sponsorship_required` (public_function, line 100)

## Classes

- `AuthorizationRule` (line 9) — inherits BaseRule — Rules for work authorization and sponsorship.
  - methods: `rule_ids`, `name`, `description`, `version`, `confidence`, `input_fact_keys`, `parameters`, `output_type`, `evaluate`

## Functions

- `work_authorization(target_country: str, fact_store, entity_registry, clock)` (line 92)
- `sponsorship_required(fact_store, entity_registry, clock)` (line 100)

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

