---
kind: source-module
source_path: apps/observability/events.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 31d5d63dd9ce24c1696ec76a17c448e50478c36446e8bdd9000e6e1dcf14826a
---

# apps/observability/events.py

Generated structural note. Source file is authoritative: `apps/observability/events.py` (sha256 `31d5d63dd9ce24c1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/events.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7224 bytes |
| Source sha256 | `31d5d63dd9ce24c1696ec76a17c448e50478c36446e8bdd9000e6e1dcf14826a` |

## Entry points

- `EventStatus` (public_class, line 9)
- `ErrorCode` (public_class, line 17)
- `ErrorSeverity` (public_class, line 96)
- `HealthState` (public_class, line 103)
- `ObservabilityEvent` (public_class, line 112) — via `dataclass`
- `ComponentHealth` (public_class, line 166) — via `dataclass`
- `HealthSnapshot` (public_class, line 192) — via `dataclass`

## Classes

- `EventStatus` (line 9) — inherits str, Enum
- `ErrorCode` (line 17) — inherits str, Enum
- `ErrorSeverity` (line 96) — inherits str, Enum
- `HealthState` (line 103) — inherits str, Enum
- `ObservabilityEvent` (line 112) — Structured observability event - lightweight, no PII.
  - methods: `to_dict`, `from_timing_context`
- `ComponentHealth` (line 166) — Health state for a single component.
  - methods: `to_dict`
- `HealthSnapshot` (line 192) — Overall system health snapshot.
  - methods: `to_dict`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__buffer|apps/observability/buffer.py]] — evidence: `static_import`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

