---
kind: source-module
source_path: apps/observability/summary.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 98e6afd62295c9942875d8c2bb32fdab0b7770f0d4d1c99de51326d350d73a70
---

# apps/observability/summary.py

Generated structural note. Source file is authoritative: `apps/observability/summary.py` (sha256 `98e6afd62295c994…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/summary.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19522 bytes |
| Source sha256 | `98e6afd62295c9942875d8c2bb32fdab0b7770f0d4d1c99de51326d350d73a70` |

## Entry points

- `RunSummary` (public_class, line 14) — via `dataclass`
- `ApplicationSummary` (public_class, line 58) — via `dataclass`
- `FormSizeAggregation` (public_class, line 94) — via `dataclass`
- `FieldTypeAggregation` (public_class, line 114) — via `dataclass`
- `SourceAggregation` (public_class, line 136) — via `dataclass`
- `TransitionAggregation` (public_class, line 154) — via `dataclass`
- `WaitAggregation` (public_class, line 174) — via `dataclass`
- `BottleneckRanking` (public_class, line 190) — via `dataclass`
- `AlertEvent` (public_class, line 210) — via `dataclass`
- `SummaryBuilder` (public_class, line 237)
- `AlertManager` (public_class, line 422)
- `get_alert_manager` (public_function, line 573)

## Classes

- `RunSummary` (line 14) — Run-level summary.
  - methods: `to_dict`
- `ApplicationSummary` (line 58) — Application-level summary.
  - methods: `to_dict`
- `FormSizeAggregation` (line 94) — Aggregation by form size buckets.
  - methods: `to_dict`
- `FieldTypeAggregation` (line 114) — Aggregation by field type.
  - methods: `to_dict`
- `SourceAggregation` (line 136) — Aggregation by resolution source.
  - methods: `to_dict`
- `TransitionAggregation` (line 154) — Aggregation by transition type.
  - methods: `to_dict`
- `WaitAggregation` (line 174) — Aggregation by wait type.
  - methods: `to_dict`
- `BottleneckRanking` (line 190) — Ranked bottleneck entry.
  - methods: `to_dict`
- `AlertEvent` (line 210) — Structured alert event.
  - methods: `to_dict`
- `SummaryBuilder` (line 237) — Builds run and application summaries from collected data.
  - methods: `__init__`, `build_run_summary`, `build_application_summary`, `_build_bottlenecks`, `build_form_size_aggregation`, `build_field_type_aggregation`, `build_source_aggregation`, `build_transition_aggregation`, `build_wait_aggregation`
- `AlertManager` (line 422) — Manages alert conditions and deduplication.
  - methods: `__init__`, `_default_thresholds`, `check_conditions`, `_get_or_create_alert`, `get_active_alerts`, `clear_alert`, `clear_all`

## Functions

- `get_alert_manager()` (line 573)

## Imports (first-party)

- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `static_import`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`

## Dependents

- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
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

