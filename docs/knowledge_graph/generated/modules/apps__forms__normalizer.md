---
kind: source-module
source_path: apps/forms/normalizer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: fd805a0db621cbc5e066ed386b337ce6308d6fa691736af3649940add35b3105
---

# apps/forms/normalizer.py

Generated structural note. Source file is authoritative: `apps/forms/normalizer.py` (sha256 `fd805a0db621cbc5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/normalizer.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 943 bytes |
| Source sha256 | `fd805a0db621cbc5e066ed386b337ce6308d6fa691736af3649940add35b3105` |

## Entry points

- `clean_text` (public_function, line 7)
- `normalize` (public_function, line 11)
- `canonicalize` (public_function, line 18)
- `matches_alias` (public_function, line 24)

## Classes

- None.

## Functions

- `clean_text(value: object)` (line 7)
- `normalize(value: object)` (line 11)
- `canonicalize(value: object)` (line 18)
- `matches_alias(text: str, aliases: Iterable[str])` (line 24)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__questions__classifier|apps/application_intelligence/questions/classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__submitter|apps/external_applications/google_forms/submitter.py]] — evidence: `static_import`
- [[apps__forms__phone|apps/forms/phone.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

