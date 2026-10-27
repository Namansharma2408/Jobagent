---
kind: source-module
source_path: apps/browser/detector.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 7c7ad2adbf14657d7505c692666b45946d92225db44c242d8440ad5a20d939b4
---

# apps/browser/detector.py

Generated structural note. Source file is authoritative: `apps/browser/detector.py` (sha256 `7c7ad2adbf14657d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/detector.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8635 bytes |
| Source sha256 | `7c7ad2adbf14657d7505c692666b45946d92225db44c242d8440ad5a20d939b4` |

## Entry points

- `is_security_challenge` (public_function, line 84)
- `is_search_page` (public_function, line 124)
- `find_easy_apply` (public_function, line 133)
- `find_external_apply` (public_function, line 157)
- `has_application_dialog` (public_function, line 187)
- `has_application_fields` (public_function, line 211)
- `is_review_page` (public_function, line 247)
- `is_submitted` (public_function, line 291)
- `detect_state` (public_function, line 306)

## Classes

- None.

## Functions

- `_body_text(page: Page)` (line 41)
- `_has_challenge_content(page: Page)` (line 48) — Check for actual challenge content on the page, not just URL markers.
- `is_security_challenge(page: Page)` (line 84) — Enhanced security challenge detection that validates actual challenge content.
- `is_search_page(page: Page)` (line 124)
- `find_easy_apply(page: Page)` (line 133)
- `find_external_apply(page: Page)` (line 157)
- `has_application_dialog(page: Page)` (line 187)
- `has_application_fields(page: Page)` (line 211) — Only used after Easy Apply has been clicked. We deliberately do NOT use the existence of inputs on a /jobs/view/ page to classify that page as an application form.
- `is_review_page(page: Page)` (line 247) — Return True only when the active application dialog contains a genuine final "Submit Application" control.
- `is_submitted(page: Page)` (line 291)
- `detect_state(page: Page, previous_state: WorkflowState | None=None)` (line 306)

## Imports (first-party)

- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__browser__state|apps/browser/state.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[scripts__profile_real_browser_8d|scripts/profile_real_browser_8d.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

