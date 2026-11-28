---
kind: generated-index
generated: true
status: indexed
evidence_type: static_analysis
scope: source-tests
---

# Test index

Test files and the first-party modules they import. The import link is the strongest available static signal; it does not prove the test exercises every symbol in the module.

Indexed test files: **137**

## [[tests__browser__test_identity|tests/browser/test_identity.py]]

Imports under test:
- apps/browser/__init__.py — evidence: `test_reference`
- [[apps__browser__identity|apps/browser/identity.py]] — evidence: `test_reference`
- [[apps__browser__profile_policy|apps/browser/profile_policy.py]] — evidence: `test_reference`

Test functions: 7

## [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]]

Imports under test:
- apps/browser/__init__.py — evidence: `test_reference`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `test_reference`
- [[apps__browser__profile_policy|apps/browser/profile_policy.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]]

Imports under test:
- apps/browser/__init__.py — evidence: `test_reference`
- [[apps__browser__profile_policy|apps/browser/profile_policy.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__browser__test_single_launch_point|tests/browser/test_single_launch_point.py]]

No first-party imports detected (dynamic or fixture-driven test).

Test functions: 1

## [[tests__test_application_dry_run|tests/test_application_dry_run.py]]

> Application dry-run: claim, scan, fill, validate — never submit.

Imports under test:
- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `test_reference`
- [[apps__applications__providers__base|apps/applications/providers/base.py]] — evidence: `test_reference`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `test_reference`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `test_reference`
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_application_exploration|tests/test_application_exploration.py]]

> Fixture tests for the application exploration runner (no live websites).

Imports under test:
- apps/applications/exploration/__init__.py — evidence: `test_reference`
- [[apps__applications__exploration__artifacts|apps/applications/exploration/artifacts.py]] — evidence: `test_reference`
- [[apps__applications__exploration__failures|apps/applications/exploration/failures.py]] — evidence: `test_reference`
- [[apps__applications__exploration__iframe_scan|apps/applications/exploration/iframe_scan.py]] — evidence: `test_reference`
- [[apps__applications__exploration__recon|apps/applications/exploration/recon.py]] — evidence: `test_reference`
- [[apps__applications__exploration__redact|apps/applications/exploration/redact.py]] — evidence: `test_reference`
- [[apps__applications__exploration__reveal|apps/applications/exploration/reveal.py]] — evidence: `test_reference`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `test_reference`
- [[apps__applications__exploration__schema|apps/applications/exploration/schema.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_application_hardening|tests/test_application_hardening.py]]

> Production-hardening regression suite (30-flow exploration follow-up). Real headless Chromium with inline fixture pages — no external sites, no submissions. Co…

Imports under test:
- apps/applications/exploration/__init__.py — evidence: `test_reference`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `test_reference`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `test_reference`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `test_reference`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `test_reference`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `test_reference`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `test_reference`
- [[apps__knowledge__resolution__answer_cache|apps/knowledge/resolution/answer_cache.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 45

## [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]]

Imports under test:
- [[apps__application_intelligence__context__jd_extractor|apps/application_intelligence/context/jd_extractor.py]] — evidence: `test_reference`
- [[apps__candidate_intelligence__answering__orchestrator|apps/candidate_intelligence/answering/orchestrator.py]] — evidence: `test_reference`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `test_reference`

Test functions: 3

## [[tests__test_application_matrix|tests/test_application_matrix.py]]

> Phase-2 application-engine test matrix. Detection ......... agent routing per application method (fakes) Form complexity ... scanner breakdown across control k…

Imports under test:
- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `test_reference`
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__applications__application_method|apps/applications/application_method.py]] — evidence: `test_reference`
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `test_reference`
- [[apps__browser__state|apps/browser/state.py]] — evidence: `test_reference`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `test_reference`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_application_worker|tests/test_application_worker.py]]

Imports under test:
- [[apps__applications__providers__fake|apps/applications/providers/fake.py]] — evidence: `test_reference`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `test_reference`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `test_reference`
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]]

> Regression tests: the test suite must never touch the operator's real approval ledger. ``data/review_approvals.jsonl`` authorises real submissions. The e2e sui…

Imports under test:
- apps/applications/__init__.py — evidence: `test_reference`
- [[apps__applications__providers__fake|apps/applications/providers/fake.py]] — evidence: `test_reference`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `test_reference`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `test_reference`
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]]

> archive_old_applications: report by default, archive only with --apply.

No first-party imports detected (dynamic or fixture-driven test).

Test functions: 4

## [[tests__test_ats_ashby|tests/test_ats_ashby.py]]

> Ashby provider tests (mocked HTTP, no network).

Imports under test:
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `test_reference`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`

Test functions: 20

## [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]]

> Greenhouse provider tests (mocked HTTP, no network).

Imports under test:
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `test_reference`
- [[apps__discovery__ats__http|apps/discovery/ats/http.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`

