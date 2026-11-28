---
kind: source-module
source_path: tests/test_application_matrix.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: b39f7492d70145201499215258fb55c9e4f2b6f9b4b3a2888463b1e16546d006
---

# tests/test_application_matrix.py

> Phase-2 application-engine test matrix. Detection ......... agent routing per application method (fakes) Form complexity ... scanner breakdown across control kinds (fakes) Resolution ........ deterministic profile answers incl. the spec's question list (hermetic synthetic profile) Validation ........ per-kind answer validation + unresolved tracking Execution ......... fill + live-DOM verification…

Generated structural note. Source file is authoritative: `tests/test_application_matrix.py` (sha256 `b39f7492d7014520…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_application_matrix.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 54363 bytes |
| Source sha256 | `b39f7492d70145201499215258fb55c9e4f2b6f9b4b3a2888463b1e16546d006` |

## Entry points

- `profile` (public_function, line 74) — via `pytest.fixture()`
- `resolver` (public_function, line 101) — via `pytest.fixture()`
- `TestResolutionMatrix` (public_class, line 120)
- `TestValidatorMatrix` (public_class, line 340)
- `TestScannerMatrix` (public_class, line 533)
- `TestExecutorMatrix` (public_class, line 885)
- `TestVerifierMatrix` (public_class, line 1045)
- `TestStateTaxonomy` (public_class, line 1086)
- `TestAgentRouting` (public_class, line 1192)
- `TestBatchIsolation` (public_class, line 1329)
- `TestSubmissionSafety` (public_class, line 1408)
- `TestStatePreconditionRaceFix` (public_class, line 1455)

## Classes

- `TestResolutionMatrix` (line 120)
  - methods: `test_python_years_from_skill_table`, `test_authorized_uses_configured_boolean`, `test_sponsorship_maps_false_to_no`, `test_general_experience_years_from_profile`, `test_general_experience_years_alternative_phrasings`, `test_work_authorization_maps_true_to_yes`, `test_work_authorization_maps_false_to_no`, `test_sponsorship_maps_true_to_yes`, `test_salary_notice_links_profiles`, `test_profile_urls`, `test_narrative_textarea_never_gets_bare_number`, `test_contact_identities`, `test_resume_file_resolves_when_present`, `test_resume_file_missing_stays_unknown`, `test_resume_file_missing_uses_compiled_master`, `test_unknown_required_field_never_invented`, `test_generative_detection`, `test_degree_completed_bool_maps_to_no`, `test_deterministic_answer_pure_function`, `test_description_blob_never_alias_matches`
- `TestValidatorMatrix` (line 340)
  - methods: `test_email`, `test_phone_length`, `test_url_scheme`, `test_number`, `test_checkbox_vocabulary`, `test_select_option_matching`, `test_radio_with_options_passes`, `test_file_must_exist`, `test_unresolved_tracks_required_only`, `test_satisfied_checkbox_radio`, `test_unknown_required_field_blocks_completion`
- `TestScannerMatrix` (line 533)
  - methods: `test_control_breakdown`, `test_required_detection`, `test_select_options_captured`, `test_summarize_describe`, `test_hidden_controls_skipped`, `test_required_visible_asterisk_in_aria_label`, `test_required_aria_required_true`, `test_required_native_required_attribute`, `test_required_data_required_true`, `test_required_data_required_variants`, `test_required_radio_group_via_fieldset_legend_asterisk`, `test_required_radio_group_via_aria_required_on_inputs`, `test_required_select_via_aria_required`, `test_required_checkbox_via_aria_required`, `test_optional_field_no_required_signals`, `test_optional_field_explicit_aria_required_false`, `test_required_nested_label_asterisk`, `test_required_normalized_label_still_detects_asterisk`, `test_required_keyword_in_context`, `test_radio_group_question_from_fieldset_legend`
- `TestExecutorMatrix` (line 885)
  - methods: `test_text_fill_verified`, `test_text_mismatch_reported`, `test_select_matches_by_label`, `test_select_unknown_option_fails`, `test_checkbox_yes_no`, `test_radio_selects_matching_option`, `test_combobox_selects_visible_option`, `test_file_upload_verified`, `test_file_missing_path_fails`, `test_stale_locator_reported`
- `TestVerifierMatrix` (line 1045)
  - methods: `test_text_match`, `test_phone_digit_insensitive`, `test_checkbox_state`, `test_missing_locator_fails`
- `TestStateTaxonomy` (line 1086)
  - methods: `_page`, `test_submitted`, `test_review`, `test_security_challenge`, `test_job_details`
- `TestAgentRouting` (line 1192)
  - methods: `test_external_routing_when_disabled`, `test_external_routing_when_enabled`, `test_unavailable_job`, `test_checkpoint_maps_to_security`, `test_auth_required`, `test_no_controls_skips`, `test_easy_apply_open_failure_is_failed_not_skipped`
- `TestBatchIsolation` (line 1329)
  - methods: `test_failure_then_success_then_failure`
- `TestSubmissionSafety` (line 1408)
  - methods: `test_dry_run_overrides_everything`, `test_explicit_submit_flows_through`, `test_defaults_to_no_submit`, `test_dry_run_flag_parses`
- `TestStatePreconditionRaceFix` (line 1455)
  - methods: `test_transition_waits_for_readiness`, `test_transition_readiness_timeout_still_transitions`, `test_transition_without_readiness_still_works`

## Functions

- `_field(question, kind=FieldKind.TEXT, required=True, context='', options=None, value='', checked=False, name='', element_id='')` (line 42)
- `profile(tmp_path)` (line 74)
- `resolver(profile, tmp_path)` (line 101)
- `_yes_no_options()` (line 108)
- `_scan_fixture_page()` (line 436)
- `_agent(tmp_path, **kwargs)` (line 1167)
- `_detail_page(url, body, buttons=())` (line 1182)

## Imports (first-party)

- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__application_method|apps/applications/application_method.py]] — evidence: `static_import`
- [[apps__applications__sqlite_logger|apps/applications/sqlite_logger.py]] — evidence: `static_import`
- [[apps__browser__detector|apps/browser/detector.py]] — evidence: `static_import`
- [[apps__browser__state|apps/browser/state.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`
- [[apps__jobboards__boards__base|apps/jobboards/boards/base.py]] — evidence: `static_import`
- [[apps__jobboards__search|apps/jobboards/search.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`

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

