---
kind: source-module
source_path: apps/discovery/queue.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 0469653953e9b1bf9091d61bbda9a4c652759c2d536b7ed5c4d0742e643ca981
---

# apps/discovery/queue.py

> SQLite-safe atomic claiming of ready jobs. Claim lease: jobs stuck in PREPARING with an expired claim return to QUEUED, except jobs whose submission state is unknown — those stay in UNKNOWN_SUBMISSION_STATE and are never auto-resubmitted because the status machine does not transition them back to QUEUED.

Generated structural note. Source file is authoritative: `apps/discovery/queue.py` (sha256 `0469653953e9b1bf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/queue.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6617 bytes |
| Source sha256 | `0469653953e9b1bf9091d61bbda9a4c652759c2d536b7ed5c4d0742e643ca981` |

## Entry points

- `mark_ready` (public_function, line 24)
- `claim_next` (public_function, line 43)
- `claim_specific` (public_function, line 103)
- `renew_lease` (public_function, line 143)
- `queue_depth` (public_function, line 163)
- `release` (public_function, line 170)
- `recover_expired_claims` (public_function, line 195)
- `set_status` (public_function, line 211)

## Classes

- None.

## Functions

- `_now()` (line 20)
- `mark_ready(job: DiscoveredJob, threshold: float | None=None)` (line 24) — Move a discovered job into QUEUED when it passes the score gate.
- `claim_next(worker_id: str, *, lease_seconds: int | None=None, limit: int=1)` (line 43)
- `_claim_one(worker_id: str, now, lease_seconds)` (line 64)
- `claim_specific(job_id: int, worker_id: str, *, lease_seconds: int | None=None)` (line 103) — Atomically claim one job by id (targeted dry-run / application). Only a QUEUED, non-ambiguous job can be claimed; anything else returns None and the row is untouched. Used when a specific job (not th…
- `renew_lease(job_id: int, worker_id: str, *, lease_seconds: int | None=None)` (line 143) — Extend a held claim. Only the owning worker in PREPARING may renew.
- `queue_depth(*, status: str | None=None)` (line 163) — Number of jobs waiting in ``status`` (default QUEUED).
- `release(job_id: int, *, status: str, reason: str='', claimed_by: str | None=None)` (line 170) — Release a claim back to ``status``. Returns True when applied. When ``claimed_by`` is given the release only applies if that worker still holds the claim — a stale worker can never release (or steal)…
- `recover_expired_claims(now: datetime | None=None)` (line 195) — Return expired PREPARING jobs to QUEUED when safe.
- `set_status(job_id: int, status: str)` (line 211)

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

