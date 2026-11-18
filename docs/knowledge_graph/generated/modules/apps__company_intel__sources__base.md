---
kind: source-module
source_path: apps/company_intel/sources/base.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 7295efea04bc90d4b5be6dd5c0824055c2f4b8e19e2c9865dda7043c47d5d005
---

# apps/company_intel/sources/base.py

> Source adapter contract for company ecosystems. Every company ecosystem (YC/Work at a Startup today, Product Hunt / YC's main directory / a16z portfolio / … later) implements :class:`CompanySourceAdapter` and owns its own DOM selectors, navigation, authentication requirements, pagination, rate limits, retry policies and error classification. Nothing outside an adapter may know selectors. Everythi…

Generated structural note. Source file is authoritative: `apps/company_intel/sources/base.py` (sha256 `7295efea04bc90d4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/base.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5434 bytes |
| Source sha256 | `7295efea04bc90d4b5be6dd5c0824055c2f4b8e19e2c9865dda7043c47d5d005` |

## Entry points

- `FounderSighting` (public_class, line 30) — via `dataclass(frozen=True)`
- `JobSighting` (public_class, line 40) — via `dataclass(frozen=True)`
- `CompanySighting` (public_class, line 69) — via `dataclass(frozen=True)`
- `DirectoryPage` (public_class, line 92) — via `dataclass(frozen=True)`
- `SourceError` (public_class, line 107)
- `SourceAccessBlocked` (public_class, line 116)
- `CompanySourceAdapter` (public_class, line 124)

## Classes

- `FounderSighting` (line 30) — Public professional profile info for a founder. Never private data.
- `JobSighting` (line 40) — One open position observed on a source.
- `CompanySighting` (line 69) — One company observed on a source. All fields best-effort/nullable.
- `DirectoryPage` (line 92) — One page of directory results. ``next_cursor`` is the opaque resume token for the next page; ``None`` means "no further page is known" (either the end or an unverified pagination mechanism — check ``…
- `SourceError` (line 107) — inherits RuntimeError — Classify an adapter failure without leaking provider details.
  - methods: `__init__`
- `SourceAccessBlocked` (line 116) — inherits SourceError — The source refused access (auth wall, CAPTCHA, 403/429). Detection only. The operator resolves the block manually; adapters must never attempt to bypass it.
- `CompanySourceAdapter` (line 124) — inherits ABC — Contract implemented by every company ecosystem source.
  - methods: `__init__`, `source_metadata`, `validate_source_access`, `list_directory`, `get_company_details`, `discover_company_jobs`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `static_import`
- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `static_import`
- [[apps__company_intel__sources__init|apps/company_intel/sources/__init__.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_site|apps/company_intel/sources/waas_site.py]] — evidence: `static_import`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `static_import`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `test_reference`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

