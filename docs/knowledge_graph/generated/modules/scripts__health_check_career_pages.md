---
kind: source-module
source_path: scripts/health_check_career_pages.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 2c39488dfca9105778d35237b8315b50d3a4c1dff879eb2afc7f57ca2d5e956f
---

# scripts/health_check_career_pages.py

> Verify every career page in config/career_pages.txt is working. Two modes: --fast plain HTTP GET per URL (~1-2s each). Confirms DNS, TLS and reachability but cannot verify that job listings actually render. --browser full Playwright visit using the same extractors as the application agent. Confirms postings are really extractable. Slower (~5-15s per page). Both modes update data/pages.db (health…

Generated structural note. Source file is authoritative: `scripts/health_check_career_pages.py` (sha256 `2c39488dfca91057…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/health_check_career_pages.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 8158 bytes |
| Source sha256 | `2c39488dfca9105778d35237b8315b50d3a4c1dff879eb2afc7f57ca2d5e956f` |

## Entry points

- `parse_args` (public_function, line 51)
- `collect_urls` (public_function, line 86)
- `check_fast` (public_function, line 93)
- `check_browser` (public_function, line 145)
- `summarize` (public_function, line 191)
- `main` (public_function, line 216)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `parse_args()` (line 51)
- `collect_urls(store: PagesStore)` (line 86)
- `check_fast(store: PagesStore, urls: list[tuple[str, str]])` (line 93)
- `check_browser(store: PagesStore, ctx, agent: CareerPageAgent, urls: list[tuple[str, str]])` (line 145)
- `summarize(results: list[dict])` (line 191)
- `main()` (line 216)

## Imports (first-party)

- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__page_monitor|apps/jobboards/page_monitor.py]] — evidence: `static_import`
- [[apps__jobboards__page_store|apps/jobboards/page_store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