Test functions: 20

## [[tests__test_ats_indeed|tests/test_ats_indeed.py]]

> Indeed discovery-provider contract tests: fail closed, zero network. The provider is a deliberate boundary, not a transport (see ``docs/indeed_integration.md``…

Imports under test:
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_ats_lever|tests/test_ats_lever.py]]

> Lever provider tests (mocked HTTP, no network).

Imports under test:
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`

Test functions: 18

## [[tests__test_ats_registry|tests/test_ats_registry.py]]

> ATS registry tests: factory lookup without if/elif chains.

Imports under test:
- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `test_reference`
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `test_reference`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `test_reference`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_ats_worker|tests/test_ats_worker.py]]

> ATS worker integration tests (SQLite persistence, dedup, states).

Imports under test:
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `test_reference`
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_board_adapters|tests/test_board_adapters.py]]

> Tests for glassdoor/indeed/wellfound board adapters (no network).

Imports under test:
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]]

> Per-board configuration overrides. A board may need different values from the shared ones. Indeed, for example, needs a human-scale cadence and a single page p…

Imports under test:
- [[apps__configs__models|apps/configs/models.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`

Test functions: 2

## [[tests__test_boards_registry|tests/test_boards_registry.py]]

> Tests for core/boards/base.py: registry, context, results, stop().

Imports under test:
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_browser_manager|tests/test_browser_manager.py]]

Imports under test:
- apps/browser/__init__.py — evidence: `test_reference`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `test_reference`
- [[apps__core__config|apps/core/config.py]] — evidence: `test_reference`

Test functions: 2

## [[tests__test_career_pages|tests/test_career_pages.py]]

> Tests for core/career_pages.py CareerPageAgent.

Imports under test:
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__career_pages|apps/jobboards/career_pages.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 7

## [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]]

> Admin API + dashboard smoke tests for company intelligence.

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `test_reference`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]]

> Regression tests for the async/sync execution boundary in company_intel. Background: Playwright's *sync* façade marks its own thread with a running event loop…

Imports under test:
- apps/company_intel/__init__.py — evidence: `test_reference`
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 19

## [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]]

> Persistence + orchestration tests for Waas company discovery. Uses the real test database (pytest-django) and sanitized fixtures. No network, no browser.

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]]

> Enrichment tests: website/careers/ATS detection (mocked HTTP, no network).

Imports under test:
- [[apps__company_intel__enrichment|apps/company_intel/enrichment.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]]

> Canonical opportunity ingest tests (Waas → DiscoveredJob + opportunity).

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 11

## [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]]

> Targeting orchestrator tests (offline; enrichment mocked).

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `test_reference`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_company_intel_people|tests/test_company_intel_people.py]]

> People intelligence tests (offline; synthetic candidates + Waas fixtures).

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__people|apps/company_intel/people.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`

Test functions: 7

## [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]]

> Qualification scoring tests (no network; controlled opportunities).

Imports under test:
- apps/company_intel/__init__.py — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__opportunities|apps/company_intel/opportunities.py]] — evidence: `test_reference`
- [[apps__company_intel__qualification|apps/company_intel/qualification.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]]

> Parser/adapter tests for the Work at a Startup (YC) source. Fixtures are sanitized derivatives of real captures (see tests/fixtures/company_intel/). No network…

Imports under test:
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`

Test functions: 16

## [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]]

> Tests for WaaS interactive browser authentication flow. These tests cover the authentication states, interactive login flow, session health outcomes, and integ…

Imports under test:
- [[apps__company_intel__discovery|apps/company_intel/discovery.py]] — evidence: `test_reference`
- apps/company_intel/management/commands/__init__.py — evidence: `test_reference`
- [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]] — evidence: `test_reference`
- [[apps__company_intel__models|apps/company_intel/models.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__init|apps/company_intel/sources/__init__.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__base|apps/company_intel/sources/base.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__waas_algolia|apps/company_intel/sources/waas_algolia.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]] — evidence: `test_reference`
- [[apps__company_intel__sources__workatastartup|apps/company_intel/sources/workatastartup.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_config_validation|tests/test_config_validation.py]]

> Focused tests for strict environment parsing in apps.core.config.

Imports under test:
- [[apps__core__config|apps/core/config.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_daily_cap|tests/test_daily_cap.py]]

> Self-adjusting daily submission cap.

Imports under test:
- [[apps__pacing__daily_cap|apps/pacing/daily_cap.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_database_graph|tests/test_database_graph.py]]

> Foundation tests: models, repositories, FTS5, config. All tests run against an in-memory SQLite database — the production data/jobagent.db is never touched.

