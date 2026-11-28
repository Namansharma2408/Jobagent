---
kind: source-module
source_path: tests/test_leadgen_acquisition.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: be188dc6dcd0b293ce42f44d3a51396608398340013c9a6c9bf48ed000c3f37c
---

# tests/test_leadgen_acquisition.py

> Acquisition pipeline: persistence, budgets, resume, eligibility. The provider is stubbed (a deterministic adapter) or mocked at the HTTP boundary. A stub proves the *pipeline* behaves correctly; it is never evidence that a live collection produced real contacts.

Generated structural note. Source file is authoritative: `tests/test_leadgen_acquisition.py` (sha256 `be188dc6dcd0b293…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_leadgen_acquisition.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 25239 bytes |
| Source sha256 | `be188dc6dcd0b293ce42f44d3a51396608398340013c9a6c9bf48ed000c3f37c` |

## Entry points

- `utcnow` (public_function, line 43)
- `StubAdapter` (public_class, line 47)
- `people_entry` (public_function, line 152)
- `make_entry` (public_function, line 166)
- `test_the_company_stage_persists_companies_with_size_evidence` (public_function, line 189) — via `pytest.mark.django_db`
- `test_the_people_stage_persists_contacts_with_provenance` (public_function, line 218) — via `pytest.mark.django_db`
- `test_a_search_job_and_a_ledger_entry_are_persisted` (public_function, line 239) — via `pytest.mark.django_db`
- `test_the_eligible_queryset_agrees_with_the_property` (public_function, line 263) — via `pytest.mark.django_db`
- `test_an_unknown_company_size_is_never_eligible` (public_function, line 277) — via `pytest.mark.django_db`
- `test_a_masked_name_is_not_eligible` (public_function, line 283) — via `pytest.mark.django_db`
- `test_a_contact_without_a_profile_url_goes_to_review` (public_function, line 295) — via `pytest.mark.django_db`
- `test_the_run_stops_when_the_target_is_reached` (public_function, line 307) — via `pytest.mark.django_db`
- `test_the_request_budget_stops_the_run_and_is_reported` (public_function, line 329) — via `pytest.mark.django_db`
- `test_the_record_budget_stops_the_run` (public_function, line 345) — via `pytest.mark.django_db`
- `test_a_failed_page_is_recorded_and_does_not_crash_the_run` (public_function, line 361) — via `pytest.mark.django_db`
- `test_an_interrupted_run_resumes_from_the_checkpoint` (public_function, line 379) — via `pytest.mark.django_db`
- `test_a_completed_job_is_skipped_on_resume` (public_function, line 403) — via `pytest.mark.django_db`
- `test_a_repeated_run_is_idempotent` (public_function, line 417) — via `pytest.mark.django_db`
- `test_the_same_person_from_two_sources_is_merged_not_duplicated` (public_function, line 434) — via `pytest.mark.django_db`
- `test_a_suppressed_person_is_never_stored` (public_function, line 474) — via `pytest.mark.django_db`
- `test_the_enrichment_stage_fills_the_missing_profile_url` (public_function, line 502) — via `pytest.mark.django_db`
- `test_the_enrichment_stage_respects_the_credit_budget` (public_function, line 525) — via `pytest.mark.django_db`
- `test_the_database_integrity_check_passes_after_a_batch` (public_function, line 549) — via `pytest.mark.django_db`
- `test_the_people_plan_is_crossed_by_persona_country_and_band` (public_function, line 556) — via `pytest.mark.django_db`
- `test_the_company_plan_is_crossed_by_country_and_band` (public_function, line 571) — via `pytest.mark.django_db`
- `make_contact_stub` (public_function, line 584)
- `test_a_failed_transaction_leaves_the_database_untouched` (public_function, line 619) — via `pytest.mark.django_db`
- `EnrichingAdapter` (public_class, line 636)
- `test_the_company_enrichment_stage_fills_the_missing_size` (public_function, line 652) — via `pytest.mark.django_db`
- `test_the_company_enrichment_stage_respects_the_credit_budget` (public_function, line 706) — via `pytest.mark.django_db`

## Classes

- `StubAdapter` (line 47) — inherits ContactSourceAdapter — A deterministic stand-in for a licensed API adapter.
  - methods: `__init__`, `fetch_people_page`, `fetch_companies_page`, `enrich_person`
- `EnrichingAdapter` (line 636) — inherits StubAdapter — A stub that can enrich a company.
  - methods: `__init__`, `enrich_organization`

## Functions

- `utcnow()` (line 43)
- `people_entry(index: int, **kwargs)` (line 152)
- `make_entry(persona='tier_a_direct_technical_hiring', country='Germany', band='50-200')` (line 166)
- `test_the_company_stage_persists_companies_with_size_evidence()` (line 189)
- `test_the_people_stage_persists_contacts_with_provenance()` (line 218)
- `test_a_search_job_and_a_ledger_entry_are_persisted()` (line 239)
- `test_the_eligible_queryset_agrees_with_the_property()` (line 263)
- `test_an_unknown_company_size_is_never_eligible()` (line 277)
- `test_a_masked_name_is_not_eligible()` (line 283)
- `test_a_contact_without_a_profile_url_goes_to_review()` (line 295)
- `test_the_run_stops_when_the_target_is_reached()` (line 307)
- `test_the_request_budget_stops_the_run_and_is_reported()` (line 329)
- `test_the_record_budget_stops_the_run()` (line 345)
- `test_a_failed_page_is_recorded_and_does_not_crash_the_run()` (line 361)
- `test_an_interrupted_run_resumes_from_the_checkpoint()` (line 379)
- `test_a_completed_job_is_skipped_on_resume()` (line 403)
- `test_a_repeated_run_is_idempotent()` (line 417)
- `test_the_same_person_from_two_sources_is_merged_not_duplicated()` (line 434)
- `test_a_suppressed_person_is_never_stored(tmp_path, monkeypatch)` (line 474)
- `test_the_enrichment_stage_fills_the_missing_profile_url()` (line 502)
- `test_the_enrichment_stage_respects_the_credit_budget()` (line 525)
- `test_the_database_integrity_check_passes_after_a_batch()` (line 549)
- `test_the_people_plan_is_crossed_by_persona_country_and_band()` (line 556)
- `test_the_company_plan_is_crossed_by_country_and_band()` (line 571)
- `make_contact_stub(*, persona='tier_a_direct_technical_hiring', employees=200, opt_out=False, verification_status='verified')` (line 584)
- `test_a_failed_transaction_leaves_the_database_untouched()` (line 619)
- `test_the_company_enrichment_stage_fills_the_missing_size()` (line 652)
- `test_the_company_enrichment_stage_respects_the_credit_budget()` (line 706)

## Imports (first-party)

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_identity|tests/browser/test_identity.py]] — evidence: `name_heuristic`
- [[tests__browser__test_manager_launch|tests/browser/test_manager_launch.py]] — evidence: `name_heuristic`
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__browser__test_single_launch_point|tests/browser/test_single_launch_point.py]] — evidence: `name_heuristic`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `name_heuristic`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `name_heuristic`
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_ats_ashby|tests/test_ats_ashby.py]] — evidence: `name_heuristic`
- [[tests__test_ats_greenhouse|tests/test_ats_greenhouse.py]] — evidence: `name_heuristic`
- [[tests__test_ats_indeed|tests/test_ats_indeed.py]] — evidence: `name_heuristic`
- [[tests__test_ats_lever|tests/test_ats_lever.py]] — evidence: `name_heuristic`
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`
- [[tests__test_board_config_overrides|tests/test_board_config_overrides.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_browser_manager|tests/test_browser_manager.py]] — evidence: `name_heuristic`
- [[tests__test_career_pages|tests/test_career_pages.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_async_boundary|tests/test_company_intel_async_boundary.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_discovery|tests/test_company_intel_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_enrichment|tests/test_company_intel_enrichment.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_opportunities|tests/test_company_intel_opportunities.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_orchestration|tests/test_company_intel_orchestration.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_qualification|tests/test_company_intel_qualification.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas|tests/test_company_intel_waas.py]] — evidence: `name_heuristic`
- [[tests__test_company_intel_waas_browser|tests/test_company_intel_waas_browser.py]] — evidence: `name_heuristic`
- [[tests__test_config_validation|tests/test_config_validation.py]] — evidence: `name_heuristic`
- [[tests__test_daily_cap|tests/test_daily_cap.py]] — evidence: `name_heuristic`
- [[tests__test_database_graph|tests/test_database_graph.py]] — evidence: `name_heuristic`
- [[tests__test_dialog_guard|tests/test_dialog_guard.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_concurrency|tests/test_discovery_concurrency.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_identity|tests/test_discovery_identity.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_parser|tests/test_discovery_parser.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_persistence|tests/test_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_roles|tests/test_discovery_roles.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_scoring|tests/test_discovery_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`
- [[tests__test_enrich_contract|tests/test_enrich_contract.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `name_heuristic`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`
- [[tests__test_graph_migration|tests/test_graph_migration.py]] — evidence: `name_heuristic`
- [[tests__test_health_transitions|tests/test_health_transitions.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_browser_discovery|tests/test_indeed_browser_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_card_accounting|tests/test_indeed_card_accounting.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_discovery_persistence|tests/test_indeed_discovery_persistence.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_eligibility|tests/test_indeed_eligibility.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_exploration|tests/test_indeed_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_filters|tests/test_indeed_filters.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_indeed_surface_observation|tests/test_indeed_surface_observation.py]] — evidence: `name_heuristic`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `name_heuristic`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `name_heuristic`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `name_heuristic`
- [[tests__test_jobagent_throughput|tests/test_jobagent_throughput.py]] — evidence: `name_heuristic`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_cli|tests/test_leadgen_cli.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_companies|tests/test_leadgen_companies.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_dedup|tests/test_leadgen_dedup.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_exports|tests/test_leadgen_exports.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_geo|tests/test_leadgen_geo.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_personas|tests/test_leadgen_personas.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_scoring|tests/test_leadgen_scoring.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_validation|tests/test_leadgen_validation.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_board|tests/test_linkedin_board.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery|tests/test_linkedin_discovery.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_dom_fixtures|tests/test_linkedin_dom_fixtures.py]] — evidence: `name_heuristic`
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `name_heuristic`
- [[tests__test_needs_review_harvest|tests/test_needs_review_harvest.py]] — evidence: `name_heuristic`
- [[tests__test_observability|tests/test_observability.py]] — evidence: `name_heuristic`
- [[tests__test_opencode_provider|tests/test_opencode_provider.py]] — evidence: `name_heuristic`
- [[tests__test_openrouter_provider|tests/test_openrouter_provider.py]] — evidence: `name_heuristic`
- [[tests__test_outreach|tests/test_outreach.py]] — evidence: `name_heuristic`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `name_heuristic`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `name_heuristic`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `name_heuristic`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `name_heuristic`
- [[tests__test_question_ontology_compiler|tests/test_question_ontology_compiler.py]] — evidence: `name_heuristic`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `name_heuristic`
- [[tests__test_resume_integrity_hardening|tests/test_resume_integrity_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `name_heuristic`
- [[tests__test_role_classification|tests/test_role_classification.py]] — evidence: `name_heuristic`
- [[tests__test_role_classification_regression|tests/test_role_classification_regression.py]] — evidence: `name_heuristic`
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `name_heuristic`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `name_heuristic`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`
- [[tests__test_state_machine|tests/test_state_machine.py]] — evidence: `name_heuristic`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `name_heuristic`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `name_heuristic`
- [[tests__test_waas_algolia|tests/test_waas_algolia.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_guardrails|tests/test_wellfound_dom_guardrails.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_dom_parser|tests/test_wellfound_dom_parser.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_apply_resilience|tests/test_wellfound_live_apply_resilience.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_live_dryrun|tests/test_wellfound_live_dryrun.py]] — evidence: `name_heuristic`
- [[tests__test_wellfound_review_fixes|tests/test_wellfound_review_fixes.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

