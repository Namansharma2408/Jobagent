---
kind: source-module
source_path: apps/observability/context.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 098e8248e10a2f7f5db44b2d62ba21846fa199e402a2f3cd99ef3e9b3d678a09
---

# apps/observability/context.py

Generated structural note. Source file is authoritative: `apps/observability/context.py` (sha256 `098e8248e10a2f7f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/context.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5070 bytes |
| Source sha256 | `098e8248e10a2f7f5db44b2d62ba21846fa199e402a2f3cd99ef3e9b3d678a09` |

## Entry points

- `ObservabilityContext` (public_class, line 12) — via `dataclass`
- `get_current_context` (public_function, line 113)
- `set_current_context` (public_function, line 121)
- `clear_current_context` (public_function, line 125)
- `ObservabilityContextManager` (public_class, line 129)
- `use_context` (public_function, line 148)
- `get_current_observability_context` (public_function, line 158)
- `set_current_observability_context` (public_function, line 163)

## Classes

- `ObservabilityContext` (line 12) — Unified observability context carrying correlation IDs and hierarchical stages.
  - methods: `__post_init__`, `with_job`, `with_stage`, `with_application`, `correlation_id`, `log_prefix`, `with_field`
- `ObservabilityContextManager` (line 129) — Context manager for observability context.
  - methods: `__init__`, `__enter__`, `__exit__`

## Functions

- `get_current_context()` (line 113)
- `set_current_context(ctx: ObservabilityContext)` (line 121)
- `clear_current_context()` (line 125)
- `use_context(ctx: ObservabilityContext)` (line 148)
- `get_current_observability_context()` (line 158) — Get the integration-level observability context.
- `set_current_observability_context(ctx)` (line 163)

## Imports (first-party)

- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `static_import`
- [[apps__observability__field_trace|apps/observability/field_trace.py]] — evidence: `static_import`

## Dependents

- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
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