Imports under test:
- apps/core/__init__.py — evidence: `test_reference`
- [[apps__core__config|apps/core/config.py]] — evidence: `test_reference`
- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_dialog_guard|tests/test_dialog_guard.py]]

Imports under test:
- apps/browser/__init__.py — evidence: `test_reference`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `test_reference`

Test functions: 2

## [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]]

> Bounded concurrent fetch, error classification, notification sinks.

Imports under test:
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__errors|apps/pacing/errors.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]]

> Deduplication: source-level identity + conservative cross-source links.

Imports under test:
- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `test_reference`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_discovery_engine|tests/test_discovery_engine.py]]

> Discovery-engine tests: search, multi-source, isolation, health, caps.

Imports under test:
- [[apps__discovery__ats__ashby|apps/discovery/ats/ashby.py]] — evidence: `test_reference`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__greenhouse|apps/discovery/ats/greenhouse.py]] — evidence: `test_reference`
- [[apps__discovery__ats__lever|apps/discovery/ats/lever.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `test_reference`
- [[apps__discovery__sources__capabilities|apps/discovery/sources/capabilities.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 15

## [[tests__test_discovery_identity|tests/test_discovery_identity.py]]

Imports under test:
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_discovery_parser|tests/test_discovery_parser.py]]

> Result-card parsing: names, headlines, URLs, locations and duplicates.

Imports under test:
- [[apps__outreach__discovery__parser|apps/outreach/discovery/parser.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]]

> Persistence correctness: dry-run purity, transactions, metric invariants.

Imports under test:
- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `test_reference`
- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `test_reference`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`

Test functions: 4

## [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]]

Imports under test:
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__planner|apps/discovery/planner.py]] — evidence: `test_reference`
- [[apps__discovery__providers__base|apps/discovery/providers/base.py]] — evidence: `test_reference`
- [[apps__discovery__providers__fake|apps/discovery/providers/fake.py]] — evidence: `test_reference`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 3

## [[tests__test_discovery_queue|tests/test_discovery_queue.py]]

> Durable queue: targeted claims, leases, recovery, backpressure, staleness.

Imports under test:
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `test_reference`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_discovery_roles|tests/test_discovery_roles.py]]

> Role classification: Priority A/B/C, the exclusions and the guards.

Imports under test:
- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `test_reference`

Test functions: 15

## [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]]

> The deterministic score and its explanation.

Imports under test:
- [[apps__outreach__discovery__roles|apps/outreach/discovery/roles.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__scoring|apps/outreach/discovery/scoring.py]] — evidence: `test_reference`

Test functions: 15

## [[tests__test_discovery_state|tests/test_discovery_state.py]]

> State-transition safety: monotonic discovery, no demotion, no clobbering.

Imports under test:
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `test_reference`
- [[apps__discovery__filtering|apps/discovery/filtering.py]] — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__discovery__scoring|apps/discovery/scoring.py]] — evidence: `test_reference`
- [[apps__discovery__sources__engine|apps/discovery/sources/engine.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_discovery_worker|tests/test_discovery_worker.py]]

> The resumable discovery worker: persistence, retries and stops.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__config|apps/outreach/discovery/config.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__errors|apps/outreach/discovery/errors.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__parser|apps/outreach/discovery/parser.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__sources|apps/outreach/discovery/sources.py]] — evidence: `test_reference`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `test_reference`

Test functions: 23

## [[tests__test_django_models|tests/test_django_models.py]]

> Django ORM parity tests. These verify that the Django models in ``apps.*`` behave like the legacy SQLAlchemy layer they replace: same tables, working CRUD, ide…

Imports under test:
- [[apps__applications__models|apps/applications/models.py]] — evidence: `test_reference`
- [[apps__graph__models|apps/graph/models.py]] — evidence: `test_reference`
- [[apps__observability__models|apps/observability/models.py]] — evidence: `test_reference`
- [[apps__questions__models|apps/questions/models.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_enrich_contract|tests/test_enrich_contract.py]]

> Contract tests for enrich_job_card (offline, no browser). Mock boundary: only the module's own navigation and detail-extraction seams (``_goto_search`` / ``ext…

Imports under test:
- apps/jobboards/__init__.py — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_external_applications|tests/test_external_applications.py]]

> Tests for the external application / Google Forms middleware.

Imports under test:
- [[apps__external_applications__detector|apps/external_applications/detector.py]] — evidence: `test_reference`
- apps/external_applications/google_forms/__init__.py — evidence: `test_reference`
- [[apps__external_applications__google_forms__submitter|apps/external_applications/google_forms/submitter.py]] — evidence: `test_reference`
- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `test_reference`
- [[apps__external_applications__models|apps/external_applications/models.py]] — evidence: `test_reference`
- [[apps__external_applications__queue|apps/external_applications/queue.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_failure_injection|tests/test_failure_injection.py]]

> Failure injection tests for reliability verification. Tests controlled injection of: - browser disconnect - navigation timeout - page closed - context closed -…

Imports under test:
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `test_reference`
- [[apps__core__failure|apps/core/failure.py]] — evidence: `test_reference`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 1

## [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]]

> Regression tests for form engine fixes: 1. _StageContext.record_field() argument mismatch fix 2. snapshot=None handling in pattern learning

Imports under test:
- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `test_reference`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `test_reference`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `test_reference`
- [[apps__applications__patterns__matcher|apps/applications/patterns/matcher.py]] — evidence: `test_reference`
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `test_reference`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `test_reference`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `test_reference`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_form_readiness|tests/test_form_readiness.py]]

> Regression tests for _verify_application_form_loaded method. Ensures the Easy Apply form readiness check exists, is callable, and correctly handles various dia…

Imports under test:
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__browser__state|apps/browser/state.py]] — evidence: `test_reference`

Test functions: 2

## [[tests__test_graph_migration|tests/test_graph_migration.py]]

> Idempotency tests for scripts/migrate_knowledge_to_graph.py.

Imports under test:
- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_health_transitions|tests/test_health_transitions.py]]

> Health state transition tests. Test: - HEALTHY -> DEGRADED -> HEALTHY - HEALTHY -> UNHEALTHY -> STOPPED

Imports under test:
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__core__failure|apps/core/failure.py]] — evidence: `test_reference`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `test_reference`

Test functions: 1

## [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]]

> Authorized-browser Indeed discovery: guards, parsing, enrichment, DB. Scope of this file (offline, no network, no browser): * the two independent authorization…

Imports under test:
- [[apps__discovery__ats__indeed|apps/discovery/ats/indeed.py]] — evidence: `test_reference`
- [[apps__discovery__ats__types|apps/discovery/ats/types.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `test_reference`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]]

> Exactly reconcilable card accounting for the Indeed board. Before the outcome counters existed, two of the board's card outcomes were silent (the within-search…

Imports under test:
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 11

## [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]]

> Indeed discovery-only persistence chain (offline, real DB, no browser). Chain under test: 1. Parse the REAL ``indeed.html`` SERP fixture with the production pa…

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 4

## [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]]

Imports under test:
- [[apps__applications__scoring__indeed_eligibility|apps/applications/scoring/indeed_eligibility.py]] — evidence: `test_reference`

Test functions: 4

## [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]]

> Unit tests for the Indeed application exploration and its safety guard. Scope of this file (offline, no browser, no network): * the **no-submission guard** — t…

Imports under test:
- apps/applications/exploration/__init__.py — evidence: `test_reference`
- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `test_reference`
- [[apps__applications__exploration__indeed_report|apps/applications/exploration/indeed_report.py]] — evidence: `test_reference`
- [[apps__applications__exploration__safety|apps/applications/exploration/safety.py]] — evidence: `test_reference`
- apps/applications/management/commands/__init__.py — evidence: `test_reference`
- [[apps__applications__management__commands__explore_indeed_applications|apps/applications/management/commands/explore_indeed_applications.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_indeed_filters|tests/test_indeed_filters.py]]

Imports under test:
- [[apps__jobboards__boards__indeed_filters|apps/jobboards/boards/indeed_filters.py]] — evidence: `test_reference`

Test functions: 4

## [[tests__test_indeed_integration|tests/test_indeed_integration.py]]

> Indeed board tests: authorization contract + offline parsing. Live browser flows are guarded. Discovery is available only when the operator explicitly enables…

Imports under test:
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 16

## [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]]

> Tests for Indeed application-surface observation and classification. The committed fixture contains sanitized, read-only listing observations. These tests veri…

Imports under test:
- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `test_reference`

Test functions: 31

## [[tests__test_integration_flow|tests/test_integration_flow.py]]

> Integration tests around main.run_board with a temporarily registered fake board, plus registry-shape checks via main import.

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__glassdoor|apps/jobboards/boards/glassdoor.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_job_policy|tests/test_job_policy.py]]

> Job selection policy: level, years, geography, language, terms, fit.

Imports under test:
- apps/applications/__init__.py — evidence: `test_reference`
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__applications__job_policy|apps/applications/job_policy.py]] — evidence: `test_reference`

Test functions: 20

## [[tests__test_job_queue|tests/test_job_queue.py]]

Imports under test:
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]]

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `test_reference`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]]

> Regression tests for the JobAgent knowledge-graph indexer. These tests cover graph *integrity* (discovery, edges, links, freshness, determinism, exclusions, sa…

Imports under test:
- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 45

## [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]]

> Acquisition pipeline: persistence, budgets, resume, eligibility. The provider is stubbed (a deterministic adapter) or mocked at the HTTP boundary. A stub prove…

Imports under test:
- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `test_reference`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `test_reference`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`

Test functions: 30

## [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]]

> CLI behaviour of the leadgen management commands.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[manage|manage.py]] — evidence: `test_reference`

Test functions: 29

## [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]]

> Company size eligibility, band boundaries and industry fit.

Imports under test:
- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_leadgen_dedup|tests/test_leadgen_dedup.py]]

