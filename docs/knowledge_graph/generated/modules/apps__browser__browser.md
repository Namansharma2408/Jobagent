---
kind: source-module
source_path: apps/browser/browser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 6228ce892bd01430648bb8d7975711c11b3fadb6c33f1e02eac220f94d36a2de
---

# apps/browser/browser.py

Generated structural note. Source file is authoritative: `apps/browser/browser.py` (sha256 `6228ce892bd01430…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/browser.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15419 bytes |
| Source sha256 | `6228ce892bd01430648bb8d7975711c11b3fadb6c33f1e02eac220f94d36a2de` |

## Entry points

- `BrowserActionError` (public_class, line 13)
- `SecurityChallenge` (public_class, line 17)
- `SubmitBlocked` (public_class, line 21)
- `ExecutionResult` (public_class, line 26) — via `dataclass`
- `BrowserExecutor` (public_class, line 43)

## Classes

- `BrowserActionError` (line 13) — inherits RuntimeError
- `SecurityChallenge` (line 17) — inherits BrowserActionError
- `SubmitBlocked` (line 21) — inherits BrowserActionError
- `ExecutionResult` (line 26)
- `BrowserExecutor` (line 43)
  - methods: `__init__`, `security_check`, `execute`, `_find_target`, `_click`, `_fill`, `_select`, `_upload`, `_scroll`, `_open_url`, `_submit`, `_is_linkedin_host`, `_save_debug`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `name_heuristic`
- [[tests__test_browser_profile_config|tests/test_browser_profile_config.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

