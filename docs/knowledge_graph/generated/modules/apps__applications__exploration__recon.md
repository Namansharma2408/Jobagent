---
kind: source-module
source_path: apps/applications/exploration/recon.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: ee7a09c6f289b792496acb1999146e44c78aac3cc1801a1c9db2b5072f365951
---

# apps/applications/exploration/recon.py

> Page reconnaissance helpers (navigation/DOM/a11y/network/console).

Generated structural note. Source file is authoritative: `apps/applications/exploration/recon.py` (sha256 `ee7a09c6f289b792…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/recon.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6254 bytes |
| Source sha256 | `ee7a09c6f289b792496acb1999146e44c78aac3cc1801a1c9db2b5072f365951` |

## Entry points

- `detect_challenge` (public_function, line 58)
- `NetworkTap` (public_class, line 66)
- `ConsoleTap` (public_class, line 106)
- `safe_evaluate` (public_function, line 139)
- `dom_counts` (public_function, line 146)
- `navigation_timing` (public_function, line 151)
- `accessibility_sample` (public_function, line 156)
- `iframe_inventory` (public_function, line 161)
- `validation_signals` (public_function, line 168)
- `page_text_sample` (public_function, line 185)
- `monotonic_ms` (public_function, line 192)

## Classes

- `NetworkTap` (line 66) — Collect request/response metadata only (no bodies, no secrets).
  - methods: `__init__`, `attach`, `_on_request`, `_on_response`
- `ConsoleTap` (line 106)
  - methods: `__init__`, `attach`, `_on_console`, `_on_page_error`

## Functions

- `detect_challenge(title: str, body_sample: str)` (line 58)
- `safe_evaluate(page, js: str, default)` (line 139)
- `dom_counts(page)` (line 146)
- `navigation_timing(page)` (line 151)
- `accessibility_sample(page)` (line 156)
- `iframe_inventory(page)` (line 161)
- `validation_signals(page)` (line 168)
- `page_text_sample(page, *, limit: int=3000)` (line 185)
- `monotonic_ms(start: float)` (line 192)

## Imports (first-party)

- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

