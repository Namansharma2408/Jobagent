---
kind: source-module
source_path: apps/discovery/service.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: e24865224980f9eab5cbe3f3183b91e6c00fda61ce4c96f4579b2f05b87409d8
---

# apps/discovery/service.py

> Discovery pipeline: search -> fetch -> normalize -> dedup -> filter -> score -> persist. Never applies to jobs.

Generated structural note. Source file is authoritative: `apps/discovery/service.py` (sha256 `e24865224980f9ea…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/service.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6926 bytes |
| Source sha256 | `e24865224980f9eab5cbe3f3183b91e6c00fda61ce4c96f4579b2f05b87409d8` |

## Entry points

- `run_discovery` (public_function, line 27)

## Classes

- None.

## Functions

- `run_discovery(*, plan, providers: dict, filter_config: FilterConfig | None=None, threshold: float | None=None)` (line 27)

## Imports (first-party)

- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `static_import`
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__scoring|apps/discovery/scoring.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__management__commands__discovery_run|apps/discovery/management/commands/discovery_run.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

