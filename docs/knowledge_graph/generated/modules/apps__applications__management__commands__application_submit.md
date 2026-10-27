---
kind: source-module
source_path: apps/applications/management/commands/application_submit.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: ac06c8d0104bd4d8cebf1bc8a59f828e5ab626168ff671826bbc1c6b936af3b7
---

# apps/applications/management/commands/application_submit.py

> Application submit (approval-gated) for one QUEUED job. Default mode is DRY-RUN: claims, scans, fills, validates, evaluates readiness, and reports. It NEVER submits. Actual submission requires ALL of: * --submit on the command line * explicit per-job approval in the review ledger * JOBAGENT_ALLOW_SUBMIT=1 in the environment * a passing readiness gate (no unresolved required fields, uploads accept…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/application_submit.py` (sha256 `ac06c8d0104bd4d8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/application_submit.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 13878 bytes |
| Source sha256 | `ac06c8d0104bd4d8cebf1bc8a59f828e5ab626168ff671826bbc1c6b936af3b7` |

## Entry points

- `SubmitReport` (public_class, line 45) — via `dataclass`
- `Command` (public_class, line 64)
- `application_submit` (management_command, line 1) — via `django.management`

## Classes

- `SubmitReport` (line 45)
- `Command` (line 64) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- `_main_profile_page()` (line 57) — Context manager yielding a page on the MAIN authenticated profile.

## Imports (first-party)

- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- apps/discovery/__init__.py — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__submitter|apps/external_applications/google_forms/submitter.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `name_heuristic`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `JOBAGENT_ALLOW_SUBMIT`

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