> Deduplication: hierarchy, fuzzy matching and the identical-name case.

Imports under test:
- [[apps__leadgen__dedup|apps/leadgen/dedup.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]]

> Discovery runner: ledger, resume, restrictions and rate limits.

Imports under test:
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]]

> Exports: CSV, XLSX, filters, unicode and formula-injection safety.

Imports under test:
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_leadgen_geo|tests/test_leadgen_geo.py]]

> Global geography: resolution, ambiguity and the country matrix.

Imports under test:
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `test_reference`

Test functions: 11

## [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]]

> The discovery metrics, the source yield and the eligibility audit. The metrics are the numbers a run reports about itself; the source yield says which source p…

Imports under test:
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]]

> The operator-store adapter: importing the records the operator owns. The adapter reads what the project already collected with the operator's own authorized se…

Imports under test:
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__operator_store|apps/leadgen/sources/operator_store.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]]

> Outreach preparation: drafts, placeholders, workflow and opt-out.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__outreach|apps/leadgen/outreach.py]] — evidence: `test_reference`

Test functions: 18

## [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]]

> Persona classification: tiers, the "manager" trap and unicode titles.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `test_reference`

Test functions: 20

## [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]]

> Import pipeline: records, companies, provenance, review queue, repeats.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `test_reference`

