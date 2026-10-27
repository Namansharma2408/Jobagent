---
kind: source-module
source_path: apps/observability/pii.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: f2a5e25fd31221f599d543cf36cd587fc7fe0707b9dd6c3ed0c8c91fa18522f3
---

# apps/observability/pii.py

> PII masking for logs — Phase 0 item 4. Rules: - phone: keep country prefix + last 2 digits, mask middle: +91********13 - email: keep first 2 chars of local part + domain: na***@e***.com - tokens / passwords / cookies / secrets / api keys: fully redacted. - generic values: truncate to avoid dumping JD blobs.

Generated structural note. Source file is authoritative: `apps/observability/pii.py` (sha256 `f2a5e25fd31221f5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/pii.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3625 bytes |
| Source sha256 | `f2a5e25fd31221f599d543cf36cd587fc7fe0707b9dd6c3ed0c8c91fa18522f3` |

## Entry points

- `mask_phone` (public_function, line 22)
- `mask_email` (public_function, line 39)
- `is_sensitive_key` (public_function, line 54)
- `mask_value` (public_function, line 58)
- `truncate_for_log` (public_function, line 80)
- `sanitize_for_log` (public_function, line 87)

## Classes

- None.

## Functions

- `mask_phone(value: object)` (line 22)
- `mask_email(value: object)` (line 39)
- `is_sensitive_key(key: object)` (line 54)
- `mask_value(value: object, *, field_hint: str='')` (line 58) — Mask a value for logging given an optional field hint.
- `truncate_for_log(value: object, max_len: int=120)` (line 80)
- `sanitize_for_log(message: str)` (line 87) — Best-effort redaction of emails/phones/tokens inside free text.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`
- [[apps__observability__field_trace|apps/observability/field_trace.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

