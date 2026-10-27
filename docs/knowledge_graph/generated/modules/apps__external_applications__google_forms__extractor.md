---
kind: source-module
source_path: apps/external_applications/google_forms/extractor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: e9d9584fd191f4549ec05f56967a0d40df56dee4db63d282b630bb4d09423935
---

# apps/external_applications/google_forms/extractor.py

> Browser-side bulk extraction of Google Forms structure. A single page.evaluate() collects the whole form so we avoid dozens of Python <-> browser round trips. Elements are tagged with a stable ``data-ja-idx`` attribute at extraction time so the submitter can target the exact element later.

Generated structural note. Source file is authoritative: `apps/external_applications/google_forms/extractor.py` (sha256 `e9d9584fd191f454…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/google_forms/extractor.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5634 bytes |
| Source sha256 | `e9d9584fd191f4549ec05f56967a0d40df56dee4db63d282b630bb4d09423935` |

## Entry points

- `extract_fields` (public_function, line 161)

## Classes

- None.

## Functions

- `extract_fields(page: Any)` (line 161) — Return the normalized field list for the current form page.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

