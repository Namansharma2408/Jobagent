---
kind: source-module
source_path: apps/jobboards/boards/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 7fcad68b42a9fa990238a67bff16e4da3a98b239ac4776df7a922f202e7e6505
---

# apps/jobboards/boards/base.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/base.py` (sha256 `7fcad68b42a9fa99…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/base.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4145 bytes |
| Source sha256 | `7fcad68b42a9fa990238a67bff16e4da3a98b239ac4776df7a922f202e7e6505` |

## Entry points

- `BoardContext` (public_class, line 13) — via `dataclass`
- `board_config_overrides` (public_function, line 32)
- `ApplyResult` (public_class, line 59) — via `dataclass`
- `JobBoard` (public_class, line 65)
- `register_board` (public_function, line 129)
- `get_board` (public_function, line 134)

## Classes

- `BoardContext` (line 13) — Everything a job board needs to operate. A single persistent browser context is shared across boards. Runtime job-search configuration comes from Django Admin.
- `ApplyResult` (line 59)
- `JobBoard` (line 65) — inherits ABC — Contract every job board adapter must fulfil. Lifecycle: board = GlassdoorBoard(ctx) board.login() for job in board.stream_jobs(keywords=..., location=...): result = board.apply_to_job(job) Boards th…
  - methods: `__init__`, `login`, `stream_jobs`, `apply_to_job`, `stop`

## Functions

- `board_config_overrides(search_config: dict[str, Any] | None, board_name: str)` (line 32) — The per-board overrides that apply to ``board_name``. A board may need different values from the shared ones. Indeed, for example, needs a much slower cadence and fewer pages because it answers a bur…
- `register_board(cls: type[JobBoard])` (line 129)
- `get_board(name: str)` (line 134)

## Imports (first-party)

- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `static_import`
- [[apps__jobboards__boards__init|apps/jobboards/boards/__init__.py]] — evidence: `static_import`
- [[apps__jobboards__boards__ats_board|apps/jobboards/boards/ats_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__naukri|apps/jobboards/boards/naukri.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__health_check_career_pages|scripts/health_check_career_pages.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `static_import`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `static_import`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `test_reference`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `test_reference`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `test_reference`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

