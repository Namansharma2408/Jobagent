---
kind: source-module
source_path: apps/applications/worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 067f79308904fb88b37314950b964b685cda4c3e8e01869c8cd7b480c2f337fb
---

# apps/applications/worker.py

> Application worker with per-job isolation and fail-closed transitions. This worker never discovers jobs. It processes only jobs claimed by the existing queue and preserves the approval, revalidation, and idempotency gates.

Generated structural note. Source file is authoritative: `apps/applications/worker.py` (sha256 `067f79308904fb88…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/worker.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10074 bytes |
| Source sha256 | `067f79308904fb88b37314950b964b685cda4c3e8e01869c8cd7b480c2f337fb` |

## Entry points

- `build_worker_id` (public_function, line 28)
- `ApplicationWorker` (public_class, line 32)

## Classes

- `ApplicationWorker` (line 32)
  - methods: `__init__`, `_safe_set_status`, `_mark_unknown`, `_requires_human`, `process_job`, `run_once`

## Functions

- `build_worker_id()` (line 28)

## Imports (first-party)

- [[apps__applications__providers__base|apps/applications/providers/base.py]] — evidence: `static_import`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `static_import`
- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_worker|apps/applications/management/commands/application_worker.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

