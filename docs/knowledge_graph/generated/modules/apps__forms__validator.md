---
kind: source-module
source_path: apps/forms/validator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: ff45917082c2698e889a946e80b6bdda7eef49b7bdcc1758c0330abfe1a25e82
---

# apps/forms/validator.py

Generated structural note. Source file is authoritative: `apps/forms/validator.py` (sha256 `ff45917082c2698e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/validator.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15492 bytes |
| Source sha256 | `ff45917082c2698e889a946e80b6bdda7eef49b7bdcc1758c0330abfe1a25e82` |

## Entry points

- `FormValidator` (public_class, line 112)

## Classes

- `FormValidator` (line 112) — Validate a resolved answer against the CURRENT FormField model. This validator never assumes that a field containing the word "phone" is necessarily a phone-number field. For example: Phone country c…
  - methods: `validate`, `satisfied`, `readiness_report`, `unresolved`, `satisfied_status`, `can_proceed`

## Functions

- `_norm(value: object)` (line 46)
- `_option_matches(answer: str, label: str, value: str)` (line 55)

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

