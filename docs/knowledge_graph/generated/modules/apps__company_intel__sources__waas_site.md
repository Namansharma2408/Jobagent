---
kind: source-module
source_path: apps/company_intel/sources/waas_site.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: b09aa717cf9ebe19d77fdd8ff68e3ae1b0acf060b1e7bb326ed722b97b14f18a
---

# apps/company_intel/sources/waas_site.py

> Browser-backed fetcher for Work at a Startup pages — authenticated session. This module provides two access modes: 1. **Legacy** (``waas_browser_fetcher``): Launches the mandatory Chrome profile and attempts to use whatever session exists. If the session is missing/expired, WaaS renders a sign-in page and the adapter raises ``SourceAccessBlocked``. This is the fallback for backward compatibility…

Generated structural note. Source file is authoritative: `apps/company_intel/sources/waas_site.py` (sha256 `b09aa717cf9ebe19…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/waas_site.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4422 bytes |
| Source sha256 | `b09aa717cf9ebe19d77fdd8ff68e3ae1b0acf060b1e7bb326ed722b97b14f18a` |

## Entry points

- `waas_browser_fetcher` (public_function, line 98) — via `contextmanager`

## Classes

- `_BrowserSession` (line 47) — Legacy browser session — attempts to use existing cookies only. If the session is missing or expired, WaaS renders a sign-in page and the adapter raises :class:`SourceAccessBlocked` — detection only,…
  - methods: `__init__`, `__enter__`, `__exit__`, `__call__`

## Functions

- `waas_browser_fetcher(headless: bool | None=None)` (line 98) — Yield a ``fetch(url) -> str`` callable bound to one browser session. Legacy mode: does not verify authentication upfront. Use ``waas_authenticated_browser`` for the interactive authenticated flow.

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `static_import`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `static_import`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `name_heuristic`
- [[tests__test_waas_algolia|tests/test_waas_algolia.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