Test functions: 19

## [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]]

> The permitted public sources: independent adapters, parsers, metrics. Every test uses fixture HTML or a mocked HTTP boundary. A mocked transport proves the *ad…

Imports under test:
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__wikipedia|apps/leadgen/sources/wikipedia.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `test_reference`

Test functions: 25

## [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]]

> Search plan generation: narrow queries, dialects and global coverage.

Imports under test:
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `test_reference`

Test functions: 15

## [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]]

> Lead scoring: weights, hard gates and confidence levels.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__scoring|apps/leadgen/scoring.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]]

> Source adapters: manual import, restrictions, rate limits and retries.

Imports under test:
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__csv_import|apps/leadgen/sources/csv_import.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__licensed_api|apps/leadgen/sources/licensed_api.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `test_reference`

Test functions: 15

## [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]]

> Validation: profile URLs, employment recency, hiring evidence, company.

Imports under test:
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__validation|apps/leadgen/validation.py]] — evidence: `test_reference`

Test functions: 22

## [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]]

> The web discovery source: permitted public pages -> contact records. Every test uses fixture HTML or a mocked HTTP boundary. A mocked transport proves the *ada…

Imports under test:
- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `test_reference`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `test_reference`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `test_reference`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `test_reference`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `test_reference`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `test_reference`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `test_reference`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `test_reference`

Test functions: 62

## [[tests__test_linkedin_board|tests/test_linkedin_board.py]]

