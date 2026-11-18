---
kind: source-module
source_path: apps/application_intelligence/resume/renderer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: e07fb6d442876ad039e6a8532239b6bbde9a44fa5988f026de0720d0a3572db5
---

# apps/application_intelligence/resume/renderer.py

> Application Intelligence — Resume Renderer and Verifier. Renders tailored resume to PDF and verifies output.

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/renderer.py` (sha256 `e07fb6d442876ad0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/renderer.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7886 bytes |
| Source sha256 | `e07fb6d442876ad039e6a8532239b6bbde9a44fa5988f026de0720d0a3572db5` |

## Entry points

- `ResumeRenderer` (public_class, line 16)
- `ResumeVerifier` (public_class, line 168)

## Classes

- `ResumeRenderer` (line 16) — Renders tailored resume to PDF using LaTeX or HTML-to-PDF.
  - methods: `__init__`, `render_to_pdf`, `_render_latex`, `_compile_latex`, `_render_html`, `_build_html`, `_html_to_pdf`, `_save_text`
- `ResumeVerifier` (line 168) — Verifies rendered PDF contains expected content.
  - methods: `__init__`, `verify_pdf`, `_extract_pdf_text`

## Functions

- None.

## Imports (first-party)

- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__tailor|apps/application_intelligence/resume/tailor.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

