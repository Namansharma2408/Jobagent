---
kind: source-module
source_path: apps/discovery/sources/registry.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 9cc8846b19132d86339528f8e630cadea18e16f2e25bb0e3332a266ed9a6d38f
---

# apps/discovery/sources/registry.py

> Source-registry helpers: CRUD + deterministic source selection. The source registry is configuration/data (``JobSource`` rows). It never fetches jobs. Selection here is deterministic filtering plus priority ordering — no ranking model: hard filters (exclude): - ``enabled = False`` - ``health_status = disabled`` - provider not in the provider registry (nothing could run it) - country mismatch (onl…

Generated structural note. Source file is authoritative: `apps/discovery/sources/registry.py` (sha256 `9cc8846b19132d86…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/sources/registry.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5434 bytes |
| Source sha256 | `9cc8846b19132d86339528f8e630cadea18e16f2e25bb0e3332a266ed9a6d38f` |

## Entry points

- `SelectionResult` (public_class, line 43) — via `dataclass`
- `create_source` (public_function, line 48)
- `get_source` (public_function, line 64)
- `enable_source` (public_function, line 68)
- `disable_source` (public_function, line 78)
- `update_source` (public_function, line 86)
- `list_sources` (public_function, line 97)
- `provider_for_source` (public_function, line 110)
- `select_sources` (public_function, line 131)

## Classes

- `SelectionResult` (line 43)

## Functions

- `create_source(**kwargs: Any)` (line 48) — Create a source row. ``provider`` is stored lowercase.
- `get_source(source_id: int)` (line 64)
- `enable_source(source_id: int)` (line 68)
- `disable_source(source_id: int)` (line 78)
- `update_source(source_id: int, **kwargs: Any)` (line 86)
- `list_sources(*, provider: str | None=None, include_disabled: bool=True)` (line 97)
- `provider_for_source(source: JobSource)` (line 110) — Return the provider implementation for a source (KeyError if none).
- `_geography_ok(source: JobSource, search: SearchRequest)` (line 117)
- `select_sources(search: SearchRequest, *, provider: str | None=None, registry: Any | None=None)` (line 131) — Deterministic eligible-source selection for a search.

## Imports (first-party)

- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `static_import`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `static_import`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `static_import`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__management__commands__source_registry|apps/discovery/management/commands/source_registry.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `static_import`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `test_reference`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

