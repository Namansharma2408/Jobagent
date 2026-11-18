---
kind: source-module
source_path: apps/application_intelligence/resume/renderers.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 580941d271db63c0ae0cf17f154c102add6b7b5b57aa552a3856c82fb20a8528
---

# apps/application_intelligence/resume/renderers.py

> Application Intelligence — LaTeX Resume Renderer and PDF Validator. Renders tailored resume to PDF using LaTeX template with safety features: - Proper LaTeX escaping - Template loading with clear error messages - Tectonic/pdflatex compilation - PDF validation (page count, ATS, text extraction) - Two-page constraint enforcement

Generated structural note. Source file is authoritative: `apps/application_intelligence/resume/renderers.py` (sha256 `580941d271db63c0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/resume/renderers.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20791 bytes |
| Source sha256 | `580941d271db63c0ae0cf17f154c102add6b7b5b57aa552a3856c82fb20a8528` |

## Entry points

- `escape_latex` (public_function, line 52)
- `escape_latex_bullet` (public_function, line 92)
- `TemplateError` (public_class, line 102)
- `ResumeTemplate` (public_class, line 107)
- `LaTeXRenderer` (public_class, line 178)
- `PDFValidator` (public_class, line 305)
- `render_resume_to_pdf` (public_function, line 523)
- `render_resume_dry_run` (public_function, line 559)

## Classes

- `TemplateError` (line 102) — inherits Exception — Raised when template operations fail.
- `ResumeTemplate` (line 107) — Manages LaTeX resume template loading and validation.
  - methods: `__init__`, `load`, `get_jinja_env`, `render`
- `LaTeXRenderer` (line 178) — Renders tailored resume to PDF using LaTeX.
  - methods: `__init__`, `render_to_pdf`, `_build_latex`, `_compile_latex`
- `PDFValidator` (line 305) — Validates generated PDF for ATS compatibility, page count, and content integrity.
  - methods: `__init__`, `validate`, `_extract_text`, `_count_pages`, `_check_ats_compatibility`, `_check_content_integrity`, `_check_reading_order`, `_check_hyperlinks`, `_check_fonts`

## Functions

- `escape_latex(text: str, preserve_commands: bool=True)` (line 52) — Escape LaTeX special characters in text. Args: text: Text to escape preserve_commands: If True, don't escape characters inside LaTeX commands Returns: LaTeX-safe text
- `_escape_plain(text: str)` (line 85) — Escape all LaTeX special characters in plain text.
- `escape_latex_bullet(text: str)` (line 92) — Escape text for use in a LaTeX bullet point.
- `render_resume_to_pdf(tailored: TailoredResume, output_path: str, template_dir: str=None, compiler: str='tectonic', validate: bool=True, max_pages: int=2)` (line 523) — Complete rendering pipeline: LaTeX -> PDF -> Validation. Returns: Tuple of (success, validation_report, message)
- `render_resume_dry_run(tailored: TailoredResume, output_dir: str='/tmp')` (line 559) — Generate LaTeX source without compiling to PDF.

## Imports (first-party)

- [[apps__application_intelligence__resume__schemas|apps/application_intelligence/resume/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__management__commands__generate_tailored_resume|apps/candidate_intelligence/management/commands/generate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__regenerate_tailored_resume|apps/candidate_intelligence/management/commands/regenerate_tailored_resume.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__management__commands__validate_tailored_resume|apps/candidate_intelligence/management/commands/validate_tailored_resume.py]] — evidence: `static_import`
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

