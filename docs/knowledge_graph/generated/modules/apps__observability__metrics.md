---
kind: source-module
source_path: apps/observability/metrics.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: bde73bda422245d0fd3084803f69fe0f4ed553968917e9c012e1f299473bd454
---

# apps/observability/metrics.py

Generated structural note. Source file is authoritative: `apps/observability/metrics.py` (sha256 `bde73bda422245d0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/metrics.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8849 bytes |
| Source sha256 | `bde73bda422245d0fd3084803f69fe0f4ed553968917e9c012e1f299473bd454` |

## Entry points

- `MetricPoint` (public_class, line 11) — via `dataclass`
- `AggregatedMetric` (public_class, line 21) — via `dataclass`
- `MetricsCollector` (public_class, line 77)
- `get_metrics_collector` (public_function, line 155)
- `reset_metrics_collector` (public_function, line 164)

## Classes

- `MetricPoint` (line 11) — Single metric data point.
- `AggregatedMetric` (line 21) — Aggregated metric statistics.
  - methods: `add`, `mean`, `variance`, `stddev`, `percentile`, `to_dict`
- `MetricsCollector` (line 77) — Thread-safe metrics collector with aggregation.
  - methods: `__init__`, `record`, `increment`, `get_counter`, `get_metric`, `get_all_metrics`, `get_all_counters`, `get_raw_values`, `snapshot`, `reset`

## Functions

- `get_metrics_collector()` (line 155)
- `reset_metrics_collector()` (line 164)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__observability__init|apps/observability/__init__.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `static_import`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `static_import`
- [[apps__pacing__metrics|apps/pacing/metrics.py]] — evidence: `static_import`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `static_import`

## Related tests

- [[tests__test_observability|tests/test_observability.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

