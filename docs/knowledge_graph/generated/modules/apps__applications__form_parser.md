---
kind: source-module
source_path: apps/applications/form_parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 0b648efff3cac865a9c39e09f407c8d0e1f296ce93401b9393f6dd484b620383
---

# apps/applications/form_parser.py

Generated structural note. Source file is authoritative: `apps/applications/form_parser.py` (sha256 `0b648efff3cac865…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/form_parser.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23208 bytes |
| Source sha256 | `0b648efff3cac865a9c39e09f407c8d0e1f296ce93401b9393f6dd484b620383` |

## Entry points

- `LocatorSpec` (public_class, line 11) — via `dataclass`
- `FormProcessResult` (public_class, line 18) — via `dataclass`
- `FormOption` (public_class, line 27) — via `dataclass`
- `FormField` (public_class, line 34) — via `dataclass`
- `clean_text` (public_function, line 77)
- `canonicalize` (public_function, line 83)
- `extract_form_fields` (public_function, line 315)
- `form_signature` (public_function, line 825)
- `wait_for_form_stable` (public_function, line 859)

## Classes

- `LocatorSpec` (line 11)
- `FormProcessResult` (line 18)
- `FormOption` (line 27)
- `FormField` (line 34)
  - methods: `actionable`, `is_choice`

## Functions

- `clean_text(value: str | None)` (line 77)
- `canonicalize(question: str)` (line 83)
- `_attr(tag: Tag, name: str)` (line 92)
- `_selector_value(value: str)` (line 99)
- `_locator_for(tag: Tag, soup: BeautifulSoup)` (line 105)
- `_nearest_question_text(tag: Tag)` (line 181)
- `_label_for(tag: Tag, soup: BeautifulSoup)` (line 207)
- `_required(tag: Tag, context: str='')` (line 239)
- `_select_options(tag: Tag)` (line 248)
- `_field_from_tag(tag: Tag, soup: BeautifulSoup, *, group_question: str='', group_name: str='')` (line 257)
- `extract_form_fields(html: str)` (line 315)
- `form_signature(fields: list[FormField])` (line 825)
- `wait_for_form_stable(page: Page, *, timeout_ms: int=8000, stable_ms: int=500)` (line 859) — Take repeated Playwright HTML snapshots until the parsed form becomes non-empty and stable.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__form|apps/applications/form.py]] — evidence: `static_import`
- [[apps__applications__form_ollama|apps/applications/form_ollama.py]] — evidence: `static_import`
- [[apps__applications__form_resolver|apps/applications/form_resolver.py]] — evidence: `static_import`
- [[apps__applications__form_validator|apps/applications/form_validator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

