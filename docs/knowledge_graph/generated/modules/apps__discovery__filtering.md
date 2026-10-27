---
kind: source-module
source_path: apps/discovery/filtering.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 2db12551807b3673eb99677a5cca370ec8e43d418f9c2665fb1645f533f873d7
---

# apps/discovery/filtering.py

> Hard filters evaluated before scoring/persistence of READY state.

Generated structural note. Source file is authoritative: `apps/discovery/filtering.py` (sha256 `2db12551807b3673…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/filtering.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1388 bytes |
| Source sha256 | `2db12551807b3673eb99677a5cca370ec8e43d418f9c2665fb1645f533f873d7` |

## Entry points

- `FilterResult` (public_class, line 9) — via `dataclass`
- `FilterConfig` (public_class, line 15) — via `dataclass(frozen=True)`
- `evaluate_filters` (public_function, line 22)

## Classes

- `FilterResult` (line 9)
- `FilterConfig` (line 15)

## Functions

- `evaluate_filters(job, config: FilterConfig)` (line 22)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

