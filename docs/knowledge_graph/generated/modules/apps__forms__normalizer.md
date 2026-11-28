---
kind: source-module
source_path: apps/forms/normalizer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 493255a6e183cd8dc3d91bb88d9fe7169782833cb37a16c6c84077b850b76465
---

# apps/forms/normalizer.py

Generated structural note. Source file is authoritative: `apps/forms/normalizer.py` (sha256 `493255a6e183cd8d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/normalizer.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1897 bytes |
| Source sha256 | `493255a6e183cd8dc3d91bb88d9fe7169782833cb37a16c6c84077b850b76465` |

## Entry points

- `clean_text` (public_function, line 8)
- `normalize` (public_function, line 12)
- `legacy_canonicalize` (public_function, line 19)
- `canonicalize` (public_function, line 28)
- `matches_alias` (public_function, line 47)

## Classes

- None.

## Functions

- `clean_text(value: object)` (line 8)
- `normalize(value: object)` (line 12)
- `legacy_canonicalize(value: object)` (line 19) — Pre-2026-11 canonical form: drops every non-ASCII character. Kept only so keys stored with it (knowledge.json) still match.
- `canonicalize(value: object)` (line 28) — Stable snake_case key for a question. Accented Latin letters are folded (inglés -> ingles) instead of being dropped (the old form produced "ingl_s"), and scripts without Latin letters (邮箱地址, メールアドレス)…
- `matches_alias(text: str, aliases: Iterable[str])` (line 47)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__questions__classifier|apps/application_intelligence/questions/classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__submitter|apps/external_applications/google_forms/submitter.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__forms__phone|apps/forms/phone.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

