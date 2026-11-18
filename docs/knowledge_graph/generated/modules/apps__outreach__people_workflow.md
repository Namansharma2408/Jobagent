---
kind: source-module
source_path: apps/outreach/people_workflow.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: aa21f00a432474816a12dfe23c85f14a4d110b9dcd51e1207e08f22dde099cab
---

# apps/outreach/people_workflow.py

> Company -> People page -> extraction -> classification -> ranking -> persistence -> review/dry-run -> connection requests. All LinkedIn DOM specifics are behind people_parser/connect; all pacing through apps.pacing; protection via apps.pacing.linkedin.

Generated structural note. Source file is authoritative: `apps/outreach/people_workflow.py` (sha256 `aa21f00a43247481…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/people_workflow.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 72891 bytes |
| Source sha256 | `aa21f00a432474816a12dfe23c85f14a4d110b9dcd51e1207e08f22dde099cab` |

## Entry points

- `CompanyNavigationError` (public_class, line 72)
- `CompanyResult` (public_class, line 86) — via `dataclass`
- `CompanyPeopleWorkflow` (public_class, line 125)
- `process_persisted_queue` (public_function, line 1960)

## Classes

- `CompanyNavigationError` (line 72) — inherits RuntimeError — Ordinary company/people navigation failure (not protection). Distinct from LinkedInProtectionError, which triggers a global terminal halt. A CompanyNavigationError fails only the affected company; th…
  - methods: `__init__`
- `CompanyResult` (line 86)
  - methods: `to_dict`
- `CompanyPeopleWorkflow` (line 125)
  - methods: `__init__`, `_event`, `_campaign_log`, `_wait`, `_reset_navigation_health`, `_record_navigation_network_failure`, `halted`, `halt_reason`, `halt_url`, `_safe_url`, `_enter_halted`, `_protection_check_current`, `_retry_on_rate_limit`, `_company_page_usable`, `_people_page_usable`, `_open_company_page`, `_goto_single_people_url`, `_goto_people_page`, `_extract_with_loading`, `process_company`, `run`, `_run_exploration`, `inspect_connection_states`, `send_connection_requests`, `_finalize_exploration`, `_process_new_queue`

## Functions

- `process_persisted_queue(store: PeopleCandidateStore, *, batch_size: int=25, limit: int | None=None, from_states: tuple[str, ...]=RESUME_SOURCE_STATES, logger=None)` (line 1960) — Advance already-persisted candidates toward manual review, offline. Genuine per-candidate work (not a blind status flip): - ``discovered`` leftovers are never processed here; callers should have fina…
- `_body_text(page)` (line 2105)
- `_default_log(event: str, **kw: Any)` (line 2113)

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `static_import`
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `static_import`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`
- [[apps__outreach__people_selectors|apps/outreach/people_selectors.py]] — evidence: `static_import`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `static_import`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `static_import`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `static_import`

## Related tests

- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `test_reference`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `test_reference`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

