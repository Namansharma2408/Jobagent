---
kind: source-module
source_path: apps/profile/validation.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: ca87bed41d2c612bec08dca61c3c546c3efb512aaa9e2134ac5d52c77161fabf
---

# apps/profile/validation.py

> Portable type validation for canonical facts. No silent coercion.

Generated structural note. Source file is authoritative: `apps/profile/validation.py` (sha256 `ca87bed41d2c612b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/validation.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3592 bytes |
| Source sha256 | `ca87bed41d2c612bec08dca61c3c546c3efb512aaa9e2134ac5d52c77161fabf` |

## Entry points

- `FactValidationError` (public_class, line 17)
- `validate_value` (public_function, line 21)

## Classes

- `FactValidationError` (line 17) — inherits ValueError

## Functions

- `validate_value(value: Any, value_type: str)` (line 21) — Return (value_text, value_json) or raise FactValidationError. Empty string/None is NOT a valid verified value for scalar types; callers must keep facts unresolved instead. Boolean False and numeric 0…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `static_import`
- [[apps__profile__management__commands__profile_facts|apps/profile/management/commands/profile_facts.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[scripts__complete_profile_facts|scripts/complete_profile_facts.py]] — evidence: `static_import`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `static_import`

## Related tests

- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `name_heuristic`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

