---
kind: source-module
source_path: apps/company_intel/sources/parsing.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: company_intel
language: python
extraction: exact
sha256: 8682039959195230030dd61c42a5160f6b2da72ef09febd8477595d5227391dc
---

# apps/company_intel/sources/parsing.py

> Parsing helpers for server-rendered Inertia/React pages. These pages carry a ``<div data-page='{...json...}'>`` attribute with the full Inertia page object. The JSON is the preferred extraction surface; the rendered DOM is the fallback. Neither depends on Tailwind class names except where unavoidable (the Waas directory cards carry no other hooks).

Generated structural note. Source file is authoritative: `apps/company_intel/sources/parsing.py` (sha256 `8682039959195230…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/company_intel/sources/parsing.py` |
| Subsystem | `company_intel` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3604 bytes |
| Source sha256 | `8682039959195230030dd61c42a5160f6b2da72ef09febd8477595d5227391dc` |

## Entry points

- `extract_data_page` (public_function, line 21)
- `soup` (public_function, line 38)
- `clean_text` (public_function, line 42)
- `collapse_ws` (public_function, line 52)
- `parse_int` (public_function, line 60)
- `parse_team_size_chip` (public_function, line 76)
- `split_dot_separated` (public_function, line 84)
- `classify_job_meta_segment` (public_function, line 103)

## Classes

- None.

## Functions

- `extract_data_page(raw_html: str)` (line 21) — Return the decoded Inertia ``data-page`` JSON, or None.
- `soup(raw_html: str)` (line 38)
- `clean_text(value: str | None)` (line 42)
- `collapse_ws(value: str | None)` (line 52) — Collapse all whitespace runs (newlines inside cells etc.).
- `parse_int(value: Any)` (line 60)
- `parse_team_size_chip(chip: str)` (line 76) — '20 people' -> 20 (best-effort; '1-10 people' takes the lower bound).
- `split_dot_separated(meta_text: str)` (line 84) — Split 'Jakarta, ID · Fulltime · 3+ Years' on the middle dot.
- `classify_job_meta_segment(segment: str)` (line 103) — Classify one dot-separated segment of a directory job row. Returns (kind, value) where kind is one of: ``location`` | ``employment_type`` | ``visa`` | ``experience`` | ``salary`` | ``equity`` | ``oth…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

