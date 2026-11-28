---
kind: source-module
source_path: apps/wellfound_dom/dom_parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 9d0f6b2d1941ff3a6848e0f642e2f97623ad54cc82388db86b04d48c609b8349
---

# apps/wellfound_dom/dom_parser.py

> BeautifulSoup-only listing/detail parser for Wellfound (no browser needed).

Generated structural note. Source file is authoritative: `apps/wellfound_dom/dom_parser.py` (sha256 `9d0f6b2d1941ff3a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/dom_parser.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 12375 bytes |
| Source sha256 | `9d0f6b2d1941ff3a6848e0f642e2f97623ad54cc82388db86b04d48c609b8349` |

## Entry points

- `RawListing` (public_class, line 28) — via `dataclass`
- `DetailData` (public_class, line 39) — via `dataclass`
- `parse_listing_html` (public_function, line 163)
- `parse_listing_file` (public_function, line 217)
- `parse_detail_html` (public_function, line 307)
- `parse_detail_file` (public_function, line 370)

## Classes

- `RawListing` (line 28)
- `DetailData` (line 39)

## Functions

- `_job_id_from_href(href: str)` (line 49)
- `_normalize_url(href: str, base_url: str=BASE_URL)` (line 62)
- `_clean(text: str)` (line 68)
- `_listing_title(anchor)` (line 72)
- `_listing_company(anchor)` (line 80)
- `_leaf_location_texts(anchor)` (line 101) — Return location tags from the innermost location spans only. Wellfound nests location spans (``Remote only`` inside a details container that itself repeats ``Remote only • Everywhere``), so joining e…
- `_listing_meta(anchor)` (line 131)
- `_is_hidden(element)` (line 142) — True when the element (or an ancestor) is visually hidden.
- `parse_listing_html(html: str, base_url: str=BASE_URL)` (line 163) — Extract job listings from a Wellfound search-results page. Tolerant of malformed HTML: never raises on bad input, returns []. Dedupes relative/absolute/query-variant links to the same job.
- `parse_listing_file(path: str | Path, base_url: str=BASE_URL)` (line 217)
- `_detail_questions(soup: BeautifulSoup)` (line 230)
- `_next_data_job_id(html: str)` (line 287) — Recover the current page's job id from Next.js ``__NEXT_DATA__``. Wellfound embeds ``params.jobId`` in the bootstrap payload, which is the authoritative id for the detail page being viewed (the ``/jo…
- `parse_detail_html(html: str, url: str='', base_url: str=BASE_URL)` (line 307)
- `parse_detail_file(path: str | Path, url: str='')` (line 370)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__wellfound_dom__normalizer|apps/wellfound_dom/normalizer.py]] — evidence: `static_import`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

