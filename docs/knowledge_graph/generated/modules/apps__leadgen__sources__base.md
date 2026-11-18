---
kind: source-module
source_path: apps/leadgen/sources/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: ecde8834aa1114de4f1a1fa2b1819a051d0803757e18c8cfe50c1f1aa35108e5
---

# apps/leadgen/sources/base.py

> Pluggable data-source adapters for contact discovery. The adapter contract is deliberately small: * an adapter declares its **capabilities** (does it authorize bulk extraction? does it support pagination? does it need a credential?); * an adapter yields :class:`RawContactRecord` objects and never writes to the database; * an adapter that is not authorized for automated collection refuses to run a…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/base.py` (sha256 `ecde8834aa1114de…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/base.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16201 bytes |
| Source sha256 | `ecde8834aa1114de4f1a1fa2b1819a051d0803757e18c8cfe50c1f1aa35108e5` |

## Entry points

- `SourceError` (public_class, line 33)
- `SourceRestrictedError` (public_class, line 37)
- `SourceBlockedError` (public_class, line 41)
- `SourceAccessDeniedError` (public_class, line 81)
- `UnauthorizedAccessError` (public_class, line 119)
- `RateLimitedError` (public_class, line 123)
- `SourceProtocolError` (public_class, line 131)
- `SourceCapabilities` (public_class, line 143) — via `dataclass(frozen=True)`
- `RawContactRecord` (public_class, line 160) — via `dataclass`
- `RawCompanyRecord` (public_class, line 217) — via `dataclass`
- `FetchResult` (public_class, line 243) — via `dataclass`
- `RetryPolicy` (public_class, line 263) — via `dataclass`
- `ContactSourceAdapter` (public_class, line 311)
- `is_valid_http_url` (public_function, line 422)
- `utcnow` (public_function, line 434)
- `unique_records` (public_function, line 438)

## Classes

- `SourceError` (line 33) — inherits Exception — Base class for source failures.
- `SourceRestrictedError` (line 37) — inherits SourceError — The source does not authorize the requested collection mode.
- `SourceBlockedError` (line 41) — inherits SourceRestrictedError — The source refused automated access. This is different from a *misconfiguration*: the source is reachable and permitted in principle, but it refuses this client (a bot protection page, an explicit ac…
  - methods: `__init__`, `facts`
- `SourceAccessDeniedError` (line 81) — inherits SourceError — The source answered with a *soft* refusal (an access-protection page). A protection page is not the same as a closed door: the source answered, but it asked this client to slow down. The condition is…
  - methods: `__init__`, `facts`
- `UnauthorizedAccessError` (line 119) — inherits SourceError — The source refused the request (401/403) or a credential is missing.
- `RateLimitedError` (line 123) — inherits SourceError — The source asked us to slow down (429).
  - methods: `__init__`
- `SourceProtocolError` (line 131) — inherits SourceError — The source answered, but not in the documented format. This is deliberately **not** retried: a response that does not match the documented contract is a configuration or contract problem, and retryin…
- `SourceCapabilities` (line 143) — What a source authorizes.
- `RawContactRecord` (line 160) — A record as returned by a source, before validation.
  - methods: `payload_hash`
- `RawCompanyRecord` (line 217) — An employer as returned by a source, before validation.
- `FetchResult` (line 243) — Result of one adapter execution.
  - methods: `returned`
- `RetryPolicy` (line 263) — Bounded retries with exponential backoff.
  - methods: `delay_for`, `run`
- `ContactSourceAdapter` (line 311) — Base class for every contact source.
  - methods: `__init__`, `permission_basis`, `assert_can_execute`, `supports_query`, `page_size_for`, `check_access_local`, `check_access`, `fetch`, `_fetch`, `iter_records`

## Functions

- `is_valid_http_url(url: str | None)` (line 422) — True when ``url`` is an absolute http(s) URL with a host.
- `utcnow()` (line 434)
- `unique_records(records: Iterable[RawContactRecord])` (line 438) — De-duplicate a batch by source record id, keeping the first.

## Imports (first-party)

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__check_sources|apps/leadgen/management/commands/check_sources.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__init|apps/leadgen/sources/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__sources__csv_import|apps/leadgen/sources/csv_import.py]] — evidence: `static_import`
- [[apps__leadgen__sources__licensed_api|apps/leadgen/sources/licensed_api.py]] — evidence: `static_import`
- [[apps__leadgen__sources__operator_store|apps/leadgen/sources/operator_store.py]] — evidence: `static_import`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[tests__leadgen_factories|tests/leadgen_factories.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `static_import`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `static_import`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `static_import`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `test_reference`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `test_reference`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `test_reference`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

