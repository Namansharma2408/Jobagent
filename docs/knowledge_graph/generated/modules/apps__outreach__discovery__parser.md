---
kind: source-module
source_path: apps/outreach/discovery/parser.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 74a87f62276423b6147784a444199213b7dbbdb9204d4ce67d0f15090f96d132
---

# apps/outreach/discovery/parser.py

> Result-card parsing for LinkedIn people-search pages. The earlier prototype read a profile URL and then took the text of the *whole* result container, which produced records like:: "Khushi Sah - 2nd Technical Recruiter @SuccessPact | ... Anant Yadav is a mutual connection - 2,758 followers" and empty headlines. Both are data-integrity bugs: a mutual connection is a *different person*, and the hea…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/parser.py` (sha256 `74a87f62276423b6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/parser.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18205 bytes |
| Source sha256 | `74a87f62276423b6147784a444199213b7dbbdb9204d4ce67d0f15090f96d132` |

## Entry points

- `SearchCandidate` (public_class, line 110) — via `dataclass`
- `ParseDiagnostics` (public_class, line 148) — via `dataclass`
- `ParseResult` (public_class, line 170) — via `dataclass`
- `canonical_profile_url` (public_function, line 180)
- `profile_identifier` (public_function, line 211)
- `normalize_text` (public_function, line 227)
- `extract_company` (public_function, line 276)
- `parse_card` (public_function, line 387)
- `parse_search_results_html` (public_function, line 493)

## Classes

- `SearchCandidate` (line 110) — One profile as read from a result card.
  - methods: `is_complete`, `to_dict`
- `ParseDiagnostics` (line 148) — What the parser saw.
  - methods: `as_dict`
- `ParseResult` (line 170)

## Functions

- `canonical_profile_url(raw_url: str)` (line 180) — Canonical identity key of a LinkedIn profile. Returns an empty string for anything that is not a ``/in/<slug>`` profile URL: navigation links, company pages, feed links and malformed URLs are rejecte…
- `profile_identifier(profile_url: str)` (line 211) — The public identifier (slug) of a canonical profile URL.
- `normalize_text(text: str)` (line 227)
- `_is_action_label(text: str)` (line 231)
- `_is_snippet(text: str)` (line 235)
- `_is_mutual_block(text: str)` (line 242)
- `_is_valid_name(text: str)` (line 246)
- `_strip_degree(text: str)` (line 259)
- `_looks_like_location(text: str)` (line 265)
- `extract_company(headline: str, snippet: str='')` (line 276) — The employer, when the card states it explicitly. A *past* employer is never used: the card snippet ``Past: Recruiter at Wayfair`` says nothing about where the person works now.
- `_card_containers(soup)` (line 309)
- `_name_anchor(card)` (line 319) — The anchor that carries the card's own profile link. The card contains several profile links: the card's own profile, the profile of a *mutual connection* and the profile of another person shown in t…
- `_paragraphs(card)` (line 363) — The card's paragraphs as ``(text, kind)`` pairs, in document order. ``kind`` is one of ``name``, ``snippet``, ``mutual``, ``action`` or ``text``.
- `parse_card(card, *, query: str='', source: str='', source_url: str='')` (line 387) — Parse one result card. Returns ``(candidate, reason)``.
- `parse_search_results_html(html: str, *, query: str='', source: str='', source_url: str='')` (line 493) — Parse a people-search result page into candidates. Each profile URL is associated with **its own** card: a mutual connection never becomes the name of the result, and a card never contributes the tex…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `test_reference`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

