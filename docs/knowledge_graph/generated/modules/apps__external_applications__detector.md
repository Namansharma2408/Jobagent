---
kind: source-module
source_path: apps/external_applications/detector.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 82fb444a69a48b323e8eb8c2ca9b15446672d3856bea91bac1a07a3212049369
---

# apps/external_applications/detector.py

> Centralized external application provider detection. All provider-specific URL checks live here so the rest of the codebase never hardcodes hostnames.

Generated structural note. Source file is authoritative: `apps/external_applications/detector.py` (sha256 `82fb444a69a48b32…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/detector.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1416 bytes |
| Source sha256 | `82fb444a69a48b323e8eb8c2ca9b15446672d3856bea91bac1a07a3212049369` |

## Entry points

- `detect_application_provider` (public_function, line 21)
- `is_external_application_url` (public_function, line 52)

## Classes

- None.

## Functions

- `detect_application_provider(url: str | None)` (line 21) — Classify an external application URL by provider. Returns GOOGLE_FORMS, UNKNOWN (a real external URL we do not have a worker for), or NONE (empty/invalid input).
- `is_external_application_url(url: str | None)` (line 52) — True when the URL looks like a real external application page.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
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

