---
kind: source-module
source_path: tests/fakes.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 6157624fe87f3640cf32d8a7cb4c2c9a4620f773aaa1b0ae4ec34b2a19a6f3b7
---

# tests/fakes.py

> Playwright-free fake browser harness for the job-agent test suite. Implements just enough of the sync Playwright surface used by apps/jobboards/boards/*, apps/jobboards/career_pages.py and apps/outreach/linkedin_hr.py: - FakePage: goto/url/wait_for_timeout/wait_for_load_state/locator/ mouse.wheel/screenshot/close/fill/click/keyboard/wait_for_selector - FakeLocator: count/nth/first/is_visible/get_…

Generated structural note. Source file is authoritative: `tests/fakes.py` (sha256 `6157624fe87f3640…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/fakes.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11904 bytes |
| Source sha256 | `6157624fe87f3640cf32d8a7cb4c2c9a4620f773aaa1b0ae4ec34b2a19a6f3b7` |

## Entry points

- `ActionNotAvailable` (public_class, line 24)
- `NullElement` (public_class, line 28)
- `FakeElement` (public_class, line 92)
- `FakeLocator` (public_class, line 216)
- `FakeMouse` (public_class, line 290)
- `FakeKeyboard` (public_class, line 298)
- `FakePage` (public_class, line 306)
- `FakeContext` (public_class, line 416)

## Classes

- `ActionNotAvailable` (line 24) — inherits Exception — Raised when an action is attempted on a missing element.
- `NullElement` (line 28) — Stand-in for a missing element: reads are benign, actions raise.
  - methods: `locator`, `first`, `is_visible`, `get_attribute`, `inner_text`, `input_value`, `_raise`, `click`, `fill`, `set_input_files`, `wait_for`, `press`, `check`, `type`, `scroll_into_view_if_needed`, `is_checked`, `select_option`, `evaluate`
- `FakeElement` (line 92)
  - methods: `__init__`, `locator`, `first`, `nth`, `count`, `is_visible`, `is_enabled`, `get_attribute`, `inner_text`, `input_value`, `is_checked`, `evaluate`, `click`, `fill`, `set_input_files`, `press`, `check`, `uncheck`, `type`, `wait_for`, `scroll_into_view_if_needed`, `select_option`
- `FakeLocator` (line 216)
  - methods: `__init__`, `count`, `all`, `nth`, `first`, `is_visible`, `get_attribute`, `inner_text`, `input_value`, `click`, `fill`, `set_input_files`, `wait_for`, `press`, `check`, `type`, `scroll_into_view_if_needed`, `is_checked`, `is_enabled`, `uncheck`, `select_option`, `evaluate`
- `FakeMouse` (line 290)
  - methods: `__init__`, `wheel`
- `FakeKeyboard` (line 298)
  - methods: `__init__`, `press`
- `FakePage` (line 306)
  - methods: `__init__`, `content`, `url`, `url`, `goto`, `wait_for_timeout`, `wait_for_load_state`, `wait_for_selector`, `screenshot`, `close`, `is_closed`, `frames`, `main_frame`, `locator`, `get_by_text`, `get_by_role`, `get_by_label`, `fill`, `click`
- `FakeContext` (line 416) — Minimal BrowserContext: hands out pages sharing one element map.
  - methods: `__init__`, `new_page`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

