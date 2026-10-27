---
kind: source-module
source_path: apps/wellfound_dom/normalizer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 4d007d7898f4f79ea50506d12e1e516df02af7f9f85fc48fefbf19a1226ec175
---

# apps/wellfound_dom/normalizer.py

> Normalization, scoring and eligibility helpers for Wellfound DOM listings.

Generated structural note. Source file is authoritative: `apps/wellfound_dom/normalizer.py` (sha256 `4d007d7898f4f79e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/normalizer.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5261 bytes |
| Source sha256 | `4d007d7898f4f79ea50506d12e1e516df02af7f9f85fc48fefbf19a1226ec175` |

## Entry points

- `clean_text` (public_function, line 29)
- `parse_salary` (public_function, line 33)
- `detect_employment_type` (public_function, line 52)
- `detect_workplace` (public_function, line 60)
- `extract_skills` (public_function, line 71)
- `score_listing` (public_function, line 80)
- `normalize_listing` (public_function, line 103)
- `is_eligible` (public_function, line 129)

## Classes

- None.

## Functions

- `clean_text(text: str, limit: int=20000)` (line 29)
- `parse_salary(salary_text: str)` (line 33) — Return a rough annualized USD number or None when unparseable.
- `detect_employment_type(text: str)` (line 52)
- `detect_workplace(text: str)` (line 60)
- `extract_skills(text: str)` (line 71)
- `_tokens(text: str)` (line 76)
- `score_listing(listing: RawListing | dict, keywords: list[str] | None=None, description: str='')` (line 80) — Keyword-overlap score in [0, 100]. Deterministic, no network.
- `normalize_listing(raw: RawListing | dict, keywords: list[str] | None=None, description: str='')` (line 103)
- `is_eligible(listing: dict, min_score: float=0.0, allow_partial_description: bool=True, min_description_chars: int=200)` (line 129) — Return (eligible, reason). Partial descriptions allowed by default.

## Imports (first-party)

- [[apps__wellfound_dom__dom_parser|apps/wellfound_dom/dom_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

