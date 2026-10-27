---
kind: source-module
source_path: apps/discovery/sources/search.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 70b8cfa4234b50bb2f099e174e46d1d9f108a8f8838691f7959bd7b1a1e36fd2
---

# apps/discovery/sources/search.py

> SearchRequest: what the caller wants, provider-agnostic. No provider is required to support every field. Fields the provider API cannot filter server-side are applied post-hoc by the discovery engine to normalized jobs (missing data is kept, never dropped — a provider that does not expose employment type must not lose jobs because the search mentioned one).

Generated structural note. Source file is authoritative: `apps/discovery/sources/search.py` (sha256 `70b8cfa4234b50bb…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/sources/search.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3578 bytes |
| Source sha256 | `70b8cfa4234b50bb2f099e174e46d1d9f108a8f8838691f7959bd7b1a1e36fd2` |

## Entry points

- `SearchRequest` (public_class, line 16) — via `dataclass(frozen=True)`
- `matches_search` (public_function, line 60)

## Classes

- `SearchRequest` (line 16) — Role / geography / work-mode criteria for one discovery run.
  - methods: `__post_init__`, `search_keywords`, `requires_capability`

## Functions

- `matches_search(job: object, search: SearchRequest)` (line 60) — Post-hoc predicate: does a normalized job satisfy the search? ``job`` is a :class:`NormalizedJob`. Missing fields never exclude — only positive mismatches do.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__source_registry|apps/discovery/management/commands/source_registry.py]] — evidence: `static_import`
- [[apps__discovery__sources__init|apps/discovery/sources/__init__.py]] — evidence: `static_import`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `static_import`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `static_import`

## Related tests

- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `test_reference`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

