---
kind: source-module
source_path: apps/jobboards/boards/indeed.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: a9b77b11a4a650e96dfa802214344e870b6cf702fe554758ecefbe3742b4b43f
---

# apps/jobboards/boards/indeed.py

> Indeed board adapter — authorized, human-supervised BROWSER discovery. STATUS (verified 2026-10-17, see ``docs/indeed_integration.md``): Indeed's Terms of Service prohibit automated access, scraping and automated Indeed Apply without express written permission, and its ``robots.txt`` disallows ``/viewjob``, ``/rc/`` and ``/pagead/`` for all agents. No authorized job-seeker search API exists, so t…

Generated structural note. Source file is authoritative: `apps/jobboards/boards/indeed.py` (sha256 `a9b77b11a4a650e9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/boards/indeed.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 98491 bytes |
| Source sha256 | `a9b77b11a4a650e96dfa802214344e870b6cf702fe554758ecefbe3742b4b43f` |

## Entry points

- `IndeedAccessBlocked` (public_class, line 96)
- `IndeedSessionBlocked` (public_class, line 100)
- `IndeedBrowserClosed` (public_class, line 121)
- `indeed_authorized_browser_enabled` (public_function, line 130)
- `indeed_authorized_apply_enabled` (public_function, line 143)
- `assert_live_indeed_access_authorized` (public_function, line 160)
- `assert_indeed_apply_authorized` (public_function, line 172)
- `IndeedSession` (public_class, line 367) — via `dataclass(frozen=True)`
- `strip_legal_notice` (public_function, line 395)
- `classify_indeed_session` (public_function, line 409)
- `clean_text` (public_function, line 541)
- `job_id_from_href` (public_function, line 549)
- `job_id_from_data_jk` (public_function, line 559)
- `extract_job_id` (public_function, line 566)
- `canonical_job_url` (public_function, line 571)
- `normalize_job_url` (public_function, line 575)
- `strip_new_badge` (public_function, line 587)
- `build_search_url` (public_function, line 591)
- `is_challenge_text` (public_function, line 598)
- `is_expired_text` (public_function, line 603)
- `is_already_applied_text` (public_function, line 608)
- `is_success_text` (public_function, line 613)
- `is_external_application_url` (public_function, line 618)
- `detect_application_provider_safe` (public_function, line 631)
- `parse_search_html` (public_function, line 642)
- `card_dict_to_job` (public_function, line 719)
- `raw_job_id` (public_function, line 738)
- `extract_indeed_job_detail` (public_function, line 914)
- `enrich_job_card` (public_function, line 1092)
- `IndeedApplyFlow` (public_class, line 1206)
- `IndeedBoard` (public_class, line 1895) — via `register_board`
- `IndeedBoard` (registered, line 1895) — via `register_board`

## Classes

- `IndeedAccessBlocked` (line 96) — inherits RuntimeError — Raised when a live Indeed browser flow is attempted while disabled.
- `IndeedSessionBlocked` (line 100) — inherits RuntimeError — Raised when Indeed itself refuses the request. Distinct from :class:`IndeedAccessBlocked`: this exception means the *site* answered with a checkpoint / access denial / rate limit, not that the code-l…
  - methods: `__init__`
- `IndeedBrowserClosed` (line 121) — inherits RuntimeError — Raised when the browser page the board drives is closed mid-run. The browser is visible in the authorized browser mode, so the operator can close it. That is a state, not a failure: the source stops…
- `IndeedSession` (line 367) — Classification of one rendered Indeed page.
  - methods: `is_usable`, `requires_manual_login`, `is_checkpoint`, `is_access_denied`, `is_rate_limited`
- `IndeedApplyFlow` (line 1206) — Indeed application flow bound to the *active* application page. Page-ownership contract (Playwright): a ``Page`` is one tab. A click that opens a new tab/popup never retargets the original handle, so…
  - methods: `__init__`, `_result`, `_profile_value`, `_knowledge_lookup`, `_cover_letter`, `_page_text`, `_detect_state`, `_find_button_by_text`, `_find_apply_control`, `_context_pages`, `_click_and_capture`, `_iter_frames`, `_field_context_text`, `_value_for_field`, `_fill_visible_fields`, `_validation_errors`, `_final_submit_control`, `_progress_control`, `_request_human_input`, `run`
- `IndeedBoard` (line 1895) — inherits JobBoard — Indeed adapter: SERP discovery + SmartApply-aware apply flow.
  - methods: `record_route`, `route_trace`, `outcome_counters`, `_ensure_page`, `_login_markers_present`, `login`, `_job_id_from_href`, `_extract_cards`, `_parse_card`, `_build_search_url`, `_wait_for_results`, `_wait_for_operator`, `_title_is_restriction`, `_goto_search`, `_classify_page`, `_pace`, `_indeed_overrides`, `_pause_source`, `_detail_page`, `stream_jobs`, `_enrich`, `apply_to_job`

## Functions

- `indeed_authorized_browser_enabled()` (line 130) — Whether the operator has explicitly enabled authorized browser mode.
- `indeed_authorized_apply_enabled()` (line 143) — Whether automated Indeed Apply was explicitly opted into. Deliberately separate from the discovery switch: turning browser discovery on must never turn automated submission on.
- `assert_live_indeed_access_authorized()` (line 160) — Raise unless authorized browser mode is explicitly enabled. The guard remains fail-closed by default. Enabling it is an operator decision (``JOBAGENT_INDEED_AUTHORIZED_BROWSER=1``) and still does not…
- `assert_indeed_apply_authorized()` (line 172) — Raise unless BOTH the browser switch and the apply switch are on.
- `strip_legal_notice(text: str)` (line 395) — Remove Indeed's footer legal notice from a page body. The notice names reCAPTCHA on every page. Without removing it a normally rendered page matches the challenge markers and is reported as a checkpo…
- `classify_indeed_session(url: str='', text: str='', *, has_content: bool=False)` (line 409) — Classify a rendered Indeed page from observable evidence only. Pure function (no browser) so it is unit-testable. ``has_content`` is set by the caller when the page actually rendered the content the…
- `clean_text(text: str | None, limit: int=0)` (line 541) — Collapse whitespace; optionally truncate.
- `job_id_from_href(href: str)` (line 549) — Extract the Indeed ``jk`` id from any known href shape.
- `job_id_from_data_jk(data_jk: str | None)` (line 559)
- `extract_job_id(href: str='', data_jk: str | None=None)` (line 566) — Prefer the stable ``data-jk`` attribute, fall back to href.
- `canonical_job_url(job_id: str)` (line 571)
- `normalize_job_url(url: str, job_id: str='')` (line 575) — Return the canonical viewjob URL when the id is known. Tracking-laden ``/rc/clk`` and ``/pagead/clk`` hrefs are never persisted: they expire and carry per-impression tokens.
- `strip_new_badge(title: str)` (line 587)
- `build_search_url(keyword: str, location: str, page_number: int=1)` (line 591)
- `is_challenge_text(text: str, url: str='')` (line 598)
- `is_expired_text(text: str)` (line 603)
- `is_already_applied_text(text: str)` (line 608)
- `is_success_text(text: str)` (line 613)
- `is_external_application_url(url: str)` (line 618) — True when Apply left Indeed entirely (company site / ATS).
- `detect_application_provider_safe(url: str)` (line 631)
- `parse_search_html(html: str, keyword: str='')` (line 642) — Parse an Indeed SERP HTML document into raw job dicts. Pure function over ``indeed.html``-shaped markup. Used by the offline test suite and as the reference for the live DOM parser.
- `card_dict_to_job(entry: dict[str, str], keyword: str='')` (line 719) — Convert a raw parsed dict into the shared JobCard model.
- `raw_job_id(job: JobCard)` (line 738) — Strip the ``indeed:`` namespace prefix for URL building.
- `_first_visible_text(page: Any, selectors: tuple[str, ...])` (line 748) — Return the longest visible text across the given selectors.
- `_page_is_closed(page: Any)` (line 772) — Whether the page (or its context) is gone.
- `_is_closed_error(exc: Exception)` (line 782) — Whether an exception means the browser/page is gone.
- `_body_text(page: Any, limit: int=20000)` (line 788)
- `_jsonld_job_posting(page: Any)` (line 795) — Return the DOM-embedded ``JobPosting`` object, when present. Indeed renders a ``application/ld+json`` ``JobPosting`` block on the job page. It is read from the live DOM (never invented) and every fie…
- `_jsonld_location(posting: dict[str, Any])` (line 845)
- `_jsonld_salary(posting: dict[str, Any])` (line 865)
- `_strip_html(text: str)` (line 885) — Turn an HTML fragment (e.g. a JSON-LD description) into plain text.
- `_clean_description(text: str)` (line 906)
- `extract_indeed_job_detail(page: Any, *, expected_job_id: str='', expected_title: str='')` (line 914) — Extract the observed fields of one open Indeed job detail page. Returns a dict with: ``state`` — ``usable`` / ``identity_mismatch`` / ``not_found`` / ``checkpoint`` / ``access_denied`` / ``rate_limit…
- `enrich_job_card(page: Any, job: JobCard, *, restore_url: str | None=None, nav_timeout_ms: int=30000, route_recorder: Any=None)` (line 1092) — Open one Indeed listing, extract its detail, and merge what was seen. Enrichment is always optional-on-failure: a navigation problem, a challenge, an identity mismatch or a missing description leaves…

## Imports (first-party)

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`
- [[apps__external_applications__detector|apps/external_applications/detector.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `static_import`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `static_import`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `static_import`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `static_import`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`

## Related tests

- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `test_reference`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `test_reference`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `test_reference`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `test_reference`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`

## Configuration referenced

Environment variables:
- `JOBAGENT_INDEED_AUTHORIZED_APPLY`
- `JOBAGENT_INDEED_AUTHORIZED_BROWSER`

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

