---
kind: source-module
source_path: apps/pacing/metrics.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: 14962fbbc0fd7ff827a13636fc370e6e24b6273b489e6a5957cf3b7cad26574f
---

# apps/pacing/metrics.py

> In-process metrics with optional export to the existing observability collector.

Generated structural note. Source file is authoritative: `apps/pacing/metrics.py` (sha256 `14962fbbc0fd7ff8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/metrics.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2169 bytes |
| Source sha256 | `14962fbbc0fd7ff827a13636fc370e6e24b6273b489e6a5957cf3b7cad26574f` |

## Entry points

- `MetricsRegistry` (public_class, line 28)
- `get_metrics` (public_function, line 72)

## Classes

- `MetricsRegistry` (line 28)
  - methods: `__init__`, `increment`, `record_duration`, `set_gauge`, `snapshot`, `export_counter`

## Functions

- `get_metrics()` (line 72)

## Imports (first-party)

- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`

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

