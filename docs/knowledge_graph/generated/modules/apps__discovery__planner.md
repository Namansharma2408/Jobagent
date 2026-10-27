---
kind: source-module
source_path: apps/discovery/planner.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: edcca6773edfdd06902b1627dd7a842bbab874b069b696b75e17973176d09bb4
---

# apps/discovery/planner.py

> Explicit search planning: which provider gets which queries.

Generated structural note. Source file is authoritative: `apps/discovery/planner.py` (sha256 `edcca6773edfdd06…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/planner.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1231 bytes |
| Source sha256 | `edcca6773edfdd06902b1627dd7a842bbab874b069b696b75e17973176d09bb4` |

## Entry points

- `SearchQuery` (public_class, line 9) — via `dataclass(frozen=True)`
- `build_search_plan` (public_function, line 18)

## Classes

- `SearchQuery` (line 9)

## Functions

- `build_search_plan(config: dict)` (line 18) — Produce provider-specific queries from the runtime search config.

## Imports (first-party)

- No first-party imports detected.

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

