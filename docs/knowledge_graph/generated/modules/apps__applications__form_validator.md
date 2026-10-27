---
kind: source-module
source_path: apps/applications/form_validator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 9750750439e36aec7aa342905f7756352a0ccfb013e84218c9470913f8738e14
---

# apps/applications/form_validator.py

Generated structural note. Source file is authoritative: `apps/applications/form_validator.py` (sha256 `9750750439e36aec…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/form_validator.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5594 bytes |
| Source sha256 | `9750750439e36aec7aa342905f7756352a0ccfb013e84218c9470913f8738e14` |

## Entry points

- `normalize` (public_function, line 27)
- `validate_answer` (public_function, line 37)
- `is_field_satisfied` (public_function, line 254)

## Classes

- None.

## Functions

- `normalize(value: str | None)` (line 27)
- `validate_answer(field: FormField, answer: str)` (line 37)
- `is_field_satisfied(field: FormField)` (line 254)

## Imports (first-party)

- [[apps__applications__form_parser|apps/applications/form_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__form|apps/applications/form.py]] — evidence: `static_import`
- [[apps__applications__form_ollama|apps/applications/form_ollama.py]] — evidence: `static_import`
- [[apps__applications__form_resolver|apps/applications/form_resolver.py]] — evidence: `static_import`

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

