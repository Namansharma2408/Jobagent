---
kind: source-module
source_path: apps/applications/exploration/redact.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 7dabf9eb68cb3d24d3875057a1ece2368d03c0115275cc0dc5f242c1b150696b
---

# apps/applications/exploration/redact.py

> Log privacy: redact secrets before anything is written to artifacts.

Generated structural note. Source file is authoritative: `apps/applications/exploration/redact.py` (sha256 `7dabf9eb68cb3d24…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/redact.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3039 bytes |
| Source sha256 | `7dabf9eb68cb3d24d3875057a1ece2368d03c0115275cc0dc5f242c1b150696b` |

## Entry points

- `scrub_pii` (public_function, line 32)
- `redact_value` (public_function, line 46)
- `redact_headers` (public_function, line 52)
- `redact_url` (public_function, line 62)
- `sanitize_text` (public_function, line 83)

## Classes

- None.

## Functions

- `scrub_pii(text: str, *, limit: int | None=None)` (line 32) — Mask filled applicant PII + opaque tokens in saved DOM/HTML blobs.
- `redact_value(value: str)` (line 46)
- `redact_headers(headers: dict)` (line 52)
- `redact_url(url: str)` (line 62)
- `sanitize_text(text: str, *, limit: int=2000)` (line 83)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__exploration__iframe_scan|apps/applications/exploration/iframe_scan.py]] — evidence: `static_import`
- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__recon|apps/applications/exploration/recon.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `static_import`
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

