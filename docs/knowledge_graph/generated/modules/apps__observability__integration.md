---
kind: source-module
source_path: apps/observability/integration.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 7a3e3207b24d4e2787f3c608f02a4cee2229fd3b55c76d55c07195feb81d040e
---

# apps/observability/integration.py

Generated structural note. Source file is authoritative: `apps/observability/integration.py` (sha256 `7a3e3207b24d4e27…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/integration.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16843 bytes |
| Source sha256 | `7a3e3207b24d4e2787f3c608f02a4cee2229fd3b55c76d55c07195feb81d040e` |

## Entry points

- `ObservabilityContext` (public_class, line 19)
- `StageContext` (public_class, line 241)
- `create_observability_context` (public_function, line 315)
- `RunObservability` (public_class, line 332)
- `record_timing` (public_function, line 425)
- `increment_counter` (public_function, line 439)
- `record_error` (public_function, line 452)
- `timed_operation` (public_function, line 466)

## Classes

- `ObservabilityContext` (line 19) — Extended timing context with full observability integration.
  - methods: `__init__`, `timing_ctx`, `correlation_id`, `with_application`, `with_job`, `with_stage`, `stage`, `record`, `count`, `error`, `warning`, `set_component_health`, `get_summary`, `get_exclusive_time`, `get_inclusive_time`
- `StageContext` (line 241) — Context manager for a timed stage with exclusive time tracking.
  - methods: `__init__`, `__enter__`, `__exit__`, `record_field`
- `RunObservability` (line 332) — Manages observability for an entire run.
  - methods: `__init__`, `context`, `start_application`, `end_application`, `end_run`, `generate_json_report`, `generate_human_report`

## Functions

- `create_observability_context(run_id: str | None=None, app_id: str | None=None, job_id: str | None=None, company: str | None=None, stage: str='')` (line 315) — Factory for creating observability context.
- `record_timing(ctx: TimingContext | ObservabilityContext, operation: str, duration_ms: int, **metadata: Any)` (line 425) — Record timing from any context.
- `increment_counter(ctx: TimingContext | ObservabilityContext, counter: str, value: int=1, labels: dict[str, str] | None=None)` (line 439) — Increment counter from any context.
- `record_error(ctx: ObservabilityContext, operation: str, error_code: ErrorCode, message: str, severity: ErrorSeverity=ErrorSeverity.ERROR, duration_ms: int=0, **metadata: Any)` (line 452) — Record error from observability context.
- `timed_operation(operation_name: str)` (line 466) — Decorator to automatically time a function.

## Imports (first-party)

- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__observability__buffer|apps/observability/buffer.py]] — evidence: `static_import`
- [[apps__observability__context|apps/observability/context.py]] — evidence: `static_import`
- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `PERFORMANCE_DEBUG`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

