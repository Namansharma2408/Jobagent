---
kind: source-module
source_path: apps/jobboards/boards/wellfound.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: b3cc36859ad1663556e7d4bacbffd96824f36dd39cfd5226e95f6dc1819b3ac5
---

# apps/jobboards/boards/wellfound.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/wellfound.py` (sha256 `b3cc36859ad16635…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/wellfound.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 32504 bytes |
| Source sha256 | `b3cc36859ad1663556e7d4bacbffd96824f36dd39cfd5226e95f6dc1819b3ac5` |

## Entry points

- `WellfoundBoard` (public_class, line 433) — via `register_board`
- `WellfoundBoard` (registered, line 433) — via `register_board`

## Classes

- `WellfoundBoard` (line 433) — inherits JobBoard
  - methods: `__init__`, `login`, `stream_jobs`, `apply_to_job`, `_fill_visible_inputs`, `_handle_choices`

## Functions

- `_slugify(text: str)` (line 52)
- `_job_id_from_href(href: str)` (line 63)
- `_is_login_wall(page: Page)` (line 89)
- `_goto(page: Page, url: str, *, timeout_ms: int=30000, settle_ms: int=1500)` (line 119) — Tolerant navigation. Wellfound keeps long-lived network activity, so we treat a commit (or a post-commit timeout) as success.
- `_extract_cards(page: Page)` (line 169) — Extract raw job card info from the current results view.
- `_card_location_hint(text: str)` (line 326) — Derive a workplace/location hint from the card text, e.g. "Onsite or remote • New York City" "Remote • India"
- `_parse_card(entry: dict[str, str], keyword: str)` (line 363)

## Imports (first-party)

- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`

## Related tests

- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `test_reference`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

