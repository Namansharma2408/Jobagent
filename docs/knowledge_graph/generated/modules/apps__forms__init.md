---
kind: source-module
source_path: apps/forms/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: dcdab76774a8038849106589312a82b4129370c522e9702374b2df21886a3364
---

# apps/forms/__init__.py

Generated structural note. Source file is authoritative: `apps/forms/__init__.py` (sha256 `dcdab76774a80388…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/__init__.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 730 bytes |
| Source sha256 | `dcdab76774a8038849106589312a82b4129370c522e9702374b2df21886a3364` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__phone|apps/forms/phone.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`

## Dependents

- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`

## Related tests

- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

