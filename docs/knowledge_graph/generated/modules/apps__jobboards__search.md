---
kind: source-module
source_path: apps/jobboards/search.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 0c45ff18d71976b74eb0b07cc76220d9643451ac415a27965af23ce45f1b8461
---

# apps/jobboards/search.py

Generated structural note. Source file is authoritative: `apps/jobboards/search.py` (sha256 `0c45ff18d71976b7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/search.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 76879 bytes |
| Source sha256 | `0c45ff18d71976b74eb0b07cc76220d9643451ac415a27965af23ce45f1b8461` |

## Entry points

- `JobCard` (public_class, line 126) — via `dataclass`
- `KeywordStats` (public_class, line 218) — via `dataclass`
- `KeywordScheduler` (public_class, line 240)
- `build_search_url` (public_function, line 426)
- `parse_salary` (public_function, line 541)
- `extract_posted_text` (public_function, line 688)
- `extract_applicants_text` (public_function, line 704)
- `header_meta_from_detail` (public_function, line 716)
- `extract_job_detail` (public_function, line 1351)
- `enrich_job_card` (public_function, line 1499)
- `QueryTelemetry` (public_class, line 2078) — via `dataclass`
- `stream_jobs` (public_function, line 2218)

## Classes

- `JobCard` (line 126)
- `KeywordStats` (line 218) — Statistics for a search keyword.
  - methods: `unique_job_ratio`, `time_since_last_used`
- `KeywordScheduler` (line 240) — Scheduler for search keyword selection. Selects keywords based on: - Avoiding immediate repetition - Preferring keywords not recently used - Preferring keywords with high unique job yield - Penalizin…
  - methods: `__init__`, `record_keyword_result`, `select_next_keyword`, `save`, `load`
- `QueryTelemetry` (line 2078)

## Functions

- `_salary_to_bucket(min_salary: float)` (line 405) — Convert min_salary (annual INR) to LinkedIn salary bucket.
- `_experience_levels_to_codes(levels: list[str])` (line 416) — Convert experience level names to LinkedIn codes.
- `build_search_url(keyword: str, location: str, job_types: list[str], easy_apply_only: bool, min_salary: float=0, experience_levels: list[str] | None=None, date_posted: str | None=None, workplace_types: list[str] | None=None, industries: list[str] | None=None, start: int=0, remote_only: bool=True)` (line 426)
- `parse_salary(text: str)` (line 541)
- `_job_id_from_href(href: str)` (line 621)
- `_direct_job_url(job_id: str)` (line 673)
- `extract_posted_text(text: str)` (line 688) — Return the first posting-age phrase in card text, or "". Handles "Posted 2 days ago" and the doubled "2 days ago" tail the current DOM appends. Missing information stays "" — never invented.
- `extract_applicants_text(text: str)` (line 704) — Return an applicant-count phrase from detail text, or "".
- `header_meta_from_detail(body_text: str, job_title_hint: str)` (line 716) — Recover company/location from the detail-page header block. Verified live detail layout (Oct 2026, f_AL search): the visible body leads with chrome, then the job header as separate lines — company li…
- `_extract_description_by_heading(page: Page)` (line 768) — Structure fallback for fully-obfuscated detail DOM. Verified live (Oct/Nov 2026): the detail body is an H2 reading "About the job" whose ancestor container carries the description text; every class o…
- `_clean_description(text: str)` (line 814) — Collapse presentation whitespace out of a description blob.
- `_clean_title(text: str)` (line 841)
- `_split_doubled_card_text(text: str)` (line 874) — Split search-card text "Title Title Company • Location meta". LinkedIn renders the title twice (second copy sometimes truncated), then company/location/meta glued with " • ". Returns (title, company)…
- `_parse_search_link(link: dict[str, str], keyword: str)` (line 927)
- `_clean_company(text: str)` (line 1023)
- `_card_to_job(card: dict[str, str], keyword: str)` (line 1045) — Convert one raw job-card dict into a JobCard. Expected keys: job_id, title, company, location, href, footer. Pure function — unit-testable without a browser.
- `_parse_component_card(job_id: str, text: str)` (line 1115) — Parse a search-results card's innerText into the raw card dict. Live shape: "Selected, Full Stack Developer (Verified job) Full Stack Developer Deloitte Bengaluru (Hybrid) …".
- `_extract_component_cards(page: Page)` (line 1141)
- `_extract_job_cards(page: Page)` (line 1165) — Extract structured job cards from the two-pane search list. Each card carries its own title/company/location, which the old bare-link extractor could not provide.
- `_extract_job_links(page: Page)` (line 1252)
- `_best_link_per_job(links: list[dict[str, str]])` (line 1325) — Keep one link per job id: the real title link, in first-seen order.
- `extract_job_detail(page: Page, *, nav_timeout_ms: int=20000, rate_limiter: SourceRateLimiter | None=None, job_title_hint: str='')` (line 1351) — Extract description/posted/applicants/company/location from an open job-detail view. The caller is responsible for navigation and returning to the search list. Every extraction step is individually g…
- `enrich_job_card(page: Page, job: JobCard, *, nav_timeout_ms: int=20000, restore_url: str | None=None, rate_limiter: SourceRateLimiter | None=None)` (line 1499) — Open a job's detail URL, extract its description, and return to the caller-supplied ``restore_url`` (or the job's own URL on failure) so the search session survives enrichment. -- Enrichment is ALWAY…
- `_is_linkedin_jobs_page(page: Page)` (line 1602)
- `_page_has_job_links(page: Page)` (line 1623)
- `_goto_search(page: Page, url: str, *, timeout_ms: int=30000, settle_ms: int=1500, rate_limiter: SourceRateLimiter | None=None)` (line 1641) — Navigate to a LinkedIn search page. Important: We do not treat DOMContentLoaded as proof that the search results are ready. LinkedIn renders job cards dynamically. Success criteria: navigation commit…
- `_results_count(page: Page)` (line 1783) — Number of rendered results: job cards preferred, links fallback.
- `_wait_for_search_results(page: Page, *, timeout_ms: int=12000)` (line 1805) — Wait until LinkedIn has rendered the search results. We wait for job-card containers first (the two-pane list) and fall back to direct job links (/jobs/view/<id> or ?currentJobId=<id>; detail pane /…
- `_restore_search_page(page: Page, search_url: str, page_number: int, rate_limiter: SourceRateLimiter | None=None)` (line 1902) — Restore the search page after processing a job. We use the same robust navigation path as initial search.
- `_find_results_scroll_container(page: Page)` (line 1959) — Locate the inner scrollable job-list container. LinkedIn's two-pane search scrolls an inner div (overflow-y: auto), NOT the main viewport — page-level mouse.wheel() alone rarely triggers lazy-loading…
- `_scroll_results_once(page: Page, *, pixels: int=1800)` (line 1999) — Scroll the results container once and verify movement. Returns {"scrolled": bool, "scroll_top": int|None, "scroll_height": int|None}.
- `_collect_ids(page: Page)` (line 2043) — All job ids currently rendered (cards + bare links).
- `_log_telemetry(tel: QueryTelemetry)` (line 2090)
- `_company_key(company: str)` (line 2111) — Normalised company identity for diversity tracking.
- `_accept_candidate(job: JobCard, *, min_salary: float, remote_only: bool, max_jobs_per_company: int | None, company_counts: dict[str, int], seen: set[str], tel: QueryTelemetry)` (line 2118) — Apply dedup / salary / remote / company-cap filters.
- `_collect_candidates(page: Page, keyword: str)` (line 2183) — Extract every candidate JobCard currently rendered. Job-card containers first (title/company/location), then bare job links (/jobs/view/<id> or ?currentJobId=<id>) as a fallback for ids the cards mis…
- `stream_jobs(page: Page, keywords: list[str], location: str, job_types: list[str], min_salary: float, easy_apply_only: bool=True, max_pages_per_keyword: int=1, remote_only: bool=True, experience_levels: list[str] | None=None, date_posted: str | None=None, workplace_types: list[str] | None=None, industries: list[str] | None=None, max_jobs_per_company: int | None=None, max_jobs_to_discover: int | None=None, keyword_scheduler: 'KeywordScheduler | None'=None, locations: list[str] | None=None, max_search_combinations_per_run: int | None=40, rate_limiter: SourceRateLimiter | None=None, enrich_details: bool=False)` (line 2218)

## Imports (first-party)

- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__observability__code_stats|apps/observability/code_stats.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__jobboards__boards__ats|apps/jobboards/boards/ats.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__naukri|apps/jobboards/boards/naukri.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__page_monitor|apps/jobboards/page_monitor.py]] — evidence: `static_import`
- [[dryrun_job|dryrun_job.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[scripts__collect_form_data|scripts/collect_form_data.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `static_import`
- [[tests__test_enrich_contract|tests/test_enrich_contract.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `static_import`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `static_import`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `test_reference`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `test_reference`
- [[tests__test_enrich_contract|tests/test_enrich_contract.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `test_reference`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `test_reference`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `data/keyword_scheduler.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

