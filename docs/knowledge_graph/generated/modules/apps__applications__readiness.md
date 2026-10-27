---
kind: source-module
source_path: apps/applications/readiness.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: c69f5b766edb2f87a9cb1b57c10f84dca2d702ac31d5cb2a3c3b7435b9ef1164
---

# apps/applications/readiness.py

> Submission-readiness gate + human review checkpoint (Phases 9-10). No mass submission: an application becomes submittable only after (1) the readiness gate passes on observed state, and (2) the operator explicitly approves THAT job id (per-job approval ledger — a global "submit all" flag is not accepted here). Dry-runs and automated tests are structurally incapable of submitting: nothing in this…

Generated structural note. Source file is authoritative: `apps/applications/readiness.py` (sha256 `c69f5b766edb2f87…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/readiness.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10246 bytes |
| Source sha256 | `c69f5b766edb2f87a9cb1b57c10f84dca2d702ac31d5cb2a3c3b7435b9ef1164` |

## Entry points

- `resolve_ledger` (public_function, line 33)
- `ReadinessInput` (public_class, line 47) — via `dataclass`
- `readiness_gate` (public_function, line 72)
- `render_review` (public_function, line 137)
- `approve` (public_function, line 181)
- `revoke` (public_function, line 194)
- `read_records` (public_function, line 216)
- `is_approved` (public_function, line 237)

## Classes

- `ReadinessInput` (line 47)

## Functions

- `resolve_ledger(ledger: Path | str | None=None)` (line 33) — Return the ledger path to use. ``None`` means "the module default" (:data:`APPROVAL_LEDGER`). The default is resolved **at call time**, not captured as a default argument, so a caller (a test, a dry…
- `readiness_gate(data: ReadinessInput)` (line 72) — Evaluate submission readiness on observed state (no assumptions). Every check is explicit; any unknown blocks. Returns a report dict with ``ready`` bool and ``blockers`` list.
- `render_review(job: dict[str, Any], readiness: dict[str, Any], extra: dict[str, Any] | None=None)` (line 137) — Human-readable review checkpoint (Phase 10).
- `_validate_job_id(job_id: Any)` (line 174) — Accept exactly one concrete job id. Never 'all', never a string.
- `approve(job_id: int, approver: str, ledger: Path | None=None)` (line 181) — Record explicit per-job approval. One job id only — never 'all'.
- `revoke(job_id: int, approver: str, reason: str='', ledger: Path | None=None)` (line 194) — Cancel a previously recorded approval — **without deleting it**. The ledger is append-only: a revocation is a new record that supersedes the earlier approval for the same job id (the latest record fo…
- `read_records(ledger: Path | None=None)` (line 216) — Read every parsable record from a ledger (read-only).
- `is_approved(job_id: int, ledger: Path | None=None)` (line 237) — True only when this exact job id has a *live* ledger approval. The latest record for the job id decides: an approval followed by a revocation is not approved. Records for other job ids, malformed lin…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__approval_ledger|apps/applications/management/commands/approval_ledger.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

