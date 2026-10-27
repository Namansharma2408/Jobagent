---
kind: source-module
source_path: apps/external_applications/google_forms/submitter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 2c4d6aa4d0259f4317e645f8fd3d093b98575db1b9bbf9c9cc72a58dd0ca19ae
---

# apps/external_applications/google_forms/submitter.py

> Fill, validate, submit, and verify Google Forms applications.

Generated structural note. Source file is authoritative: `apps/external_applications/google_forms/submitter.py` (sha256 `2c4d6aa4d0259f43…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/google_forms/submitter.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7520 bytes |
| Source sha256 | `2c4d6aa4d0259f4317e645f8fd3d093b98575db1b9bbf9c9cc72a58dd0ca19ae` |

## Entry points

- `is_confirmation_text` (public_function, line 29)
- `is_confirmation_url` (public_function, line 36)
- `detect_submission_error` (public_function, line 52)
- `fill_form` (public_function, line 62)
- `validate_required` (public_function, line 204)
- `submit_form` (public_function, line 213)
- `verify_submission` (public_function, line 227)

## Classes

- None.

## Functions

- `is_confirmation_text(text: str | None)` (line 29)
- `is_confirmation_url(url: str | None)` (line 36)
- `detect_submission_error(text: str | None)` (line 52)
- `fill_form(page: Any, fields: list[dict[str, Any]])` (line 62) — Fill resolved fields in the page. Returns per-type counters.
- `_fill_one(page, field, answer, kind)` (line 84)
- `_match_option_label(options, answer)` (line 119)
- `_fill_checkbox(page, field, answer)` (line 136)
- `_is_affirmative(value: str)` (line 167)
- `_fill_select(page, field, answer)` (line 181)
- `validate_required(fields: list[dict[str, Any]])` (line 204) — Return required questions that still have no resolved answer.
- `submit_form(page: Any)` (line 213) — Click the form's submit control. Returns True when clicked.
- `verify_submission(page: Any)` (line 227) — Inspect the page after submission; return verification details.
- `_first_confirmation_line(body: str)` (line 260)

## Imports (first-party)

- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `static_import`

## Related tests

- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

