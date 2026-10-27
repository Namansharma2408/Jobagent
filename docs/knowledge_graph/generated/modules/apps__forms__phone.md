---
kind: source-module
source_path: apps/forms/phone.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: d20acdfe875d794df6955a064f082eeb4b6331a25c0e4e6224e59096d376ac0b
---

# apps/forms/phone.py

Generated structural note. Source file is authoritative: `apps/forms/phone.py` (sha256 `d20acdfe875d794d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/phone.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 694 bytes |
| Source sha256 | `d20acdfe875d794df6955a064f082eeb4b6331a25c0e4e6224e59096d376ac0b` |

## Entry points

- `group_phone_fields` (public_function, line 7)

## Classes

- None.

## Functions

- `group_phone_fields(fields: list[FormField])` (line 7)

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