> LinkedIn board adapter unit tests (no network, no live browser). Covers, at the correct mock boundary (FakePage / monkeypatched board registry, never the adapt…

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `test_reference`
- [[apps__jobboards__rate_limit|apps/jobboards/rate_limit.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 7

## [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]]

> Regression tests for LinkedIn discovery fixes. Covers the Phase-1 root causes without a live browser: - SEARCH_BASE must be /jobs/search/ (the /jobs/search-res…

Imports under test:
- [[apps__applications__application_method|apps/applications/application_method.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `test_reference`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]]

> Offline end-to-end: production DOM extraction → discovery-only → DB. Chain under test (no network, no login, no application flow): 1. Load ``tests/fixtures/lin…

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 3

## [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]]

> LinkedIn DOM fixture tests (offline, no network, no login). Loads the sanitized fixture extracted from jobs.html (LinkedIn Jobs landing page snapshot, Oct 2026…

Imports under test:
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]]

> Hybrid classifier tests: deterministic vetoes vs local-model fallback. The default campaign mode is ``rules_only`` (no model download, no network). Opt into ``…

Imports under test:
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `test_reference`
- [[apps__outreach__local_model|apps/outreach/local_model.py]] — evidence: `test_reference`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `test_reference`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `test_reference`

Test functions: 45

## [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]]

Imports under test:
- [[apps__applications__harvest|apps/applications/harvest.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_observability|tests/test_observability.py]]

> Tests for the observability infrastructure.

Imports under test:
- [[apps__applications__timing|apps/applications/timing.py]] — evidence: `test_reference`
- [[apps__observability__buffer|apps/observability/buffer.py]] — evidence: `test_reference`
- [[apps__observability__context|apps/observability/context.py]] — evidence: `test_reference`
- [[apps__observability__events|apps/observability/events.py]] — evidence: `test_reference`
- [[apps__observability__health|apps/observability/health.py]] — evidence: `test_reference`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `test_reference`
- [[apps__observability__metrics|apps/observability/metrics.py]] — evidence: `test_reference`
- [[apps__observability__output|apps/observability/output.py]] — evidence: `test_reference`
- [[apps__observability__summary|apps/observability/summary.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_opencode_provider|tests/test_opencode_provider.py]]

> Tests for the OpenCode CLI provider (subprocess mocked; no CLI calls).

Imports under test:
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`

Test functions: 11

## [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]]

> OpenRouter provider tests: timeouts, rate limits, malformed responses. All HTTP interactions are mocked; no network calls and no OpenRouter credits are consume…

Imports under test:
- apps/llm/__init__.py — evidence: `test_reference`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `test_reference`
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_outreach|tests/test_outreach.py]]

> Tests for core/outreach/linkedin_hr.py (no network).

Imports under test:
- [[apps__outreach__linkedin_hr|apps/outreach/linkedin_hr.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_pacing|tests/test_pacing.py]]

> Unit tests for the centralized pacing/rate-limit/backoff stack.

Imports under test:
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `test_reference`
- [[apps__pacing__circuit_breaker|apps/pacing/circuit_breaker.py]] — evidence: `test_reference`
- [[apps__pacing__config|apps/pacing/config.py]] — evidence: `test_reference`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `test_reference`
- [[apps__pacing__errors|apps/pacing/errors.py]] — evidence: `test_reference`
- [[apps__pacing__form_engine|apps/pacing/form_engine.py]] — evidence: `test_reference`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`
- [[apps__pacing__metrics|apps/pacing/metrics.py]] — evidence: `test_reference`
- [[apps__pacing__scheduler|apps/pacing/scheduler.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`
- [[apps__pacing__token_bucket|apps/pacing/token_bucket.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_pacing_integration|tests/test_pacing_integration.py]]

> Integration tests: mocked ATS provider + mocked LinkedIn page. No real browser or network is involved; the mocks simulate the provider behaviors the agent must…

Imports under test:
- [[apps__pacing__backoff|apps/pacing/backoff.py]] — evidence: `test_reference`
- [[apps__pacing__errors|apps/pacing/errors.py]] — evidence: `test_reference`
- [[apps__pacing__idempotency|apps/pacing/idempotency.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`
- [[apps__pacing__scheduler|apps/pacing/scheduler.py]] — evidence: `test_reference`

Test functions: 3

## [[tests__test_people_cli|tests/test_people_cli.py]]

> CLI isolation and configuration tests for People Outreach.

Imports under test:
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]]

> Regression: target-specific preload custom-invite URL flow. Observed LinkedIn pattern (test evidence only, never prod CSS dependency): href="/preload/custom-in…

Imports under test:
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]]

> Regression: More-menu Connect resolution is target-scoped. Read-only `detect_connection_state_detail` never clicks More, so `Message + Follow + More -> Connect…

Imports under test:
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `test_reference`
- [[apps__outreach__people_selectors|apps/outreach/people_selectors.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]]

> Deterministic LinkedIn connection-state detection + safety. Read-only: the detector inspects visible action labels only and never clicks Connect, opens dialogs…

Imports under test:
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `test_reference`
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `test_reference`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `test_reference`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `test_reference`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `test_reference`
- [[apps__pacing__controller|apps/pacing/controller.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`

Test functions: 33

## [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]]

> Focused tests for connection diagnostics + failed-retry + vanity. Covers task requirements: - diagnostics are read-only (never click/navigate) and deterministi…

Imports under test:
- [[apps__outreach__connect|apps/outreach/connect.py]] — evidence: `test_reference`
- [[apps__outreach__people_selectors|apps/outreach/people_selectors.py]] — evidence: `test_reference`
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`

Test functions: 14

## [[tests__test_people_parser|tests/test_people_parser.py]]

> Parser tests: positive fixture (synthetic authenticated-style people list), negative fixture (guest main-feed page).

Imports under test:
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `test_reference`

Test functions: 26

## [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]]

> Persistent people queue + strict exploration gate. Covers the mandatory behaviours of the queue-first People Outreach orchestration: - every discovered candida…

Imports under test:
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `test_reference`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `test_reference`

Test functions: 44

## [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]]

> Queue-processing workflow tests: schema, batches, resume, manual review, gate. All databases are temporary files; production data is never touched.

Imports under test:
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `test_reference`
- [[main|main.py]] — evidence: `test_reference`

Test functions: 20

## [[tests__test_people_ranking|tests/test_people_ranking.py]]

> Eligibility + deterministic ranking tests. Covers the 17 required behaviors without hard-coding any person into production logic (realistic log examples used o…

Imports under test:
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `test_reference`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `test_reference`

Test functions: 35

## [[tests__test_people_store|tests/test_people_store.py]]

Imports under test:
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`

Test functions: 3

## [[tests__test_people_workflow|tests/test_people_workflow.py]]

Imports under test:
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]]

