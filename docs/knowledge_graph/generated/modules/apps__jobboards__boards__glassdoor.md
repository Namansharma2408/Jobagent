---
kind: source-module
source_path: apps/jobboards/boards/glassdoor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: e78273661f857f5d10d1c41337e046c034f6e6cb4eb915f8c5ef95dee2222be1
---

# apps/jobboards/boards/glassdoor.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/glassdoor.py` (sha256 `e78273661f857f5d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/glassdoor.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 35534 bytes |
| Source sha256 | `e78273661f857f5d10d1c41337e046c034f6e6cb4eb915f8c5ef95dee2222be1` |

## Entry points

- `GlassdoorBoard` (public_class, line 798) — via `register_board`
- `GlassdoorBoard` (registered, line 798) — via `register_board`

## Classes

- `_GenericApplyFlow` (line 59) — Self-contained generic application flow for Glassdoor. Opens the job page, clicks the primary apply control and then walks whatever multi-step form appears: fill visible fields -> click continue/next…
  - methods: `__init__`, `_result`, `_profile_value`, `_cover_letter`, `_field_context_text`, `_value_for_field`, `_fill_visible_fields`, `_find_button_by_text`, `_click_apply_control`, `_success_detected`, `_final_submit_found`, `run`
- `GlassdoorBoard` (line 798) — inherits JobBoard — Glassdoor adapter. Search + apply through a single page opened from the shared browser context.
  - methods: `_ensure_page`, `_is_login_page`, `login`, `_extract_cards`, `_parse_card`, `_absolute_url`, `_goto_search`, `stream_jobs`, `apply_to_job`

## Functions

- None.

## Imports (first-party)

- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`

## Related tests

- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `test_reference`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

