---
kind: source-module
source_path: apps/forms/upload_status.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 1741f6f28c43b8e5aa789a1e48358103f4307e6a8963f02ae60cc571ef19edfc
---

# apps/forms/upload_status.py

> Upload evidence classification (Phase: live Lever upload validation). Distinguishes Playwright-level file selection from application-level upload confirmation. A file-input operation returning without an exception is NOT success — it is only FILE_SELECTED until the UI provides observable confirmation.

Generated structural note. Source file is authoritative: `apps/forms/upload_status.py` (sha256 `1741f6f28c43b8e5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/upload_status.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7834 bytes |
| Source sha256 | `1741f6f28c43b8e5aa789a1e48358103f4307e6a8963f02ae60cc571ef19edfc` |

## Entry points

- `parse_accept` (public_function, line 27)
- `extension_allowed` (public_function, line 56)
- `is_readable` (public_function, line 66)
- `check_document` (public_function, line 73)
- `collect_upload_evidence` (public_function, line 98)
- `classify_upload` (public_function, line 190)

## Classes

- None.

## Functions

- `parse_accept(accept: str | None)` (line 27) — Parse an <input accept='...'> value into lowercase extensions.
- `extension_allowed(path: Path, accept: str | None)` (line 56)
- `is_readable(path: Path)` (line 66)
- `check_document(answer: str, accept: str | None=None, max_bytes: int=DEFAULT_MAX_BYTES)` (line 73) — Pre-attach checks: exists, readable, extension, size.
- `collect_upload_evidence(locator)` (line 98) — Best-effort observable upload evidence (sanitized: names only).
- `classify_upload(evidence: dict, expected_name: str='')` (line 190) — Map evidence to FILE_SELECTED / PENDING / CONFIRMED / REJECTED / UNVERIFIED.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

