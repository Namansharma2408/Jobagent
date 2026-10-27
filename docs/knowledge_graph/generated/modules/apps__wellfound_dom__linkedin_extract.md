---
kind: source-module
source_path: apps/wellfound_dom/linkedin_extract.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 3b2d21f9f3fb271652b1f2c5ce890ed87bb6bf30eda7aa94d5a2b7fad91ae004
---

# apps/wellfound_dom/linkedin_extract.py

> LinkedIn contact extraction + dedup for the Wellfound DOM bulk run.

Generated structural note. Source file is authoritative: `apps/wellfound_dom/linkedin_extract.py` (sha256 `3b2d21f9f3fb2716…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/linkedin_extract.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4130 bytes |
| Source sha256 | `3b2d21f9f3fb271652b1f2c5ce890ed87bb6bf30eda7aa94d5a2b7fad91ae004` |

## Entry points

- `ContactCandidate` (public_class, line 24) — via `dataclass`
- `classify_linkedin_url` (public_function, line 36)
- `canonical_linkedin_url` (public_function, line 69)
- `extract_linkedin_contacts` (public_function, line 78)

## Classes

- `ContactCandidate` (line 24) — A discovered LinkedIn contact (discovery only; never messaged).

## Functions

- `classify_linkedin_url(url: str)` (line 36) — Classify a LinkedIn URL. Returns ``(canonical_url, reason)``. Canonical URLs always use the ``https://www.linkedin.com/in/<slug>`` form with query/fragment stripped. Invalid or non-profile URLs retur…
- `canonical_linkedin_url(url: str)` (line 69) — Canonical ``https://www.linkedin.com/in/<slug>`` URL, or "". Never infers a profile URL from a name; only explicit URLs are accepted.
- `extract_linkedin_contacts(html: str='', *, company: str='', source_job_id: str='', listings: list | None=None)` (line 78) — Extract unique LinkedIn contacts from HTML and/or parsed listings. Dedupes by canonical URL so a contact shared across listings is returned once (first-seen source wins).

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

