---
kind: source-module
source_path: apps/applications/management/commands/application_submit.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 9ba2fd35ea5eeaa0d2dec3f92841aba52b44c8b5ba5193879b718cd29480126b
---

# apps/applications/management/commands/application_submit.py

> Approval-gated application submission for one QUEUED job. Default mode is DRY-RUN. Submission requires: - --submit - explicit per-job approval, only when ``applications.require_per_job_approval`` is true (off since 2026-11-29) - JOBAGENT_ALLOW_SUBMIT=1 - a passing readiness gate - no previous or unknown submission - a recognized, visible submit control - explicit confirmation after the click Unkn…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/application_submit.py` (sha256 `9ba2fd35ea5eeaa0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/application_submit.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20858 bytes |
| Source sha256 | `9ba2fd35ea5eeaa0d2dec3f92841aba52b44c8b5ba5193879b718cd29480126b` |

## Entry points

- `SubmitReport` (public_class, line 47) — via `dataclass`
- `Command` (public_class, line 143)
- `application_submit` (management_command, line 1) — via `django.management`

## Classes

- `SubmitReport` (line 47)
- `Command` (line 143) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_release_for_review`, `_release_to_queue`, `_print_report`

## Functions

- `_main_profile_page()` (line 59) — Use the configured application browser profile.
- `_applicant_key(profile: dict)` (line 66) — Use one stable applicant identifier for all idempotency operations.
- `_valid_http_url(url: str)` (line 75)
- `_same_host(expected_url: str, actual_url: str)` (line 83) — Require the final page to remain on the application URL's host.
- `_required_fields(snapshot)` (line 93)
- `_find_submit_button(page)` (line 97) — Find a visible submit control; never click an arbitrary first button.
- `_mark_unknown(job, worker_id, idem, applicant_key)` (line 128) — Persist an uncertain outcome and prevent automatic resubmission.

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
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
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

