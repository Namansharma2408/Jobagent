---
kind: source-module
source_path: apps/observability/buffer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 4009a715d6f42e205e60137ea0f797c89642a9ea83d81fbf5e9ca5c7e097d1da
---

# apps/observability/buffer.py

Generated structural note. Source file is authoritative: `apps/observability/buffer.py` (sha256 `4009a715d6f42e20…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/buffer.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8951 bytes |
| Source sha256 | `4009a715d6f42e205e60137ea0f797c89642a9ea83d81fbf5e9ca5c7e097d1da` |

## Entry points

- `RecentEventBuffer` (public_class, line 12) — via `dataclass`
- `get_recent_buffer` (public_function, line 79)
- `reset_recent_buffer` (public_function, line 88)
- `TrendDataPoint` (public_class, line 95) — via `dataclass`
- `TrendAggregator` (public_class, line 105)
- `get_trend_aggregator` (public_function, line 226)
- `reset_trend_aggregator` (public_function, line 235)

## Classes

- `RecentEventBuffer` (line 12) — Bounded ring buffer for recent events.
  - methods: `__post_init__`, `add`, `add_many`, `get_recent`, `get_since`, `get_by_operation`, `get_by_status`, `get_by_error_code`, `clear`, `__len__`, `__iter__`
- `TrendDataPoint` (line 95) — Single trend data point for aggregation across runs.
- `TrendAggregator` (line 105) — Aggregates metrics across runs for trend analysis.
  - methods: `__init__`, `add_run`, `get_trend`, `get_application_median_trend`, `get_resolution_rate_trend`, `get_required_resolution_rate_trend`, `get_llm_rate_trend`, `get_failure_rate_trend`, `get_mapping_hit_rate_trend`, `get_rule_hit_rate_trend`, `get_scanner_timing_trend`, `get_transition_timing_trend`, `get_all_trends`, `compute_trend_statistics`, `clear`

## Functions

- `get_recent_buffer()` (line 79)
- `reset_recent_buffer()` (line 88)
- `get_trend_aggregator()` (line 226)
- `reset_trend_aggregator()` (line 235)

## Imports (first-party)

- [[apps__observability__events|apps/observability/events.py]] — evidence: `static_import`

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

