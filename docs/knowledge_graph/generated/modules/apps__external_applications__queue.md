---
kind: source-module
source_path: apps/external_applications/queue.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: d9358a44f4333f7a5e574ec86b8370dfcfaa6ec77aefa42edb8baab3ab3cf1f7
---

# apps/external_applications/queue.py

> Durable queue operations for external applications.

Generated structural note. Source file is authoritative: `apps/external_applications/queue.py` (sha256 `d9358a44f4333f7a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/queue.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5617 bytes |
| Source sha256 | `d9358a44f4333f7a5e574ec86b8370dfcfaa6ec77aefa42edb8baab3ab3cf1f7` |

## Entry points

- `normalize_url` (public_function, line 29)
- `enqueue_external_application` (public_function, line 57)
- `claim_pending` (public_function, line 97)
- `mark_submitted` (public_function, line 130)
- `mark_failed` (public_function, line 155)
- `mark_skipped` (public_function, line 191)

## Classes

- None.

## Functions

- `normalize_url(url: str)` (line 29) — Stable deduplication key for an application URL.
- `enqueue_external_application(*, application_id: int | None, application_url: str, provider: str)` (line 57) — Insert a queue item, or return None when already present. Deduplicates on the normalized URL; an item that was queued, processed, submitted, failed, or skipped is never re-queued.
- `claim_pending(provider: str, *, limit: int=1)` (line 97) — Atomically claim up to ``limit`` pending items for a provider. Increments attempts and records started_at on every claim.
- `mark_submitted(item: ExternalApplication, *, confirmation: str='', extra: dict | None=None)` (line 130)
- `mark_failed(item: ExternalApplication, *, error: str, retryable: bool, max_attempts: int, extra: dict | None=None)` (line 155) — Record a failure; requeue with exponential backoff while retries remain.
- `mark_skipped(item: ExternalApplication, *, reason: str)` (line 191)
- `_loads(value: str | None)` (line 205)

## Imports (first-party)

- [[apps__external_applications__models|apps/external_applications/models.py]] — evidence: `static_import`

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `static_import`

## Related tests

- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

