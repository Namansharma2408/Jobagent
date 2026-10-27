---
kind: source-module
source_path: apps/applications/form.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: d0ab0a0c0506c191024e075ef3008dc334761ce91b1c44195e53e5573194dae4
---

# apps/applications/form.py

Generated structural note. Source file is authoritative: `apps/applications/form.py` (sha256 `d0ab0a0c0506c191…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/form.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18216 bytes |
| Source sha256 | `d0ab0a0c0506c191024e075ef3008dc334761ce91b1c44195e53e5573194dae4` |

## Entry points

- `FormProcessResult` (public_class, line 22) — via `dataclass`
- `current_form_fields` (public_function, line 30)
- `inspect_form` (public_function, line 38)
- `fill_form_page` (public_function, line 399)
- `fill_known_fields` (public_function, line 712)
- `upload_resume` (public_function, line 741)

## Classes

- `FormProcessResult` (line 22)

## Functions

- `current_form_fields(page: Page)` (line 30)
- `inspect_form(page: Page)` (line 38)
- `_dialog_locator(page: Page)` (line 67)
- `_candidate_locator(page: Page, field: FormField)` (line 83)
- `_fill_native(locator, field: FormField, answer: str)` (line 112)
- `_fill_custom_combobox(page: Page, field: FormField, answer: str)` (line 343) — Conservative support for ARIA comboboxes. We only perform this when BeautifulSoup identified a role=combobox rather than blindly clicking arbitrary buttons.
- `fill_form_page(page: Page, profile: dict[str, Any], knowledge: KnowledgeBase, *, ollama: OllamaFormResolver | None=None, wait_for_stable: bool=True)` (line 399)
- `fill_known_fields(page: Page, profile: dict[str, Any])` (line 712) — Compatibility wrapper for your older application.py. It does NOT use Ollama.
- `upload_resume(page: Page, resume_path: str)` (line 741)

## Imports (first-party)

- [[apps__applications__form_ollama|apps/applications/form_ollama.py]] — evidence: `static_import`
- [[apps__applications__form_parser|apps/applications/form_parser.py]] — evidence: `static_import`
- [[apps__applications__form_resolver|apps/applications/form_resolver.py]] — evidence: `static_import`
- [[apps__applications__form_validator|apps/applications/form_validator.py]] — evidence: `static_import`
- [[apps__knowledge__knowledge|apps/knowledge/knowledge.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

