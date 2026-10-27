---
kind: source-module
source_path: apps/jobboards/boards/naukri.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: f7d3ea0a2812cc6b903c1a09bd09279df7fabc62a40bb51ba2c662c73f6a776f
---

# apps/jobboards/boards/naukri.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/naukri.py` (sha256 `f7d3ea0a2812cc6b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/naukri.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 35181 bytes |
| Source sha256 | `f7d3ea0a2812cc6b903c1a09bd09279df7fabc62a40bb51ba2c662c73f6a776f` |

## Entry points

- `NaukriBoard` (public_class, line 802) — via `register_board`
- `NaukriBoard` (registered, line 802) — via `register_board`

## Classes

- `_GenericApplyFlow` (line 60) — Self-contained generic application flow for Naukri. Opens the job page, clicks the primary apply control and then walks whatever multi-step form appears: fill visible fields -> click continue/next ->…
  - methods: `__init__`, `_result`, `_profile_value`, `_cover_letter`, `_field_context_text`, `_value_for_field`, `_fill_visible_fields`, `_find_button_by_text`, `_click_apply_control`, `_success_detected`, `_final_submit_found`, `run`
- `NaukriBoard` (line 802) — inherits JobBoard — Naukri.com adapter. Search + apply through a single page opened from the shared browser context.
  - methods: `_ensure_page`, `_is_login_page`, `login`, `_job_id_from_href`, `_extract_cards`, `_parse_card`, `_absolute_url`, `_build_search_url`, `_goto_search`, `stream_jobs`, `apply_to_job`

## Functions

- None.

## Imports (first-party)

- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

