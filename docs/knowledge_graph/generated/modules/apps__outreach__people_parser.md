---
kind: source-module
source_path: apps/outreach/people_parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: c76a2dad3237df96d3024f6c92d474f5e929d935380e66e1524cb0ecb582c6c1
---

# apps/outreach/people_parser.py

> Deterministic LinkedIn People-page HTML parser. LIVE PAGE HTML -> normalized person records -> diagnostics. No classification/ranking/business rules here: those live in classification.py / ranking.py.

Generated structural note. Source file is authoritative: `apps/outreach/people_parser.py` (sha256 `c76a2dad3237df96…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/people_parser.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19204 bytes |
| Source sha256 | `c76a2dad3237df96d3024f6c92d474f5e929d935380e66e1524cb0ecb582c6c1` |

## Entry points

- `EmployeeRecord` (public_class, line 39) — via `dataclass`
- `ParseDiagnostics` (public_class, line 65) — via `dataclass`
- `ParseResult` (public_class, line 77) — via `dataclass`
- `normalize_whitespace` (public_function, line 82)
- `normalize_text` (public_function, line 86)
- `canonical_profile_url` (public_function, line 92)
- `normalize_company_url` (public_function, line 115)
- `parse_people_html` (public_function, line 358)
- `validate_people_page` (public_function, line 495)
- `company_slug_from_url` (public_function, line 554)

## Classes

- `EmployeeRecord` (line 39)
  - methods: `to_dict`
- `ParseDiagnostics` (line 65)
- `ParseResult` (line 77)

## Functions

- `normalize_whitespace(text: str)` (line 82)
- `normalize_text(text: str)` (line 86)
- `canonical_profile_url(url: str)` (line 92) — Canonical identity key for a person: scheme+host+/in/slug/.
- `normalize_company_url(url: str)` (line 115) — Normalize a LinkedIn company, /home, or /people URL to its root.
- `_is_ignored_ancestor(tag)` (line 139)
- `_looks_like_people_rollup(text: str)` (line 176) — Match LinkedIn aggregate links that can contain a profile URL. People pages may link to a generated aggregate such as ``1 employee working in Engineering`` and append a name in the same anchor. These…
- `_is_junk_person_text(text: str)` (line 198)
- `_clean_person_name(text: str)` (line 205)
- `_extract_name(anchor)` (line 216)
- `_role_segment(headline: str, company_name: str)` (line 230)
- `_parse_card_lines(lines: list[str], name: str, company_name: str)` (line 242)
- `_block_lines(block)` (line 268)
- `_employee_profile_info_blocks(soup)` (line 277)
- `_card_title_box(card)` (line 281)
- `_card_subtitle(card)` (line 285)
- `_card_location(card, name: str, headline: str)` (line 290)
- `_employee_card_anchor_candidates(card)` (line 307)
- `_parse_employee_card(card, *, source_url: str, company_name: str)` (line 321)
- `parse_people_html(html: str, *, source_url: str='', company_name: str='')` (line 358) — Parse People-page HTML into normalized, deduped records.
- `validate_people_page(html: str, *, url: str='', expected_company_slug: str='')` (line 495) — Return a list of validation error codes; empty means valid.
- `company_slug_from_url(url: str)` (line 554)

## Imports (first-party)

- [[apps__outreach__people_selectors|apps/outreach/people_selectors.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `static_import`
- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `static_import`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `static_import`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `static_import`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

