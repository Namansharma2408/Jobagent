---
kind: source-module
source_path: apps/leadgen/sources/wikipedia_directory.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: de9191c1c6ef531591445a2481a5e84869a21ffd71875eae0ae554ac9594552a
---

# apps/leadgen/sources/wikipedia_directory.py

> The company directory: Wikipedia category listings of employers. Why this source exists ---------------------- The people channels (a public search index, a company's own team page) need a list of employers to work with. Hand-written lists do not scale and do not cover the world. **Wikipedia category pages** do: the category tree of software companies lists an industry *by country*, and every cou…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/wikipedia_directory.py` (sha256 `de9191c1c6ef5315…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/wikipedia_directory.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 19544 bytes |
| Source sha256 | `de9191c1c6ef531591445a2481a5e84869a21ffd71875eae0ae554ac9594552a` |

## Entry points

- `WikipediaDirectoryAdapter` (public_class, line 79)
- `build_directory_plan` (public_function, line 465)

## Classes

- `WikipediaDirectoryAdapter` (line 79) — inherits ContactSourceAdapter — Discover employers from the permitted public category listings.
  - methods: `__init__`, `fetcher`, `wikidata_fetcher`, `requests_made`, `per_page`, `permission_basis`, `check_access_local`, `check_access`, `build_search_query`, `supports_query`, `fetch_companies_page`, `fetch_people_page`, `_members_of_subcategories`, `enrich_person`, `_company_record`, `_wikidata_facts`, `_bump`, `metrics_snapshot`

## Functions

- `_country_from_category(title: str)` (line 454) — The country a country listing names ("Software companies of X").
- `build_directory_plan(*, categories: list[str], countries: list[str] | None=None, region_of: dict[str, str] | None=None, max_queries: int | None=None)` (line 465) — Build the directory plan: one entry per category listing.

## Imports (first-party)

- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia|apps/leadgen/sources/wikipedia.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

