---
kind: source-module
source_path: apps/forms/executor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 4fbaf140ab47496a90202d43ff04d1e69a3b4f7624ff168c9d183c59dccb6816
---

# apps/forms/executor.py

Generated structural note. Source file is authoritative: `apps/forms/executor.py` (sha256 `4fbaf140ab47496a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/executor.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 50459 bytes |
| Source sha256 | `4fbaf140ab47496a90202d43ff04d1e69a3b4f7624ff168c9d183c59dccb6816` |

## Entry points

- `FormExecutor` (public_class, line 70)

## Classes

- `FormExecutor` (line 70) — Apply a resolved answer to the LIVE DOM. Contract: fill(...) -> (success, reason) The executor never claims success merely because Playwright did not throw. For important controls it verifies the bro…
  - methods: `_locator`, `fill`, `_select`, `_radio`, `_checkbox`, `_file`, `_combobox`, `_read_live_value`, `_already_filled`

## Functions

- `_norm(value: object)` (line 37)
- `_should_log_performance()` (line 46)
- `_pause(scope, page, ms: int)` (line 50) — Bounded settle wait that works for Page and Frame scopes. ``Frame`` has no ``wait_for_timeout``; prefer the owning page, then the scope itself, then a plain sleep. Never raises.

## Imports (first-party)

- [[apps__applications__easy_apply|apps/applications/easy_apply.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__upload_status|apps/forms/upload_status.py]] — evidence: `static_import`
- [[apps__observability__field_trace|apps/observability/field_trace.py]] — evidence: `static_import`
- [[apps__observability__pii|apps/observability/pii.py]] — evidence: `static_import`

## Dependents

- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`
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

Environment variables:
- `PERFORMANCE_DEBUG`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

