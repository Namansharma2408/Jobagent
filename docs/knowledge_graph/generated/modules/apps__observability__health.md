---
kind: source-module
source_path: apps/observability/health.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 58b0d7aca9484a893c918c824c7aadf88aa59a1d6b5736a2656c6b9b41ec8165
---

# apps/observability/health.py

Generated structural note. Source file is authoritative: `apps/observability/health.py` (sha256 `58b0d7aca9484a89…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/health.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8337 bytes |
| Source sha256 | `58b0d7aca9484a893c918c824c7aadf88aa59a1d6b5736a2656c6b9b41ec8165` |

## Entry points

- `HealthRule` (public_class, line 27)
- `HealthEvaluator` (public_class, line 41)
- `HealthMonitor` (public_class, line 137)
- `get_health_monitor` (public_function, line 240)
- `reset_health_monitor` (public_function, line 249)

## Classes

- `HealthRule` (line 27) — Health evaluation rule.
  - methods: `__init__`
- `HealthEvaluator` (line 41) — Evaluates overall system health from component states.
  - methods: `__init__`, `_initialize_default_rules`, `add_rule`, `evaluate`, `_severity`
- `HealthMonitor` (line 137) — Monitors component health and evaluates overall system health.
  - methods: `__init__`, `get_component`, `set_component_state`, `record_error`, `record_warning`, `get_overall_health`, `snapshot`, `get_history`, `reset_component`, `reset_all`

## Functions

- `get_health_monitor()` (line 240)
- `reset_health_monitor()` (line 249)

## Imports (first-party)

- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`

## Dependents

- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

