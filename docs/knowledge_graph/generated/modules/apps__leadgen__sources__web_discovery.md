---
kind: source-module
source_path: apps/leadgen/sources/web_discovery.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 035c06fc6f7cdb0c123c69386736dd4fe5e47686e157120072260ad6d374dc6d
---

# apps/leadgen/sources/web_discovery.py

> Web discovery: publicly indexed professional profile URLs. Why this source exists ---------------------- The lead-discovery subsystem needs *many* hiring decision-makers across the world, with the professional facts that let an operator recognise them (name, title, employer). A paid people-data provider is not an option for this project, so the facts are collected from **public web pages that are…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/web_discovery.py` (sha256 `035c06fc6f7cdb0c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/web_discovery.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 49030 bytes |
| Source sha256 | `035c06fc6f7cdb0c123c69386736dd4fe5e47686e157120072260ad6d374dc6d` |

## Entry points

- `WebDiscoveryAdapter` (public_class, line 141)
- `fold` (public_function, line 1107)

## Classes

- `WebDiscoveryAdapter` (line 141) — inherits ContactSourceAdapter — Discover professional profile URLs from permitted public pages.
  - methods: `__init__`, `fetcher`, `company_fetcher`, `requests_made`, `wikipedia_fetcher`, `wikidata_fetcher`, `per_page`, `page_size_for`, `permission_basis`, `check_access_local`, `_default_index_url`, `check_access`, `_channel_report`, `_probe_query`, `_backend`, `build_search_query`, `supports_query`, `fetch_people_page`, `fetch_companies_page`, `_fetch_company_site_page`, `_company_state`, `_queue_team_links`, `_resolve_website`, `_company_site_pages`, `_sitemap_team_pages`, `_page_to_contacts`, `enrich_person`, `enrich_organization`, `_wikipedia_facts`, `_wikidata_facts`, `_website_facts`, `_bump`, `metrics_snapshot`

## Functions

- `_clean_text(text: str)` (line 1059)
- `_team_page_rank(url: str)` (line 1082) — The rank of a published path (the most likely team page first).
- `_is_proper_company_name(name: str)` (line 1091) — Whether a name may be looked up in the public article index. A public article is only looked up for a **properly written** company name. A slug ("zest-co", "goodwall") would too easily resolve to a d…
- `fold(value: str)` (line 1107) — Accent- and case-insensitive comparison key.
- `_leaf_texts(node)` (line 1120) — The short texts of the leaf elements inside ``node``.
- `_direct_texts(node)` (line 1133) — The text that belongs to ``node`` itself (not to its children). A team page very often renders the card as ``<p><b><a ...>Name</a></b>, Role</p>``: the role is a text node next to the link, not an el…
- `_person_from_anchor(anchor)` (line 1153) — Read the name and the role that belong to a profile link. A team page usually renders a card: the person's name, their role and the link to the profile. The card is found by walking up from the link…

## Imports (first-party)

- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia|apps/leadgen/sources/wikipedia.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__sources__init|apps/leadgen/sources/__init__.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