> Tests for Phase 10: Canonical Fact Store + Deterministic Derived Answer Engine + Self-Learning Resolution Index

Imports under test:
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `test_reference`
- [[apps__forms__country_resolver|apps/forms/country_resolver.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `test_reference`
- [[apps__knowledge__facts__entities|apps/knowledge/facts/entities.py]] — evidence: `test_reference`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `test_reference`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `test_reference`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `test_reference`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `test_reference`
- [[apps__knowledge__rules__derived|apps/knowledge/rules/derived.py]] — evidence: `test_reference`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 10

## [[tests__test_profile_facts|tests/test_profile_facts.py]]

> Database integrity + consistency tests (Phase 11). No hardcoded DB paths.

Imports under test:
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`
- [[apps__profile__aliases|apps/profile/aliases.py]] — evidence: `test_reference`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `test_reference`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `test_reference`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `test_reference`
- [[apps__profile__validation|apps/profile/validation.py]] — evidence: `test_reference`

Test functions: 17

## [[tests__test_question_intents|tests/test_question_intents.py]]

> Question-answer mechanism: intents, fact-backed answers, learning, key picker. The labelled fixtures come from the real HITL question log (``labelled_questions…

Imports under test:
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `test_reference`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `test_reference`
- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `test_reference`
- [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`

Test functions: 34

## [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]]

Imports under test:
- [[apps__knowledge__compilation__compiler|apps/knowledge/compilation/compiler.py]] — evidence: `test_reference`
- [[apps__knowledge__compilation__normalize|apps/knowledge/compilation/normalize.py]] — evidence: `test_reference`
- [[apps__knowledge__compilation__pipeline|apps/knowledge/compilation/pipeline.py]] — evidence: `test_reference`
- [[apps__knowledge__compilation__rules|apps/knowledge/compilation/rules.py]] — evidence: `test_reference`
- [[apps__knowledge__compilation__validate|apps/knowledge/compilation/validate.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_recovery_verification|tests/test_recovery_verification.py]]

> Recovery verification tests. For each injected failure verify: - error classification - retry count - backoff - recovery - terminal state - cleanup

Imports under test:
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__core__failure|apps/core/failure.py]] — evidence: `test_reference`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 1

## [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]]

> Focused regression tests for resume integrity hardening.

Imports under test:
- [[apps__application_intelligence__resume__intelligence|apps/application_intelligence/resume/intelligence.py]] — evidence: `test_reference`
- [[apps__application_intelligence__resume__renderers|apps/application_intelligence/resume/renderers.py]] — evidence: `test_reference`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]]

> Reorder-only resume tailoring (latex_tailor) and JD fit scoring (jd_skills). Uses a synthetic LaTeX resume; never the applicant's data/resume.tex. Compilation…

