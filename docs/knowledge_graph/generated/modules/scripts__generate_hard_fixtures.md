---
kind: source-module
source_path: scripts/generate_hard_fixtures.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 14edb0558443df79e553a3a9b04473c67c891fab548047c03f8317d3f89400eb
---

# scripts/generate_hard_fixtures.py

> Generate hard, deterministic, self-contained form fixtures into tests/forms/generated. These fixtures deliberately include browser-automation pain points: custom calendar widgets, time-slot schedulers, chip multi-selects, sliders, steppers, star ratings, ranking lists, dependent dropdowns, autocomplete comboboxes, iframe-embedded sub-forms, delayed and conditional fields, strict validation, liker…

Generated structural note. Source file is authoritative: `scripts/generate_hard_fixtures.py` (sha256 `14edb0558443df79…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/generate_hard_fixtures.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 48017 bytes |
| Source sha256 | `14edb0558443df79e553a3a9b04473c67c891fab548047c03f8317d3f89400eb` |

## Entry points

- `wv` (public_function, line 617)
- `calendar_widget` (public_function, line 624)
- `timeslot_widget` (public_function, line 641)
- `chip_widget` (public_function, line 651)
- `slider_widget` (public_function, line 669)
- `stepper_widget` (public_function, line 682)
- `stars_widget` (public_function, line 697)
- `ranking_widget` (public_function, line 710)
- `dependent_widget` (public_function, line 730)
- `autocomplete_widget` (public_function, line 750)
- `iframe_widget` (public_function, line 763)
- `field` (public_function, line 803)
- `text_control` (public_function, line 826)
- `select_control` (public_function, line 835)
- `radio_group` (public_function, line 844)
- `checkbox_control` (public_function, line 855)
- `textarea_control` (public_function, line 863)
- `file_control` (public_function, line 878)
- `page` (public_function, line 882)
- `build_html` (public_function, line 886)
- `fixture_calendar` (public_function, line 962)
- `fixture_chips` (public_function, line 1004)
- `fixture_slider_stepper` (public_function, line 1042)
- `fixture_ranking` (public_function, line 1075)
- `fixture_autocomplete` (public_function, line 1107)
- `fixture_iframe` (public_function, line 1141)
- `fixture_delayed_conditional` (public_function, line 1177)
- `fixture_validation` (public_function, line 1212)
- `fixture_likert` (public_function, line 1243)
- `fixture_mega` (public_function, line 1284)
- `main` (public_function, line 1345)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `wv(name: str)` (line 617)
- `calendar_widget(name: str, year: int, month: int)` (line 624)
- `timeslot_widget(name: str, days: list[str], slots: list[str])` (line 641)
- `chip_widget(name: str, minimum: int, suggestions: list[str])` (line 651)
- `slider_widget(name: str, minimum: int, maximum: int, default: int, suffix: str)` (line 669)
- `stepper_widget(name: str, minimum: int, maximum: int, start: int)` (line 682)
- `stars_widget(name: str)` (line 697)
- `ranking_widget(name: str, items: list[str])` (line 710)
- `dependent_widget(name: str, data: dict)` (line 730)
- `autocomplete_widget(name: str, label: str, options: list[str])` (line 750)
- `iframe_widget(name: str, fields_html: str)` (line 763)
- `field(label: str, control: str, *, required: bool=True, rule: str='', hint: str='', extra_class: str='', delay_ms: int=0, error_id: str='', attrs: str='')` (line 803)
- `text_control(name: str, *, aria: str='', placeholder: str='', type_: str='text')` (line 826)
- `select_control(name: str, options: list[str], *, placeholder: str='Select...')` (line 835)
- `radio_group(name: str, options: list[str], *, legend: str='')` (line 844)
- `checkbox_control(name: str, label: str)` (line 855)
- `textarea_control(name: str, *, maxlength: int=0, counter: bool=False)` (line 863)
- `file_control(name: str, accept: str)` (line 878)
- `page(inner: str)` (line 882)
- `build_html(title: str, pages: list[str], extra_js: str='')` (line 886)
- `fixture_calendar()` (line 962)
- `fixture_chips()` (line 1004)
- `fixture_slider_stepper()` (line 1042)
- `fixture_ranking()` (line 1075)
- `fixture_autocomplete()` (line 1107)
- `fixture_iframe()` (line 1141)
- `fixture_delayed_conditional()` (line 1177)
- `fixture_validation()` (line 1212)
- `fixture_likert()` (line 1243)
- `fixture_mega()` (line 1284)
- `main()` (line 1345)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

