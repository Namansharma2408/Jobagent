---
kind: source-module
source_path: apps/applications/exploration/reveal.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 4e1260d378e44d33e0fd7bf6e7a8322ef5f8910483c98f8c489a45a8a616105e
---

# apps/applications/exploration/reveal.py

> Form-reveal + safe step-navigation helpers. Conservative by construction: reveal triggers match Apply buttons only; step navigation matches Next/Continue/Back only. FINAL submit controls (Submit/Application send patterns) are NEVER returned as click targets — see ``FINAL_SUBMIT_RE`` and the fixture test that enforces it.

Generated structural note. Source file is authoritative: `apps/applications/exploration/reveal.py` (sha256 `4e1260d378e44d33…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/exploration/reveal.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5209 bytes |
| Source sha256 | `4e1260d378e44d33e0fd7bf6e7a8322ef5f8910483c98f8c489a45a8a616105e` |

## Entry points

- `find_apply_trigger` (public_function, line 60)
- `find_step_control` (public_function, line 73)
- `click_and_settle` (public_function, line 87)
- `wait_for_form_signal` (public_function, line 100)
- `scroll_probe` (public_function, line 130)
- `detect_reveal_pattern` (public_function, line 144)

## Classes

- None.

## Functions

- `_visible_text(locator, *, limit: int=120)` (line 38)
- `_iter_candidates(page, *, selectors: str, limit: int=40)` (line 47)
- `find_apply_trigger(page)` (line 60) — Return the first visible Apply trigger, or None.
- `find_step_control(page, *, direction: str='next')` (line 73) — Return a safe Next/Back control, or None. Never a final submit.
- `click_and_settle(locator, *, settle_ms: int=1200)` (line 87)
- `wait_for_form_signal(page, *, timeout_ms: int=12000)` (line 100) — Poll for any form signal (form element, file input, controls in any frame). Returns True as soon as one appears. Passive: no interaction.
- `scroll_probe(page, *, steps: int=4)` (line 130) — Scroll down stepwise so lazily-rendered forms mount. No clicks.
- `detect_reveal_pattern(*, form_visible_initially: bool, trigger: dict | None, clicked: bool, scrolled: bool=False, form_after_scroll: bool=False)` (line 144)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

