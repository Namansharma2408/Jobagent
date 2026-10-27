---
kind: source-module
source_path: scripts/generate_form_fixtures.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 69cfb38f04a942c10b7d1287504f6e285336d9815b7c1c655b2e14731b902a8f
---

# scripts/generate_form_fixtures.py

Generated structural note. Source file is authoritative: `scripts/generate_form_fixtures.py` (sha256 `69cfb38f04a942c1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/generate_form_fixtures.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 27121 bytes |
| Source sha256 | `69cfb38f04a942c10b7d1287504f6e285336d9815b7c1c655b2e14731b902a8f` |

## Entry points

- `esc` (public_function, line 31)
- `base_html` (public_function, line 41)
- `field_text` (public_function, line 143)
- `field_select` (public_function, line 177)
- `field_radio` (public_function, line 224)
- `field_checkbox` (public_function, line 283)
- `field_file` (public_function, line 313)
- `form_basic` (public_function, line 598)
- `form_phone_country_code` (public_function, line 637)
- `form_radio` (public_function, line 681)
- `form_checkbox` (public_function, line 716)
- `form_select` (public_function, line 744)
- `form_textarea` (public_function, line 783)
- `form_multiple_pages` (public_function, line 830)
- `field_textarea` (public_function, line 936)
- `form_dynamic` (public_function, line 964)
- `form_combobox` (public_function, line 1119)
- `form_file_upload` (public_function, line 1280)
- `form_validation` (public_function, line 1308)
- `main` (public_function, line 1451)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `esc(value: str)` (line 31)
- `base_html(title: str, body: str, script: str)` (line 41)
- `field_text(question: str, name: str, *, required: bool=True, input_type: str='text', placeholder: str='')` (line 143)
- `field_select(question: str, name: str, options: list[tuple[str, str]], *, required: bool=True)` (line 177)
- `field_radio(question: str, name: str, options: list[tuple[str, str]], *, required: bool=True)` (line 224)
- `field_checkbox(question: str, name: str, *, required: bool=True)` (line 283)
- `field_file(question: str, name: str, *, required: bool=True)` (line 313)
- `form_basic()` (line 598)
- `form_phone_country_code()` (line 637)
- `form_radio()` (line 681)
- `form_checkbox()` (line 716)
- `form_select()` (line 744)
- `form_textarea()` (line 783)
- `form_multiple_pages()` (line 830)
- `field_textarea(question: str, name: str)` (line 936)
- `form_dynamic()` (line 964)
- `form_combobox()` (line 1119)
- `form_file_upload()` (line 1280)
- `form_validation()` (line 1308)
- `main()` (line 1451)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

