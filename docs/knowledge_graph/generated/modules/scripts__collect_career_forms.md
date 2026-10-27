---
kind: source-module
source_path: scripts/collect_career_forms.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 09860487af5696dac326fa7cebe9501c480ab72fd40df014cf3407d27746ad95
---

# scripts/collect_career_forms.py

Generated structural note. Source file is authoritative: `scripts/collect_career_forms.py` (sha256 `09860487af5696da…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/collect_career_forms.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 41404 bytes |
| Source sha256 | `09860487af5696dac326fa7cebe9501c480ab72fd40df014cf3407d27746ad95` |

## Entry points

- `now_iso` (public_function, line 76)
- `normalize_text` (public_function, line 82)
- `canonical_url` (public_function, line 100)
- `hostname` (public_function, line 113)
- `is_http_url` (public_function, line 125)
- `safe_filename` (public_function, line 143)
- `question_key` (public_function, line 163)
- `detect_ats` (public_function, line 223)
- `is_allowed_application_url` (public_function, line 249)
- `default_data` (public_function, line 298)
- `load_data` (public_function, line 321)
- `save_data` (public_function, line 375)
- `discover_himalayas_jobs` (public_function, line 442)
- `parse_greenhouse_job_url` (public_function, line 635)
- `collect_greenhouse` (public_function, line 708)
- `parse_ashby_job` (public_function, line 981)
- `collect_ashby` (public_function, line 1016)
- `parse_lever_job` (public_function, line 1053)
- `collect_lever` (public_function, line 1090)
- `get_element_label` (public_function, line 1127)
- `extract_browser_form` (public_function, line 1280)
- `browser_collect` (public_function, line 1471)
- `merge_question` (public_function, line 1576)
- `process_job` (public_function, line 1758)
- `main` (public_function, line 1984)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `now_iso()` (line 76)
- `normalize_text(value)` (line 82)
- `canonical_url(url: str)` (line 100)
- `hostname(url: str)` (line 113)
- `is_http_url(url: str)` (line 125)
- `safe_filename(value: str)` (line 143)
- `question_key(question: str)` (line 163)
- `detect_ats(url: str)` (line 223)
- `is_allowed_application_url(url: str)` (line 249) — Only accept URLs which appear to belong to a recognized career/application platform. This intentionally rejects arbitrary external websites returned by a job aggregator.
- `default_data()` (line 298)
- `load_data()` (line 321)
- `save_data(data: dict)` (line 375)
- `discover_himalayas_jobs(max_jobs: int)` (line 442) — Discover legitimate public jobs through Himalayas' public API. We do NOT crawl Himalayas HTML. We use the API's application link as the next-stage URL.
- `parse_greenhouse_job_url(url: str)` (line 635) — Supports URLs such as: https://job-boards.greenhouse.io/company/jobs/123 https://boards.greenhouse.io/company/jobs/123 Returns: board_token, job_id
- `collect_greenhouse(job: dict)` (line 708)
- `parse_ashby_job(url: str)` (line 981)
- `collect_ashby(job: dict)` (line 1016)
- `parse_lever_job(url: str)` (line 1053)
- `collect_lever(job: dict)` (line 1090)
- `get_element_label(page, element)` (line 1127)
- `extract_browser_form(page, job: dict)` (line 1280)
- `browser_collect(browser, job: dict)` (line 1471)
- `merge_question(data: dict, form: dict)` (line 1576)
- `process_job(browser, data: dict, job: dict)` (line 1758)
- `main()` (line 1984)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

