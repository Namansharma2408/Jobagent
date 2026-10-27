---
kind: source-module
source_path: apps/jobboards/boards/linkedin_board.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 8f31fd0eb8abdeecf17a62758f25d654b8b4db84497400ddd94de9fe1de3bd8f
---

# apps/jobboards/boards/linkedin_board.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/linkedin_board.py` (sha256 `8f31fd0eb8abdeec…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/linkedin_board.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24893 bytes |
| Source sha256 | `8f31fd0eb8abdeecf17a62758f25d654b8b4db84497400ddd94de9fe1de3bd8f` |

## Entry points

- `LinkedInBoard` (public_class, line 77) — via `register_board`
- `LinkedInBoard` (registered, line 77) — via `register_board`

## Classes

- `LinkedInBoard` (line 77) — inherits JobBoard
  - methods: `__init__`, `_run_db_operation`, `_is_challenge`, `_classify_jobs_session`, `ensure_jobs_page`, `_is_logged_in`, `login`, `stream_jobs`, `_get_or_create_application_db`, `_get_or_create_application`, `apply_to_job`, `_maybe_enqueue_external_application`

## Functions

- `_is_linkedin_host(url: str)` (line 824)
- `_metric_increment(name: str, value: int=1)` (line 835)

## Imports (first-party)

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__external_applications__detector|apps/external_applications/detector.py]] — evidence: `static_import`
- [[apps__external_applications__queue|apps/external_applications/queue.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

