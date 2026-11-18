---
kind: source-module
source_path: apps/leadgen/sources/web_toolkit.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 697a4a451008480a0e1a70fac81d0818602071bfe065c16ef1ad70a021038297
---

# apps/leadgen/sources/web_toolkit.py

> Shared web toolkit: transport, robots enforcement and page parsing. This module holds the parts that every permitted public-web source needs and that must behave *identically* no matter which source they serve: * :class:`RobotsGuard` - reads ``robots.txt`` at runtime and refuses a path the directives disallow; * :class:`DomainThrottle` - a conservative per-host request rate with a per-run block l…

Generated structural note. Source file is authoritative: `apps/leadgen/sources/web_toolkit.py` (sha256 `697a4a451008480a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/sources/web_toolkit.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 40461 bytes |
| Source sha256 | `697a4a451008480a0e1a70fac81d0818602071bfe065c16ef1ad70a021038297` |

## Entry points

- `HttpOutcome` (public_class, line 148) — via `dataclass`
- `RobotsGuard` (public_class, line 162)
- `DomainThrottle` (public_class, line 253)
- `HttpFetcher` (public_class, line 304)
- `IndexedResult` (public_class, line 538) — via `dataclass`
- `ProfileFacts` (public_class, line 554) — via `dataclass`
- `normalize_profile_candidate` (public_function, line 564)
- `detect_access_protection` (public_function, line 627)
- `parse_index_results` (public_function, line 632)
- `parse_profile_facts` (public_function, line 699)
- `record_from_result` (public_function, line 900)
- `CompanyFacts` (public_class, line 965) — via `dataclass`
- `parse_employee_count` (public_function, line 984)
- `parse_wikipedia_infobox` (public_function, line 1018)
- `parse_website_employee_statement` (public_function, line 1127)
- `count_relevant_roles` (public_function, line 1160)
- `unique_profile_urls` (public_function, line 1179)

## Classes

- `HttpOutcome` (line 148) — The result of one HTTP GET.
  - methods: `ok`
- `RobotsGuard` (line 162) — Read and enforce ``robots.txt`` at runtime. The directives are fetched with the same client (and the same timeout) as the pages themselves and are cached per host. A host without a ``robots.txt`` is…
  - methods: `__init__`, `_rules`, `_http_get`, `allowed`
- `DomainThrottle` (line 253) — A conservative per-host request rate. Every host has its own last-request timestamp. A host that refuses access can be *blocked* for the rest of the run: it is then never contacted again.
  - methods: `__init__`, `block`, `is_blocked`, `blocked_reason`, `wait`
- `HttpFetcher` (line 304) — A small HTTP client with the failure taxonomy the pipeline needs. * ``401``/``403`` -> :class:`UnauthorizedAccessError` (permanent) * ``404`` -> :class:`SourceProtocolError` (permanent) * ``429`` ->…
  - methods: `__init__`, `_session_get`, `_raise_for_status`, `get`
- `IndexedResult` (line 538) — One result of a search index (or one profile link on a page).
  - methods: `identifier`
- `ProfileFacts` (line 554) — The professional facts a permitted page exposes about a profile.
- `CompanyFacts` (line 965) — What a permitted public page says about an employer.

## Functions

- `normalize_profile_candidate(url: str)` (line 564) — Canonicalise a LinkedIn profile URL, or return ``""``. Only ``linkedin.com/in/<slug>`` (and the legacy ``/pub/<slug>``) is accepted; the slug is kept verbatim apart from case-folding of the host. Not…
- `_unwrap_redirect(href: str, base_url: str)` (line 593) — Resolve a search-engine redirect to the real target URL.
- `_clean_text(text: str)` (line 607)
- `_match_protection(text: str, markers: Iterable[str])` (line 611) — The first protection marker the body contains ("" when there is none). The markers describe the source's **own** access-protection page. Matching one is a statement about what the source answered - i…
- `detect_access_protection(text: str, markers: Iterable[str])` (line 627) — Public wrapper around :func:`_match_protection`.
- `parse_index_results(html: str, *, base_url: str='', channel: str='search_index')` (line 632) — Extract the profile links a permitted result page exposes. The parser is structural (it looks for anchors and their enclosing result block), not a regular expression over the whole document, and it o…
- `_extract_snippet(anchor)` (line 677) — Find the descriptive text that belongs to a result anchor.
- `parse_profile_facts(title: str, snippet: str='')` (line 699) — Read the professional facts a result title exposes. A public search result title for a professional profile normally reads ``<Name> - <Title> at <Company> | LinkedIn``. Only that structure is underst…
- `_looks_like_person_name(name: str)` (line 765) — A conservative check that a string looks like a person's name.
- `_looks_like_job_title(text: str)` (line 851) — Whether a short text reads like a role rather than a name.
- `_split_title_and_company(text: str)` (line 870) — Split ``"Senior Engineer at Google"`` into title and company.
- `_extract_location(snippet: str)` (line 881) — Read an explicitly labelled location out of a result snippet.
- `record_from_result(result: IndexedResult, *, source_name: str, permission_basis: str='public_web', query_text: str='')` (line 900) — Turn one index result into a raw contact record. The professional facts come from the **result title and snippet** the index published - never from the profile page, which is never fetched. A result…
- `parse_employee_count(text: str)` (line 984) — Read an employee count out of a free-text fragment. Returns ``(exact, minimum, maximum)``. A range yields a minimum and a maximum; a single number yields an exact count; anything else yields ``(None,…
- `_to_int(text: str)` (line 1008)
- `parse_wikipedia_infobox(html: str, *, source_url: str='')` (line 1018) — Read the employer facts from a Wikipedia article. The infobox carries the employee count, the website, the industry and the headquarters. A field that is absent stays empty: it is never guessed from…
- `_absolute(url: str, base_url: str)` (line 1065)
- `_domain_of(url: str)` (line 1079)
- `_registrable_domain(host: str)` (line 1089) — The domain a company owns, without the sub-domain prefix. A team page is often published on ``about.example.com`` or ``team.example.com``; that is still the company's own site.
- `_country_from_headquarters(text: str)` (line 1109) — Best-effort country from a headquarters string. The last comma-separated part is usually the country; it is only accepted when it names a known country.
- `parse_website_employee_statement(html: str)` (line 1127) — Read an employee count a company's own page states. Only explicit statements count: "over 500 employees", "a team of 200", "500+ employees". A page without such a statement yields ``(None, None, None…
- `count_relevant_roles(records: Iterable[Any])` (line 1160) — How many records carry a hiring-manager role. The role is classified with the *same* deterministic classifier the pipeline uses, so the metric and the stored persona can never disagree.
- `unique_profile_urls(urls: Iterable[str])` (line 1179) — De-duplicate profile URLs, keeping the first occurrence.

## Imports (first-party)

- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `static_import`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- [[apps__email_discovery__discovery__public_web|apps/email_discovery/discovery/public_web.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia|apps/leadgen/sources/wikipedia.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`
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

