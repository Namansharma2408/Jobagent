---
kind: source-module
source_path: apps/jobboards/rate_limit.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: db97867ec51c885a87de455465a5c4a8d384c0871545f2b5ca1588387653988f
---

# apps/jobboards/rate_limit.py

> Persistent, per-source backoff state for polite browser navigation.

Generated structural note. Source file is authoritative: `apps/jobboards/rate_limit.py` (sha256 `db97867ec51c885a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/rate_limit.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11868 bytes |
| Source sha256 | `db97867ec51c885a87de455465a5c4a8d384c0871545f2b5ca1588387653988f` |

## Entry points

- `SourceRateLimited` (public_class, line 17)
- `SourceRateLimiter` (public_class, line 33)

## Classes

- `SourceRateLimited` (line 17) — inherits RuntimeError
  - methods: `__init__`
- `SourceRateLimiter` (line 33) — Persist request and refusal counters and stop requests during backoff. A source can be refused in two different ways and both must pause it: * an HTTP **429** (the site asks for less traffic), and *…
  - methods: `__init__`, `_connect`, `_init_db`, `_row`, `before_request`, `ensure_available`, `pause_source`, `_retry_after_seconds`, `record_response`, `stats`

## Functions

- None.

## Data model

- SQL table `source_rate_limits` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`

## Related tests

- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

