---
kind: source-module
source_path: apps/applications/form_resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: e6f793d06b58d6d0cf09fcbb3fcb2a7c47827e3d2c62f6f45a081267a13a0d27
---

# apps/applications/form_resolver.py

Generated structural note. Source file is authoritative: `apps/applications/form_resolver.py` (sha256 `e6f793d06b58d6d0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/form_resolver.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 33757 bytes |
| Source sha256 | `e6f793d06b58d6d0cf09fcbb3fcb2a7c47827e3d2c62f6f45a081267a13a0d27` |

## Entry points

- `normalize` (public_function, line 901)
- `deterministic_answer` (public_function, line 942)
- `FormResolver` (public_class, line 1299)

## Classes

- `FormResolver` (line 1299)
  - methods: `__init__`, `resolve`

## Functions

- `normalize(value: str)` (line 901)
- `_matches(text: str, alias: str)` (line 905)
- `_profile_value(key: str, profile: dict[str, Any])` (line 912)
- `deterministic_answer(field: FormField, profile: dict[str, Any])` (line 942) — Resolve a form field using only trusted deterministic data. Resolution priority: 1. Highly specific semantic cases 2. Explicit knowledge/profile aliases 3. Generic alias mapping 4. default_answers 5.…

## Imports (first-party)

- [[apps__applications__form_parser|apps/applications/form_parser.py]] — evidence: `static_import`
- [[apps__applications__form_validator|apps/applications/form_validator.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__form|apps/applications/form.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

