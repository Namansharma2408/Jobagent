---
kind: source-module
source_path: apps/forms/verifier.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 4778ad668e52dd99dad05d14809d5f7f61a892c2ff4bfa24c1d091d4a9b817bf
---

# apps/forms/verifier.py

Generated structural note. Source file is authoritative: `apps/forms/verifier.py` (sha256 `4778ad668e52dd99…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/verifier.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14721 bytes |
| Source sha256 | `4778ad668e52dd99dad05d14809d5f7f61a892c2ff4bfa24c1d091d4a9b817bf` |

## Entry points

- `FormVerifier` (public_class, line 20)

## Classes

- `FormVerifier` (line 20) — Verify against the LIVE browser state. Never rely on FormField.value because that is a snapshot captured before execution. This verifier intentionally re-reads Playwright.
  - methods: `__init__`, `_locator`, `verify`, `_verify_inner`, `verify_all_required`

## Functions

- `_norm(value: object)` (line 11)

## Imports (first-party)

- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__observability__pii|apps/observability/pii.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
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

