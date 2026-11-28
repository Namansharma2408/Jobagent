---
kind: source-module
source_path: main.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: f5f7c9d3838ccf43a2c6aea59b3bac773b24524cc39f1d6ca712f31ab45d777b
---

# main.py

Generated structural note. Source file is authoritative: `main.py` (sha256 `f5f7c9d3838ccf43…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `main.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 121414 bytes |
| Source sha256 | `f5f7c9d3838ccf43a2c6aea59b3bac773b24524cc39f1d6ca712f31ab45d777b` |

## Entry points

- `parse_args` (public_function, line 66)
- `load_json` (public_function, line 524)
- `run_board` (public_function, line 651)
- `run_career_pages` (public_function, line 1317)
- `run_browser_profile_status` (public_function, line 1520)
- `run_browser_login` (public_function, line 1556)
- `reconcile_discovery_counts` (public_function, line 1582)
- `run_discovery_only` (public_function, line 1637)
- `run_outreach` (public_function, line 2057)
- `run_people_outreach` (public_function, line 2099)
- `run_people_outreach_command` (public_function, line 2287)
- `run_wellfound_dom_command` (public_function, line 2710)
- `print_wellfound_dom_summary` (public_function, line 2798)
- `run_auth` (public_function, line 2823)
- `main` (public_function, line 2866)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `parse_args()` (line 66)
- `_limit_reached(applied: int, cap: int | None)` (line 511) — cap of 0 (or None) means unlimited.
- `load_json(path: Path)` (line 524) — Load a JSON object from disk.
- `_resolve_auto_submit(args, search_config: dict)` (line 546) — Decide whether final submission is permitted. --dry-run always wins: it forces dry-run mode even when --auto-submit or search_config auto_submit request submission.
- `_drop_blocked_boards(board_names: list[str])` (line 564) — Remove boards whose live flow is not authorized (currently: indeed). Fail-closed by default. When the operator explicitly enables ``JOBAGENT_INDEED_AUTHORIZED_BROWSER``, Indeed is treated as a runnab…
- `_filter_stream_kwargs(board, kwargs: dict)` (line 590) — Pass only the stream_jobs params a board actually accepts. Boards evolve independently; without this, a LinkedIn-only parameter (e.g. experience_levels) crashes other boards with TypeError and kills…
- `_stream_board_jobs(board, kwargs: dict, board_name: str)` (line 618) — Stream a board's jobs over its configured location dimensions. LinkedIn's search adapter consumes the full matrix internally so its query scheduler can rotate across pairs. Legacy adapters accept a s…
- `run_board(board_name: str, ctx: BoardContext, search_config: dict, logger: AppliedJobsLogger, max_applications: int | None=None, target_confirmed: int | None=None, max_attempts: int | None=None, confirmed_count: int=0, attempted_count: int=0)` (line 651)
- `run_career_pages(ctx: BoardContext, search_config: dict, logger: AppliedJobsLogger, max_applications: int, career_urls: list[str] | None=None, only_url: str | None=None)` (line 1317)
- `run_browser_profile_status()` (line 1520) — Print the configured browser profile and whether it is launchable. Read-only: only the account marker metadata is read, never cookies or tokens.
- `run_browser_login()` (line 1556) — Open the configured shared browser profile for manual sign-in. This command never reads, types or stores a credential: the operator signs in inside the visible browser window. The profile is closed o…
- `reconcile_discovery_counts(board_counters: dict, *, discovered: int, recorded: int, duplicates: int, rejected_non_remote: int, dropped_by_cap: int)` (line 1582) — Check that a discovery run's card accounting adds up. Two identities must hold: ``cards_parsed`` ``= cards_duplicate_in_search + cards_rejected_remote + cards_below_min_salary + cards_accepted`` ``ca…
- `run_discovery_only(board_name: str, search_config: dict, *, profile: dict, headless: bool=False, enrich_details: bool=False, max_discoveries: int | None=None)` (line 1637) — Discover and persist jobs from one board WITHOUT applying. Discovery-only is structurally incapable of submitting an application: ``apply_to_job`` is never called and no queue claim is taken. Each jo…
- `run_outreach(page, profile: dict, search_config: dict)` (line 2057)
- `run_people_outreach(page, *, config=None, store=None)` (line 2099) — Run the isolated company People workflow.
- `run_people_outreach_command(*, headless: bool=False, dry_run: bool=False)` (line 2287) — Run People Outreach using the existing persistent LinkedIn session.
- `_people_queue_status(store: PeopleCandidateStore)` (line 2455) — Show queue status and outstanding counts.
- `_people_queue_list(store: PeopleCandidateStore, state_filter: str | None)` (line 2472) — List candidates filtered by queue state.
- `_people_gate_check(store: PeopleCandidateStore)` (line 2519) — Check whether a new exploration run is permitted.
- `_people_queue_resume(store: PeopleCandidateStore, *, batch_size: int=25, limit: int | None=None)` (line 2542) — Resume offline processing of already-persisted candidates. Drains ``classified``/``queued``/``failed`` rows in configurable batches toward ``in_review`` for human review, using only validated state-m…
- `_people_review(store: PeopleCandidateStore, state_filter: str | None)` (line 2586) — List outstanding candidates for manual review (read-only).
- `_people_manual_decision(store: PeopleCandidateStore, *, profile_url: str, action: str, reason: str | None)` (line 2623) — Apply one explicit manual resolve/skip decision.
- `_classify_linkedin_session_state(*, url_lower: str, signal_event: str='')` (line 2652) — Deterministic session classification; detection only, no bypass.
- `_log_linkedin_session_check(*, page, signal_event: str='', signal_matched: str='', reason: str='', auth_state: str='')` (line 2675) — Deterministic diagnostics for the startup session check. Never logs secrets.
- `run_wellfound_dom_command(args)` (line 2710) — Offline Wellfound DOM bulk run. Safe defaults: dry-run, no submit.
- `print_wellfound_dom_summary(mode: str, summary: dict, files_created: list[str] | None=None)` (line 2798) — Concise, single-screen run summary (stdout only).
- `run_auth(args)` (line 2823) — Standalone auth mode: log in / sign up on any URL using .env credentials and the MANDATORY Chrome profile.
- `main()` (line 2866)
- `_print_batch_report(target_confirmed: int, max_attempts: int | str, dry_run: bool, auto_submit: bool, logger: AppliedJobsLogger, search_config: dict, queue_tracker, resource_monitor, current_run_attempted: int=0, current_run_confirmed: int=0, current_run_discovered: int=0, current_run_statuses: dict | None=None)` (line 3499) — Print comprehensive batch execution report.

## Imports (first-party)

- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]] — evidence: `static_import`
- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__login|apps/browser/login.py]] — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `static_import`
- [[apps__core__resource_monitor|apps/core/resource_monitor.py]] — evidence: `static_import`
- [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]] — evidence: `static_import`
- [[apps__jobboards__boards__ats_board|apps/jobboards/boards/ats_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `static_import`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__jobboards__boards__naukri|apps/jobboards/boards/naukri.py]] — evidence: `static_import`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `static_import`
- [[apps__jobboards__daily_runner|apps/jobboards/daily_runner.py]] — evidence: `static_import`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `static_import`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__observability__code_stats|apps/observability/code_stats.py]] — evidence: `static_import`
- [[apps__outreach__linkedin_hr|apps/outreach/linkedin_hr.py]] — evidence: `static_import`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `static_import`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__pacing__daily_cap|apps/pacing/daily_cap.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `static_import`

## Dependents

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `static_import`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `static_import`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `static_import`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `static_import`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `static_import`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `static_import`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `static_import`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `test_reference`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `test_reference`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `test_reference`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `test_reference`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `test_reference`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `test_reference`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `test_reference`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `test_reference`

## Configuration referenced

Config/data paths:
- `config/career_pages.txt`
- `config/people_campaign.yaml`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

