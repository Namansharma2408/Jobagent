---
kind: source-module
source_path: apps/leadgen/sources/registry.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: f96bb0ed32039c68e2511cc94062bcd0bb6a5eb31a2faed829d6b71e299c06af
---

# apps/leadgen/sources/registry.py

> Source registry: name -> adapter factory. A source is configured in ``config/leadgen.yaml``; the registry maps its ``type`` to an adapter class. The registry is the only place that knows about concrete providers, so adding a licensed provider is a configuration change plus (optionally) one adapter class.

Generated structural note. Source file is authoritative: `apps/leadgen/sources/registry.py` (sha256 `f96bb0ed32039c68…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/registry.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3204 bytes |
| Source sha256 | `f96bb0ed32039c68e2511cc94062bcd0bb6a5eb31a2faed829d6b71e299c06af` |

## Entry points

- `register_adapter` (public_function, line 49)
- `adapter_types` (public_function, line 54)
- `build_adapter` (public_function, line 58)
- `build_adapters` (public_function, line 79)

## Classes

- None.

## Functions

- `register_adapter(type_name: str, factory: Callable[..., ContactSourceAdapter])` (line 49) — Register an adapter factory under a source ``type``.
- `adapter_types()` (line 54)
- `build_adapter(source_config: dict, *, policy: RetryPolicy | None=None)` (line 58) — Instantiate the adapter for a configured source.
- `build_adapters(configs: list[dict], *, policy: RetryPolicy | None=None)` (line 79) — Instantiate every configured source, keyed by name.

## Imports (first-party)

- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__csv_import|apps/leadgen/sources/csv_import.py]] — evidence: `static_import`
- [[apps__leadgen__sources__licensed_api|apps/leadgen/sources/licensed_api.py]] — evidence: `static_import`
- [[apps__leadgen__sources__operator_store|apps/leadgen/sources/operator_store.py]] — evidence: `static_import`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__check_sources|apps/leadgen/management/commands/check_sources.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__configure_sources|apps/leadgen/management/commands/configure_sources.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__sources__init|apps/leadgen/sources/__init__.py]] — evidence: `static_import`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `static_import`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `test_reference`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

