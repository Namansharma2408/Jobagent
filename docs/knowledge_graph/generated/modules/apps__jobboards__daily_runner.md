---
kind: source-module
source_path: apps/jobboards/daily_runner.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: feacda1fd6221d332bebedec5caca62d45bcc7be6aa93cc8fd2f66a7a0093f0a
---

# apps/jobboards/daily_runner.py

> One-shot daily monitor run. Flow: sync registry <- config/career_pages.txt visit every enabled page (health + postings) diff postings against SQLite snapshot -> new openings apply to new openings (caps, remote-only gate, already-applied skip) write JSON report under data/reports/ Designed to be invoked once per day by main.py --monitor (systemd timer, cron, or manually).

Generated structural note. Source file is authoritative: `apps/jobboards/daily_runner.py` (sha256 `feacda1fd6221d33…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/daily_runner.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7520 bytes |
| Source sha256 | `feacda1fd6221d332bebedec5caca62d45bcc7be6aa93cc8fd2f66a7a0093f0a` |

## Entry points

- `run_daily_monitor` (public_function, line 45)

## Classes

- None.

## Functions

- `_load_json(path: Path)` (line 37)
- `run_daily_monitor(*, headless: bool=False, scan_only: bool=False, limit_pages: int | None=None, only_urls: list[str] | None=None, max_applications: int | None=None)` (line 45) — Run one monitoring cycle. Returns the report dict.

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__page_monitor|apps/jobboards/page_monitor.py]] — evidence: `static_import`
- [[apps__jobboards__page_store|apps/jobboards/page_store.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_daily_cap|tests/test_daily_cap.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

