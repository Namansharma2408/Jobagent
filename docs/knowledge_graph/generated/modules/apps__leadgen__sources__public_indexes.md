---
kind: source-module
source_path: apps/leadgen/sources/public_indexes.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 4cca286e1bde833517ae265b906d4daf3d81e9553346a54dfe38f1d13b311ba7
---

# apps/leadgen/sources/public_indexes.py

> Independent adapters for the permitted public search indexes. Each index is a **separate adapter** with its own capability check, its own request shape and its own result parser. A source that refuses automated collection is reported as *blocked* by that source alone; it never stops the other sources, and it is never worked around. Which indexes are supported here --------------------------------…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/public_indexes.py` (sha256 `4cca286e1bde8335…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/public_indexes.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 27635 bytes |
| Source sha256 | `4cca286e1bde833517ae265b906d4daf3d81e9553346a54dfe38f1d13b311ba7` |

## Entry points

- `IndexBackend` (public_class, line 106)
- `DuckDuckGoHtmlBackend` (public_class, line 161)
- `DuckDuckGoLiteBackend` (public_class, line 195)
- `SearxNgBackend` (public_class, line 264)
- `MwmblBackend` (public_class, line 330)
- `OperatorHtmlBackend` (public_class, line 397)
- `PublicIndexAdapter` (public_class, line 457)
- `DuckDuckGoHtmlIndexAdapter` (public_class, line 699)
- `DuckDuckGoLiteIndexAdapter` (public_class, line 708)
- `MwmblIndexAdapter` (public_class, line 717)
- `SearxNgIndexAdapter` (public_class, line 726)
- `detect_protection` (public_function, line 744)

## Classes

- `IndexBackend` (line 106) — One public search index: how it is asked and how it is read.
  - methods: `__init__`, `search`, `host`, `fetch`
- `DuckDuckGoHtmlBackend` (line 161) — inherits IndexBackend — DuckDuckGo's no-JavaScript endpoint. The endpoint's ``robots.txt`` allows every path for every user agent and the endpoint exists for clients that cannot run JavaScript. The backend does **not** work…
  - methods: `search`
- `DuckDuckGoLiteBackend` (line 195) — inherits IndexBackend — DuckDuckGo's lightweight endpoint. Same published access rules as the HTML endpoint, different markup (a table of results instead of result blocks).
  - methods: `search`, `_fallback_parse`
- `SearxNgBackend` (line 264) — inherits IndexBackend — A (self-hosted) SearxNG instance. The JSON output is preferred; the HTML output is parsed when the instance does not expose JSON. An instance that answers with a browser check or a rate limit is repo…
  - methods: `search`, `_parse_json`
- `MwmblBackend` (line 330) — inherits IndexBackend — An independent open search index (no ``robots.txt``). The index publishes a documented JSON API. It is small and it does not understand the ``site:`` operator, so its yield for professional profile U…
  - methods: `search`
- `OperatorHtmlBackend` (line 397) — inherits IndexBackend — The operator-assisted workflow: saved result pages. When a public search index does not permit automated collection, the operator may search in their **own browser** and save the result page. This ba…
  - methods: `search`
- `PublicIndexAdapter` (line 457) — inherits ContactSourceAdapter — Discover professional profile URLs from one permitted index. The adapter is deliberately small: it renders the plan entry into the query text of the ``web`` dialect, asks its backend for one page and…
  - methods: `__init__`, `fetcher`, `requests_made`, `per_page`, `backend`, `permission_basis`, `check_access_local`, `check_access`, `build_search_query`, `supports_query`, `fetch_people_page`, `fetch_companies_page`, `enrich_person`, `_bump`, `metrics_snapshot`
- `DuckDuckGoHtmlIndexAdapter` (line 699) — inherits PublicIndexAdapter — DuckDuckGo's no-JavaScript endpoint as an independent source.
- `DuckDuckGoLiteIndexAdapter` (line 708) — inherits PublicIndexAdapter — DuckDuckGo's lightweight endpoint as an independent source.
- `MwmblIndexAdapter` (line 717) — inherits PublicIndexAdapter — The independent open index (no robots.txt) as its own source.
- `SearxNgIndexAdapter` (line 726) — inherits PublicIndexAdapter — A self-hosted SearxNG instance as an independent source.

## Functions

- `_plain(value: Any)` (line 380) — The plain text of a field the index may render as rich text.
- `detect_protection(text: str, markers: tuple[str, ...])` (line 744) — The protection marker a body contains ("" when there is none).

## Imports (first-party)

- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `static_import`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `test_reference`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

