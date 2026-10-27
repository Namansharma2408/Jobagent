---
kind: source-module
source_path: apps/applications/exploration/iframe_scan.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: bc21ab61530e992fef4178238289961622cd15c72aa816e2618c5a9535db76f4
---

# apps/applications/exploration/iframe_scan.py

> Cross-origin iframe form inspection (scan-only, never fill/submit). Many custom career frontends (e.g. careers.airbnb.com) embed the real ATS application (e.g. job-boards.greenhouse.io/embed/...) in an ``<iframe>``. The page-level FormScanner cannot see inside, so this module: 1. enumerates frames and counts native controls per frame (passive), 2. runs the shared BULK_EXTRACT_JS inside the riches…

Generated structural note. Source file is authoritative: `apps/applications/exploration/iframe_scan.py` (sha256 `bc21ab61530e992f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/iframe_scan.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3733 bytes |
| Source sha256 | `bc21ab61530e992fef4178238289961622cd15c72aa816e2618c5a9535db76f4` |

## Entry points

- `frame_inventory` (public_function, line 29)
- `richest_form_frame` (public_function, line 71)
- `document_scan_fields` (public_function, line 86)
- `scan_frame_fields` (public_function, line 111)

## Classes

- None.

## Functions

- `frame_inventory(page)` (line 29)
- `richest_form_frame(page)` (line 71) — Return the richest non-challenge frame, or None. Delegates to the shared production selector (``apps.forms.scanner.find_application_frame``) so exploration and production choose the same frame. Chall…
- `document_scan_fields(page)` (line 86) — Document-forced scan bypassing dialog scoping. Delegates to the shared production extractor (``apps.forms.scanner._document_scope_extract``) + normalizer — the same code path the production ``FormSca…
- `scan_frame_fields(frame)` (line 111) — Fields inside one frame via the shared production ``scan_frame``.

## Imports (first-party)

- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

