---
kind: source-module
source_path: apps/core/queue_health.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: b85400626e6dde968f5a091dbe4486da9422eef9fef243ce96790a5bba6d1b81
---

# apps/core/queue_health.py

Generated structural note. Source file is authoritative: `apps/core/queue_health.py` (sha256 `b85400626e6dde96…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/queue_health.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8147 bytes |
| Source sha256 | `b85400626e6dde968f5a091dbe4486da9422eef9fef243ce96790a5bba6d1b81` |

## Entry points

- `QueueHealthSnapshot` (public_class, line 11) — via `dataclass`
- `QueueHealthTracker` (public_class, line 46) — via `dataclass`
- `get_queue_health_tracker` (public_function, line 219)
- `reset_queue_health_tracker` (public_function, line 226)

## Classes

- `QueueHealthSnapshot` (line 11) — Snapshot of queue health at a point in time.
  - methods: `total_processed`, `success_rate`, `failure_rate`
- `QueueHealthTracker` (line 46) — Tracks queue health metrics across a run.
  - methods: `mark_queued`, `mark_started`, `mark_completed`, `mark_failed`, `mark_skipped`, `mark_needs_review`, `mark_submission_uncertain`, `mark_security_challenge`, `mark_auth_required`, `record_result`, `get_snapshot`, `get_history`, `get_summary`, `is_starved`, `detect_stuck_items`, `reset`

## Functions

- `get_queue_health_tracker()` (line 219)
- `reset_queue_health_tracker()` (line 226)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `static_import`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`

## Related tests

- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `test_reference`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

