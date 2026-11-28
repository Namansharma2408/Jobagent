---
kind: source-module
source_path: tests/test_indeed_surface_observation.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 1621272290ea2196c1cf75a127fa7de4c24a97dab607f100e19e85a22241b2d9
---

# tests/test_indeed_surface_observation.py

> Tests for Indeed application-surface observation and classification. The committed fixture contains sanitized, read-only listing observations. These tests verify conservative Smart Apply eligibility, application-question filtering, ontology integration, and explicit coverage reporting. No browser is launched and no application is submitted by these tests.

Generated structural note. Source file is authoritative: `tests/test_indeed_surface_observation.py` (sha256 `1621272290ea2196…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_indeed_surface_observation.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 16761 bytes |
| Source sha256 | `1621272290ea2196c1cf75a127fa7de4c24a97dab607f100e19e85a22241b2d9` |

## Entry points

- `test_fixture_exists_and_has_observations` (public_function, line 142)
- `test_fixture_carries_no_visitor_or_session_tokens` (public_function, line 149)
- `test_fixture_records_the_read_only_method` (public_function, line 167)
- `test_sanitize_url_removes_sensitive_parameters` (public_function, line 174)
- `test_one_native_and_three_external_surfaces_were_observed` (public_function, line 192)
- `test_native_surface_points_at_a_separate_origin` (public_function, line 203)
- `test_external_surface_has_no_target_url_in_the_dom` (public_function, line 221)
- `test_company_site_apply_is_external` (public_function, line 258) — via `pytest.mark.parametrize(('text', 'href'), [('Apply on company site', 'https://www.indeed.com/onboarding?continue=%2Fthirdpartysignin'), ('Apply via company', 'https://careers.example.com/jobs/123')])`
- `test_indeed_intermediary_routes_are_not_native` (public_function, line 279) — via `pytest.mark.parametrize('href', ['https://www.indeed.com/onboarding?continue=%2Fthirdpartysignin', 'https://www.indeed.com/thirdpartysignin?jk=fixture', 'https://indeed.com/auth/login', 'https://www.indeed.com/login'])`
- `test_generic_apply_now_without_route_evidence_is_unknown` (public_function, line 291)
- `test_missing_apply_metadata_is_unknown` (public_function, line 299)
- `test_explicit_smartapply_origin_is_native` (public_function, line 310)
- `test_explicit_indeed_apply_label_is_native_without_intermediary` (public_function, line 322)
- `test_easy_apply_label_is_native_without_intermediary` (public_function, line 330)
- `test_direct_apply_metadata_requires_an_apply_control` (public_function, line 338)
- `test_company_site_label_overrides_smartapply_url` (public_function, line 350)
- `test_company_site_text_in_body_is_external` (public_function, line 363)
- `test_non_indeed_destination_is_external` (public_function, line 372)
- `test_listing_pages_carry_no_application_questions` (public_function, line 386)
- `test_a_site_search_input_is_not_counted_as_an_application_question` (public_function, line 400)
- `test_an_applicant_question_is_not_excluded_as_site_search` (public_function, line 433)
- `test_observed_question_maps_to_question_row` (public_function, line 451)
- `test_question_row_does_not_contain_an_applicant_answer` (public_function, line 474)
- `test_unmatched_question_is_reported_as_unresolved` (public_function, line 488)
- `test_coverage_reports_unobserved_native_application_questions` (public_function, line 515)
- `test_coverage_reports_unobserved_external_application_questions` (public_function, line 528)
- `test_coverage_explains_read_only_observation_policy` (public_function, line 538)
- `test_coverage_counts_observations_by_surface` (public_function, line 548)

## Classes

- None.

## Functions

- `_observations()` (line 41) — Rebuild observations from the sanitized fixture.
- `_surface_with_apply_control(*, text: str='', href: str='', aria_label: str='', listing_fields: dict | None=None, body_excerpt: str='')` (line 86) — Build a small observation for isolated route-classification tests.
- `_observation_with(questions: list[tuple[str, str, bool]])` (line 113) — Build an observation containing applicant-facing question controls.
- `test_fixture_exists_and_has_observations()` (line 142)
- `test_fixture_carries_no_visitor_or_session_tokens()` (line 149)
- `test_fixture_records_the_read_only_method()` (line 167)
- `test_sanitize_url_removes_sensitive_parameters()` (line 174)
- `test_one_native_and_three_external_surfaces_were_observed()` (line 192)
- `test_native_surface_points_at_a_separate_origin()` (line 203)
- `test_external_surface_has_no_target_url_in_the_dom()` (line 221) — 'Apply on company site' can leave the target absent from the DOM.
- `test_company_site_apply_is_external(text, href)` (line 258)
- `test_indeed_intermediary_routes_are_not_native(href)` (line 279)
- `test_generic_apply_now_without_route_evidence_is_unknown()` (line 291)
- `test_missing_apply_metadata_is_unknown()` (line 299)
- `test_explicit_smartapply_origin_is_native()` (line 310)
- `test_explicit_indeed_apply_label_is_native_without_intermediary()` (line 322)
- `test_easy_apply_label_is_native_without_intermediary()` (line 330)
- `test_direct_apply_metadata_requires_an_apply_control()` (line 338)
- `test_company_site_label_overrides_smartapply_url()` (line 350)
- `test_company_site_text_in_body_is_external()` (line 363)
- `test_non_indeed_destination_is_external()` (line 372)
- `test_listing_pages_carry_no_application_questions()` (line 386) — Applicant questions are not present on the listing surface.
- `test_a_site_search_input_is_not_counted_as_an_application_question()` (line 400) — Indeed's search inputs are not applicant-facing questions.
- `test_an_applicant_question_is_not_excluded_as_site_search()` (line 433)
- `test_observed_question_maps_to_question_row()` (line 451)
- `test_question_row_does_not_contain_an_applicant_answer()` (line 474)
- `test_unmatched_question_is_reported_as_unresolved()` (line 488)
- `test_coverage_reports_unobserved_native_application_questions()` (line 515)
- `test_coverage_reports_unobserved_external_application_questions()` (line 528)
- `test_coverage_explains_read_only_observation_policy()` (line 538)
- `test_coverage_counts_observations_by_surface()` (line 548)

## Imports (first-party)

- [[apps__jobboards__boards__indeed_surface|apps/jobboards/boards/indeed_surface.py]] — evidence: `static_import`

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

