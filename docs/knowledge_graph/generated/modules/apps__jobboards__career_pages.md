---
kind: source-module
source_path: apps/jobboards/career_pages.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 8b076abbf63634c67250ccfa1057da502427c5eda06619937e4882689bab5899
---

# apps/jobboards/career_pages.py

Generated structural note. Source file is authoritative: `apps/jobboards/career_pages.py` (sha256 `8b076abbf63634c6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/career_pages.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 43980 bytes |
| Source sha256 | `8b076abbf63634c67250ccfa1057da502427c5eda06619937e4882689bab5899` |

## Entry points

- `parse_labeled_pages` (public_function, line 118)
- `CareerPageAgent` (public_class, line 201)

## Classes

- `CareerPageAgent` (line 201) — Direct applications on company career sites. Supports Greenhouse, Lever, Ashby and Workday job boards, plus a generic keyword-driven fallback.
  - methods: `__init__`, `load_pages`, `load_pages_with_labels`, `detect_platform`, `stream_jobs`, `extract_jobs_for_url`, `_collect_entries`, `_entries_greenhouse`, `_entries_lever`, `_entries_ashby`, `_entries_workday`, `_entries_generic`, `_links_to_entries`, `apply_to_job`, `_apply_greenhouse`, `_apply_lever`, `_apply_ashby`, `_apply_generic`, `_fill_named_fields`, `_fill_by_id_keywords`, `_fill_labelled_fields`, `_attach_resume`, `_submit_form`, `_check_confirmation`, `run`

## Functions

- `_absolute_url(href: str, base_url: str)` (line 43)
- `_clean_text(text: str)` (line 64)
- `_subdomain_company(url: str, marker: str)` (line 83) — Extract a company identifier from a career-board URL. Prefers the first meaningful path segment, e.g. https://boards.greenhouse.io/acme -> "acme"; falls back to the tenant subdomain for sites without…
- `parse_labeled_pages(path: Path)` (line 118) — Parse career_pages.txt into (url, company_label) pairs. A comment line directly above a URL acts as its label; any parenthetical platform note is stripped: "# Airbnb (greenhouse)" -> "Airbnb".
- `_goto(page: Page, url: str, *, timeout_ms: int=30000, settle_ms: int=1500)` (line 158) — Tolerant navigation shared across career sites.

## Imports (first-party)

- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__jobboards__page_monitor|apps/jobboards/page_monitor.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__health_check_career_pages|scripts/health_check_career_pages.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `static_import`

## Related tests

- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/career_pages.txt`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

