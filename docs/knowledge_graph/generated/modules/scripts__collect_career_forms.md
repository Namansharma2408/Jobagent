---
kind: source-module
source_path: scripts/collect_career_forms.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 577f4136190f630b3abd91ab2828a50fb8deaaaa7b5968a9a451e21bed9604bb
---

# scripts/collect_career_forms.py

Generated structural note. Source file is authoritative: `scripts/collect_career_forms.py` (sha256 `577f4136190f630b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/collect_career_forms.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 41145 bytes |
| Source sha256 | `577f4136190f630b3abd91ab2828a50fb8deaaaa7b5968a9a451e21bed9604bb` |

## Entry points

- `now_iso` (public_function, line 74)
- `normalize_text` (public_function, line 80)
- `canonical_url` (public_function, line 98)
- `hostname` (public_function, line 111)
- `is_http_url` (public_function, line 123)
- `safe_filename` (public_function, line 141)
- `question_key` (public_function, line 161)
- `detect_ats` (public_function, line 221)
- `is_allowed_application_url` (public_function, line 247)
- `default_data` (public_function, line 296)
- `load_data` (public_function, line 319)
- `save_data` (public_function, line 373)
- `discover_himalayas_jobs` (public_function, line 440)
- `parse_greenhouse_job_url` (public_function, line 633)
- `collect_greenhouse` (public_function, line 706)
- `parse_ashby_job` (public_function, line 979)
- `collect_ashby` (public_function, line 1014)
- `parse_lever_job` (public_function, line 1051)
- `collect_lever` (public_function, line 1088)
- `get_element_label` (public_function, line 1125)
- `extract_browser_form` (public_function, line 1278)
- `browser_collect` (public_function, line 1469)
- `merge_question` (public_function, line 1574)
- `process_job` (public_function, line 1756)
- `main` (public_function, line 1982)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `now_iso()` (line 74)
- `normalize_text(value)` (line 80)
- `canonical_url(url: str)` (line 98)
- `hostname(url: str)` (line 111)
- `is_http_url(url: str)` (line 123)
- `safe_filename(value: str)` (line 141)
- `question_key(question: str)` (line 161)
- `detect_ats(url: str)` (line 221)
- `is_allowed_application_url(url: str)` (line 247) — Only accept URLs which appear to belong to a recognized career/application platform. This intentionally rejects arbitrary external websites returned by a job aggregator.
- `default_data()` (line 296)
- `load_data()` (line 319)
- `save_data(data: dict)` (line 373)
- `discover_himalayas_jobs(max_jobs: int)` (line 440) — Discover legitimate public jobs through Himalayas' public API. We do NOT crawl Himalayas HTML. We use the API's application link as the next-stage URL.
- `parse_greenhouse_job_url(url: str)` (line 633) — Supports URLs such as: https://job-boards.greenhouse.io/company/jobs/123 https://boards.greenhouse.io/company/jobs/123 Returns: board_token, job_id
- `collect_greenhouse(job: dict)` (line 706)
- `parse_ashby_job(url: str)` (line 979)
- `collect_ashby(job: dict)` (line 1014)
- `parse_lever_job(url: str)` (line 1051)
- `collect_lever(job: dict)` (line 1088)
- `get_element_label(page, element)` (line 1125)
- `extract_browser_form(page, job: dict)` (line 1278)
- `browser_collect(browser, job: dict)` (line 1469)
- `merge_question(data: dict, form: dict)` (line 1574)
- `process_job(browser, data: dict, job: dict)` (line 1756)
- `main()` (line 1982)

## Imports (first-party)

- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`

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

