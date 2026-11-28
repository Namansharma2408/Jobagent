---
kind: source-module
source_path: tests/test_knowledge_graph.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 29f431762173b9dc419eeefb85df2b4ece4e732aeaf83c6c35aa3cb612f3fe98
---

# tests/test_knowledge_graph.py

> Regression tests for the JobAgent knowledge-graph indexer. These tests cover graph *integrity* (discovery, edges, links, freshness, determinism, exclusions, safety). They deliberately do not try to judge whether the curated prose is good — that is a manual review. The indexer module is loaded from its path so the test does not depend on ``scripts/`` being an importable package.

Generated structural note. Source file is authoritative: `tests/test_knowledge_graph.py` (sha256 `29f431762173b9dc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_knowledge_graph.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 22362 bytes |
| Source sha256 | `29f431762173b9dc419eeefb85df2b4ece4e732aeaf83c6c35aa3cb612f3fe98` |

## Entry points

- `index` (public_function, line 42) — via `pytest.fixture(scope='module')`
- `sandbox` (public_function, line 73) — via `pytest.fixture()`
- `test_python_modules_discovered` (public_function, line 128)
- `test_tests_are_classified_as_tests` (public_function, line 136)
- `test_first_party_imports_become_edges` (public_function, line 147)
- `test_third_party_imports_are_not_edges` (public_function, line 154)
- `test_dependents_are_the_reverse_of_imports` (public_function, line 160)
- `test_classes_and_functions_are_indexed` (public_function, line 170)
- `test_public_entry_points_detected` (public_function, line 177)
- `test_django_models_are_detected` (public_function, line 183)
- `test_management_commands_are_registered_entry_points` (public_function, line 189)
- `test_test_files_map_to_modules` (public_function, line 200)
- `test_related_tests_for_a_module` (public_function, line 205)
- `test_note_ids_are_unique` (public_function, line 215)
- `test_note_id_is_path_derived` (public_function, line 220)
- `test_collisions_are_detected_and_resolved` (public_function, line 227)
- `test_generated_links_resolve` (public_function, line 240)
- `test_curated_notes_exist_for_every_linked_note` (public_function, line 249)
- `test_no_note_is_isolated` (public_function, line 279)
- `test_curated_notes_are_reachable_from_start_here` (public_function, line 293)
- `test_excluded_directories_are_not_indexed` (public_function, line 330)
- `test_excluded_config_files_are_not_indexed` (public_function, line 341)
- `test_env_file_is_never_scanned` (public_function, line 350)
- `test_changed_source_hash_causes_freshness_failure` (public_function, line 360)
- `test_deleted_source_is_reported` (public_function, line 373)
- `test_missing_generated_note_is_reported` (public_function, line 384)
- `test_build_is_deterministic` (public_function, line 398)
- `test_generated_notes_contain_no_timestamps` (public_function, line 417)
- `test_build_never_writes_curated_notes` (public_function, line 432)
- `test_generator_refuses_to_write_outside_generated_dir` (public_function, line 447)
- `test_real_repository_curated_notes_are_not_generated` (public_function, line 455)
- `test_malformed_python_produces_a_diagnostic` (public_function, line 470)
- `test_unsupported_language_is_reported_as_approximate` (public_function, line 480)
- `test_report_lists_extraction_limitations` (public_function, line 491)
- `test_check_does_not_write_files` (public_function, line 504)
- `test_show_rejects_path_traversal` (public_function, line 538)
- `test_show_rejects_absolute_outside_path` (public_function, line 544)
- `test_show_accepts_a_valid_repository_path` (public_function, line 549)
- `test_generator_source_contains_no_browser_or_submit_calls` (public_function, line 563)
- `test_generator_does_not_import_jobagent_modules` (public_function, line 577)
- `test_build_does_not_touch_the_database_or_browser_profile` (public_function, line 588)
- `test_repository_source_files_are_untouched_by_the_generator` (public_function, line 600)
- `test_manifest_lists_source_hashes` (public_function, line 608)
- `test_existing_jobagent_modules_still_import` (public_function, line 616)

## Classes

- None.

## Functions

- `_load_module()` (line 24)
- `index()` (line 42)
- `sandbox(tmp_path, monkeypatch)` (line 73) — A throwaway copy of the repository used for build/check tests. The real repository is never modified by these tests.
- `test_python_modules_discovered(index)` (line 128)
- `test_tests_are_classified_as_tests(index)` (line 136)
- `test_first_party_imports_become_edges(index)` (line 147)
- `test_third_party_imports_are_not_edges(index)` (line 154)
- `test_dependents_are_the_reverse_of_imports(index)` (line 160)
- `test_classes_and_functions_are_indexed(index)` (line 170)
- `test_public_entry_points_detected(index)` (line 177)
- `test_django_models_are_detected(index)` (line 183)
- `test_management_commands_are_registered_entry_points(index)` (line 189)
- `test_test_files_map_to_modules(index)` (line 200)
- `test_related_tests_for_a_module(index)` (line 205)
- `test_note_ids_are_unique(index)` (line 215)
- `test_note_id_is_path_derived(index)` (line 220)
- `test_collisions_are_detected_and_resolved()` (line 227)
- `test_generated_links_resolve()` (line 240)
- `test_curated_notes_exist_for_every_linked_note()` (line 249)
- `test_no_note_is_isolated()` (line 279) — Every note must link somewhere — no orphan file summaries.
- `test_curated_notes_are_reachable_from_start_here()` (line 293) — START_HERE must link into every curated area of the vault.
- `test_excluded_directories_are_not_indexed(index)` (line 330)
- `test_excluded_config_files_are_not_indexed()` (line 341)
- `test_env_file_is_never_scanned()` (line 350)
- `test_changed_source_hash_causes_freshness_failure(sandbox, capsys)` (line 360)
- `test_deleted_source_is_reported(sandbox, capsys)` (line 373)
- `test_missing_generated_note_is_reported(sandbox)` (line 384)
- `test_build_is_deterministic(sandbox)` (line 398)
- `test_generated_notes_contain_no_timestamps(sandbox)` (line 417)
- `test_build_never_writes_curated_notes(sandbox)` (line 432)
- `test_generator_refuses_to_write_outside_generated_dir()` (line 447)
- `test_real_repository_curated_notes_are_not_generated()` (line 455)
- `test_malformed_python_produces_a_diagnostic(sandbox, capsys)` (line 470)
- `test_unsupported_language_is_reported_as_approximate(sandbox)` (line 480)
- `test_report_lists_extraction_limitations(capsys)` (line 491)
- `test_check_does_not_write_files(sandbox)` (line 504)
- `test_show_rejects_path_traversal(capsys)` (line 538)
- `test_show_rejects_absolute_outside_path(capsys)` (line 544)
- `test_show_accepts_a_valid_repository_path(capsys)` (line 549)
- `test_generator_source_contains_no_browser_or_submit_calls()` (line 563)
- `test_generator_does_not_import_jobagent_modules()` (line 577)
- `test_build_does_not_touch_the_database_or_browser_profile(sandbox)` (line 588)
- `test_repository_source_files_are_untouched_by_the_generator()` (line 600) — The generator must not modify anything outside generated/.
- `test_manifest_lists_source_hashes(index)` (line 608)
- `test_existing_jobagent_modules_still_import()` (line 616) — The knowledge graph must not break the existing package.

## Imports (first-party)

- [[apps__discovery__identity|apps/discovery/identity.py]] — evidence: `static_import`
- [[apps__discovery__sources__registry|apps/discovery/sources/registry.py]] — evidence: `static_import`
- [[apps__pacing__state_machine|apps/pacing/state_machine.py]] — evidence: `static_import`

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

Config/data paths:
- `config/knowledge.json`
- `config/profile.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

