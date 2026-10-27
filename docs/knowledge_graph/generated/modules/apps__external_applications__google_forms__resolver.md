---
kind: source-module
source_path: apps/external_applications/google_forms/resolver.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 57e0b7e1335d2f5840e5f1800e6e154df48ab6aa5c582375d485d55ea828ad3c
---

# apps/external_applications/google_forms/resolver.py

> Answer resolution for Google Forms fields. Reuses the existing deterministic profile/knowledge resolver (FormResolver) instead of building a parallel profile system.

Generated structural note. Source file is authoritative: `apps/external_applications/google_forms/resolver.py` (sha256 `57e0b7e1335d2f58…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/google_forms/resolver.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4087 bytes |
| Source sha256 | `57e0b7e1335d2f5840e5f1800e6e154df48ab6aa5c582375d485d55ea828ad3c` |

## Entry points

- `resolve_answers` (public_function, line 58)
- `match_option` (public_function, line 107)
- `resolve_resume_path` (public_function, line 133)

## Classes

- None.

## Functions

- `_build_form_field(raw: dict[str, Any])` (line 32)
- `resolve_answers(fields: list[dict[str, Any]], *, profile: dict[str, Any], knowledge_path: str='config/knowledge.json', resume_path: str='')` (line 58) — Resolve an answer for every field. Returns (resolved_fields, unresolved_questions). Every resolved field dict gains a "resolved_answer" key.
- `match_option(options: list[dict[str, Any]], answer: str)` (line 107) — Match a resolved answer to one of the field's option labels.
- `resolve_resume_path(profile: dict[str, Any], configured: str='')` (line 133) — Resume path from env override, then profile; None if missing.

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

