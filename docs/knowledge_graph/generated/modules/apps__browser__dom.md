---
kind: source-module
source_path: apps/browser/dom.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 3cffd012a1d5c6d39364373f3ff31845feedf717a75ae84157a08f22c58c69ca
---

# apps/browser/dom.py

Generated structural note. Source file is authoritative: `apps/browser/dom.py` (sha256 `3cffd012a1d5c6d3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/dom.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10826 bytes |
| Source sha256 | `3cffd012a1d5c6d39364373f3ff31845feedf717a75ae84157a08f22c58c69ca` |

## Entry points

- `detect_security` (public_function, line 143)
- `extract_application_controls` (public_function, line 152)
- `extract_navigation_controls` (public_function, line 204)
- `extract_form_fields` (public_function, line 272)
- `detect_confirmation` (public_function, line 361)
- `classify_page` (public_function, line 381)
- `extract_page_state` (public_function, line 409)
- `observe` (public_function, line 480)
- `compact_snapshot` (public_function, line 484)

## Classes

- None.

## Functions

- `_text(locator)` (line 43)
- `_aria(locator)` (line 50)
- `_name(locator)` (line 57)
- `_visible(locator)` (line 64)
- `_enabled(locator)` (line 71)
- `_candidate_id(locator, fallback: str)` (line 78)
- `_all_interactive(page: Page)` (line 101)
- `_application_container(page: Page)` (line 120) — Prefer the Easy Apply dialog/modal. This prevents LinkedIn's normal search/navigation inputs from being mistaken for application form fields.
- `detect_security(page: Page)` (line 143)
- `extract_application_controls(page: Page)` (line 152)
- `extract_navigation_controls(page: Page)` (line 204)
- `_interactive_from_container(container)` (line 253)
- `extract_form_fields(page: Page)` (line 272)
- `detect_confirmation(page: Page)` (line 361)
- `classify_page(page: Page)` (line 381)
- `extract_page_state(page: Page)` (line 409)
- `observe(page: Page)` (line 480)
- `compact_snapshot(snapshot: Any)` (line 484)

## Imports (first-party)

- [[apps__browser__state|apps/browser/state.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`

## Dependents

- [[dom_debug__0213623c|dom-debug.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

