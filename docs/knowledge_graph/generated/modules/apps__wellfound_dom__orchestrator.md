---
kind: source-module
source_path: apps/wellfound_dom/orchestrator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 55859aa3e1d2c48b12233992abe6c7bfce2aa1ec277fb3f51c8041b1dab6dcbe
---

# apps/wellfound_dom/orchestrator.py

> Bulk pipeline for Wellfound DOM jobs. Stages per job (pipeline labels; the DB uses the legal :class:`apps.pacing.state_machine.ApplicationState` transitions):: discovered -> extracted -> eligible/filtered -> prepared -> awaiting_review/submitting -> submitted/failed/unknown Safety contract: - Modes: ``dry_run`` | ``review`` | ``submit``. ``submit`` is disabled by default and requires BOTH ``confi…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/orchestrator.py` (sha256 `55859aa3e1d2c48b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/orchestrator.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 30523 bytes |
| Source sha256 | `55859aa3e1d2c48b12233992abe6c7bfce2aa1ec277fb3f51c8041b1dab6dcbe` |

## Entry points

- `WellfoundBulkRun` (public_class, line 191)

## Classes

- `WellfoundBulkRun` (line 191) — Bulk wellfound pipeline with checkpoint resume and summary counts.
  - methods: `__init__`, `applied_logger`, `people_store`, `_is_known_duplicate`, `run`, `_ensure_discovery_run`, `_lookup_existing`, `_process_one`, `_merge_metadata`, `_write_report`

## Functions

- `_now()` (line 87)
- `_get(obj: Any, name: str, default: Any=None)` (line 91)
- `_resolve_search_config(search_config: dict[str, Any] | None)` (line 97)
- `_submit_gate_allows(allow_submit_flag: bool)` (line 110) — True only when automation.yaml allows wellfound autonomy AND flag set. Fail-closed: a missing ``wellfound`` provider entry means NOT allowed (the generic provider default must not enable submissions).
- `_legal_set_status(job_id: int, current: str, target: str, *, where: str)` (line 130) — Move a row to ``target`` via a legal, race-safe conditional update.
- `_verify_submission(normalized: Any, result: dict[str, Any] | None)` (line 151) — Verify company/role/answers + confirmation text. Returns (ok, reason). Anything unverified -> UNKNOWN_SUBMISSION_STATE.
- `_extract_people_records(normalized: Any)` (line 177) — Pull LinkedIn contact records off the normalized job, if any.

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`
- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`
- [[orchestrator|orchestrator.py]] — evidence: `static_import`
- [[scripts__wellfound_dom_run|scripts/wellfound_dom_run.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

