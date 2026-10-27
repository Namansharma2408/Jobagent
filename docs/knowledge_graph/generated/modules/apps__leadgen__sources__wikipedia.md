---
kind: source-module
source_path: apps/leadgen/sources/wikipedia.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 2d41524b5b6580a2cbf50715d23c61df7d2ecf4ef12509e272a6abe9a7159fef
---

# apps/leadgen/sources/wikipedia.py

> Permitted public encyclopedic facts: Wikipedia and Wikidata pages. Two *permitted* public sources are used here: ``en.wikipedia.org`` Article pages and **category pages**. ``robots.txt`` allows ``/wiki/`` (it only disallows ``/w/``, ``/api/`` and the ``/wiki/Special:`` namespace), so an article or a category listing may be retrieved. The article carries the employer's website, its headquarters an…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/wikipedia.py` (sha256 `2d41524b5b6580a2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/wikipedia.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11117 bytes |
| Source sha256 | `2d41524b5b6580a2cbf50715d23c61df7d2ecf4ef12509e272a6abe9a7159fef` |

## Entry points

- `WikidataFacts` (public_class, line 60) — via `dataclass`
- `wikidata_item_id` (public_function, line 80)
- `parse_wikidata_item` (public_function, line 158)
- `parse_category_subcategories` (public_function, line 287)
- `parse_category_members` (public_function, line 292)
- `normalize_category` (public_function, line 297)
- `category_url` (public_function, line 307)
- `article_url` (public_function, line 317)
- `unique_pairs` (public_function, line 323)

## Classes

- `WikidataFacts` (line 60) — What a Wikidata item page states about an organisation.
  - methods: `has_size`

## Functions

- `wikidata_item_id(html: str)` (line 80) — The Wikidata item of a Wikipedia article ("" when there is none). The article links its own item; reading that link is not a request to the item host.
- `_soup(html: str)` (line 92)
- `_statement_groups(html: str)` (line 100) — The statements of an item page, grouped by property id. Each property maps to a list of statements; a statement is a dict with the value, the link and the qualifiers.
- `_to_int(text: str)` (line 148)
- `parse_wikidata_item(html: str, *, source_url: str='')` (line 158) — Read the organisation facts a Wikidata item page states. Only the properties the page actually renders are read. A company without an employee statement keeps an **unknown** size: the record then goe…
- `_country_code(href: str)` (line 212) — The ISO country code a Wikidata country link carries ("" if none).
- `_category_links(html: str, base_url: str, *, subcategories: bool)` (line 248) — The (title, url) pairs a category page lists. ``subcategories`` selects the country/industry sub-listings; with ``False`` the direct members of the category are returned. A link into another namespac…
- `parse_category_subcategories(html: str, *, base_url: str='')` (line 287) — The sub-listings of a category page (the countries of an industry).
- `parse_category_members(html: str, *, base_url: str='')` (line 292) — The direct members of a category page (the companies of a country).
- `normalize_category(name: str)` (line 297) — The canonical ``Category:<Name>`` form of a category name.
- `category_url(base_url: str, name: str)` (line 307) — The URL of a category page. The colon of the ``Category:`` namespace stays in the path (it is a legal path character); it is never turned into a URL scheme.
- `article_url(base_url: str, title: str)` (line 317) — The URL of an article page.
- `unique_pairs(pairs: Iterable[tuple[str, str]])` (line 323) — De-duplicate (title, url) pairs, keeping the first occurrence.

## Imports (first-party)

- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`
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

