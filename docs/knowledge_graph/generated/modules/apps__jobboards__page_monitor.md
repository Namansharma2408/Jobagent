---
kind: source-module
source_path: apps/jobboards/page_monitor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: bc2d4930d9d4ce1ce6c5263e9fe6329cc551daa318a413911d360998427b5758
---

# apps/jobboards/page_monitor.py

> Daily monitoring of company career pages. PageMonitor visits every enabled page from the registry, extracts the postings currently listed (using the exact same discovery logic as the application agent), fingerprints them, and diffs against the SQLite snapshot. Jobs never seen before are returned as "new openings"; the daily runner decides which of them to apply to.

Generated structural note. Source file is authoritative: `apps/jobboards/page_monitor.py` (sha256 `bc2d4930d9d4ce1c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/page_monitor.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9738 bytes |
| Source sha256 | `bc2d4930d9d4ce1ce6c5263e9fe6329cc551daa318a413911d360998427b5758` |

## Entry points

- `PageCheckResult` (public_class, line 40) — via `dataclass`
- `ScanSummary` (public_class, line 52) — via `dataclass`
- `sync_store_from_file` (public_function, line 83)
- `PageMonitor` (public_class, line 109)

## Classes

- `PageCheckResult` (line 40)
- `ScanSummary` (line 52)
  - methods: `to_dict`
- `PageMonitor` (line 109) — Scans all registered career pages and detects new openings.
  - methods: `__init__`, `check_page`, `scan`, `_persist`

## Functions

- `sync_store_from_file(store: PagesStore, pages_path: Path, agent: CareerPageAgent)` (line 83) — Mirror config/career_pages.txt into the SQLite registry.
- `_host_of(url: str)` (line 343)

## Imports (first-party)

- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__page_store|apps/jobboards/page_store.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[scripts__health_check_career_pages|scripts/health_check_career_pages.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