Imports under test:
- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `test_reference`
- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`

Test functions: 23

## [[tests__test_role_classification|tests/test_role_classification.py]]

> Deterministic classification tests: campaign ontology, current-role rules, exclusions, ambiguous -> UNKNOWN, vague-wording traps, robustness.

Imports under test:
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `test_reference`

Test functions: 30

## [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]]

> Regression tests for LinkedIn People outreach classification/ranking fixes. Covers the dry-run examples: CTO-in-headline, engineering leadership, founding engi…

Imports under test:
- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `test_reference`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `test_reference`

Test functions: 21

## [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]]

> Phase 8B regression + performance tests for bulk DOM evaluation. Covers: text/select/ARIA controls, label precedence, requiredness, visibility, radio groups, d…

Imports under test:
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_selective_apply|tests/test_selective_apply.py]]

> Selective LinkedIn application: fit gate and plan-before-typing gate.

Imports under test:
- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `test_reference`
- [[apps__applications__application|apps/applications/application.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `test_reference`

Test functions: 11

## [[tests__test_soak|tests/test_soak.py]]

> Soak test: 100+ form cycles without real submissions. Target: 100+ form cycles Measure: failure rate, recovery rate, memory trend, browser stability, knowledge…

Imports under test:
- [[apps__core__failure|apps/core/failure.py]] — evidence: `test_reference`
- [[apps__core__queue_health|apps/core/queue_health.py]] — evidence: `test_reference`
- [[apps__core__resource_monitor|apps/core/resource_monitor.py]] — evidence: `test_reference`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `test_reference`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `test_reference`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `test_reference`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 1

## [[tests__test_source_registry|tests/test_source_registry.py]]

> Source-registry tests: CRUD, enable/disable, selection, health schema.

Imports under test:
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `test_reference`
- [[apps__discovery__sources__search|apps/discovery/sources/search.py]] — evidence: `test_reference`

Test functions: 13

## [[tests__test_state_machine|tests/test_state_machine.py]]

Imports under test:
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_truth_contract|tests/test_truth_contract.py]]

> Tests for the Candidate Truth operating contract.

Imports under test:
- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `test_reference`
- [[apps__knowledge__canonical_seed|apps/knowledge/canonical_seed.py]] — evidence: `test_reference`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `test_reference`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `test_reference`
- [[apps__knowledge__truth_resolver|apps/knowledge/truth_resolver.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_upload_validation|tests/test_upload_validation.py]]

> Upload validation + lifecycle regression (live-Lever dry-run follow-up). Fixtures only — no live ATS sites, no submissions.

Imports under test:
- apps/applications/__init__.py — evidence: `test_reference`
- apps/applications/exploration/__init__.py — evidence: `test_reference`
- [[apps__applications__exploration__reveal|apps/applications/exploration/reveal.py]] — evidence: `test_reference`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `test_reference`
- [[apps__applications__readiness|apps/applications/readiness.py]] — evidence: `test_reference`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `test_reference`
- apps/discovery/__init__.py — evidence: `test_reference`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `test_reference`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `test_reference`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `test_reference`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `test_reference`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `test_reference`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `test_reference`
- [[apps__forms__upload_status|apps/forms/upload_status.py]] — evidence: `test_reference`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `test_reference`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `test_reference`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `test_reference`

Test functions: 24

## [[tests__test_waas_algolia|tests/test_waas_algolia.py]]

> Regression tests for Work at a Startup Algolia request capture.

Imports under test:
- [[apps__company_intel__sources__waas_algolia|apps/company_intel/sources/waas_algolia.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]]

> Answer-generator tests: grounded, validated, never fabricated.

Imports under test:
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `test_reference`

Test functions: 7

## [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]]

> Guardrail tests: only good jobs pass, with explicit rejection reasons.

Imports under test:
- apps/jobboards/__init__.py — evidence: `test_reference`
- [[apps__jobboards__remote_filter|apps/jobboards/remote_filter.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]]

> LinkedIn contact discovery tests: dedup, shared contacts, no messaging.

Imports under test:
- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `test_reference`
- apps/wellfound_dom/__init__.py — evidence: `test_reference`
- [[apps__wellfound_dom__dom_parser|apps/wellfound_dom/dom_parser.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__linkedin_extract|apps/wellfound_dom/linkedin_extract.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]]

> Orchestrator tests: idempotency, resume, review/dry-run, verification.

Imports under test:
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `test_reference`

Test functions: 5

## [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]]

> Tests for the Wellfound DOM parser pipeline. Uses inline HTML fixtures (no network, no live Wellfound access).

Imports under test:
- [[apps__wellfound_dom__dom_parser|apps/wellfound_dom/dom_parser.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__linkedin_extract|apps/wellfound_dom/linkedin_extract.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__normalizer|apps/wellfound_dom/normalizer.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `test_reference`

Test functions: 6

## [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]]

> Hardening regression suite for the Wellfound application pipeline. Derived from the contaminated answers in the latest live-apply report (3Pillar Global, Unize…

Imports under test:
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__job_context|apps/wellfound_dom/job_context.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__llm_policy|apps/wellfound_dom/llm_policy.py]] — evidence: `test_reference`
- [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]] — evidence: `test_reference`

Test functions: 12

## [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]]

> Resilience regression suite for the Wellfound live-apply batch. Covers the latest live-apply batch failure modes (mocked Playwright I/O only — no network, no r…

Imports under test:
- [[apps__wellfound_dom__job_context|apps/wellfound_dom/job_context.py]] — evidence: `test_reference`

Test functions: 8

## [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]]

> Tests for the live dry-run runner + Mistral circuit fix (mocked I/O only).

Imports under test:
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `test_reference`
- apps/llm/__init__.py — evidence: `test_reference`
- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `test_reference`

Test functions: 9

## [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]]

> Regression tests for the Wellfound review fixes. Covers: contaminated descriptions vs scoped JDs, sponsorship evidence, genuine work-auth restrictions (never b…

Imports under test:
- [[apps__wellfound_dom__guardrails|apps/wellfound_dom/guardrails.py]] — evidence: `test_reference`
- [[apps__wellfound_dom__pipeline|apps/wellfound_dom/pipeline.py]] — evidence: `test_reference`

Test functions: 10

