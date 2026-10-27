---
kind: source-module
source_path: apps/pacing/idempotency.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 25b22c71ce1de73a6a020b62ecdeb5f101738633e5174e5d1b110acc7dc9a4ce
---

# apps/pacing/idempotency.py

> Idempotency: never submit the same application twice.

Generated structural note. Source file is authoritative: `apps/pacing/idempotency.py` (sha256 `25b22c71ce1de73a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/idempotency.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5942 bytes |
| Source sha256 | `25b22c71ce1de73a6a020b62ecdeb5f101738633e5174e5d1b110acc7dc9a4ce` |

## Entry points

- `build_idempotency_key` (public_function, line 14)
- `SubmissionRecord` (public_class, line 25)
- `IdempotencyStore` (public_class, line 29)

## Classes

- `SubmissionRecord` (line 25)
- `IdempotencyStore` (line 29) — Durable (sqlite) record of submitted applications.
  - methods: `__init__`, `_connect`, `_init`, `already_submitted`, `get_status`, `record_submission_started`, `mark_submitted`, `mark_unknown`, `clear`, `duplicate_prevention_count`

## Functions

- `build_idempotency_key(provider: str, job_id: str, applicant_id: str)` (line 14)

## Data model

- SQL table `application_submissions` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

