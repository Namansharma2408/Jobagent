---
kind: source-module
source_path: apps/pacing/scheduler.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 063270716d5419bb0694cc21b14f4f1c103942417f0fe7cacf537e4553523ace
---

# apps/pacing/scheduler.py

> Persistent application scheduler. Survives process restarts. RUNNING entries discovered at startup are demoted to UNKNOWN so submission state can be verified externally before any resume decision.

Generated structural note. Source file is authoritative: `apps/pacing/scheduler.py` (sha256 `063270716d5419bb…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/scheduler.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7169 bytes |
| Source sha256 | `063270716d5419bb0694cc21b14f4f1c103942417f0fe7cacf537e4553523ace` |

## Entry points

- `SchedulerEntry` (public_class, line 30) — via `dataclass`
- `ApplicationScheduler` (public_class, line 78)

## Classes

- `SchedulerEntry` (line 30)
  - methods: `to_row`, `from_row`
- `ApplicationScheduler` (line 78)
  - methods: `__init__`, `_connect`, `_init`, `enqueue`, `enqueue_if_absent`, `get`, `update`, `list_by_status`, `due`, `recover_interrupted`, `schedule_retry`, `block`

## Functions

- None.

## Data model

- SQL table `application_queue` created or referenced here.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/application_scheduler.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

