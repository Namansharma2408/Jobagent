---
kind: source-module
source_path: apps/leadgen/sources/licensed_api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 51038c04713a0c2c54ccf1c0d1010326f08425af3da4017100d1cb0553d11b75
---

# apps/leadgen/sources/licensed_api.py

> Adapter for licensed professional-data providers with a public API. This adapter talks to a provider that *documents* an API for people search and that the operator is licensed to use (configured in ``config/leadgen.yaml``). It is deliberately generic: the endpoint, the field mapping and the pagination style are configuration, so no provider-specific scraping logic lives in the code base. Guarant…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/licensed_api.py` (sha256 `51038c04713a0c2c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/licensed_api.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11119 bytes |
| Source sha256 | `51038c04713a0c2c54ccf1c0d1010326f08425af3da4017100d1cb0553d11b75` |

## Entry points

- `LicensedApiAdapter` (public_class, line 98)

## Classes

- `LicensedApiAdapter` (line 98) — inherits ContactSourceAdapter — Query a licensed provider API for people records.
  - methods: `endpoint`, `token_env`, `field_map`, `results_path`, `pagination_style`, `page_size`, `max_pages`, `token`, `supports_query`, `build_params`, `_request`, `_records_from`, `_to_record`, `_fetch`, `fetch`

## Functions

- `_dig(payload: Any, path: str)` (line 69) — Read a dotted path out of a JSON payload.
- `_as_int(value: Any)` (line 87)

## Imports (first-party)

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__init|apps/leadgen/sources/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

