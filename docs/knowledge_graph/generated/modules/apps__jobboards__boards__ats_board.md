---
kind: source-module
source_path: apps/jobboards/boards/ats_board.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 66522ddba8cae66d467d8697328cb53fbe77746853ca6058894d35de836768b2
---

# apps/jobboards/boards/ats_board.py

Generated structural note. Source file is authoritative: `apps/jobboards/boards/ats_board.py` (sha256 `66522ddba8cae66d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/ats_board.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2344 bytes |
| Source sha256 | `66522ddba8cae66d467d8697328cb53fbe77746853ca6058894d35de836768b2` |

## Entry points

- `ATSBoard` (public_class, line 17) — via `register_board`
- `ATSBoard` (registered, line 17) — via `register_board`

## Classes

- `ATSBoard` (line 17) — inherits JobBoard — Job discovery from verified public ATS board APIs (Greenhouse, Lever, Ashby, Workable) of top software companies. Applications run through the standard deterministic agent on the live job page.
  - methods: `__init__`, `login`, `stream_jobs`, `apply_to_job`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__jobboards__boards__ats|apps/jobboards/boards/ats.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

