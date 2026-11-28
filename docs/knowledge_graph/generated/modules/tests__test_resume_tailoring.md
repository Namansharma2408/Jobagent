---
kind: source-module
source_path: tests/test_resume_tailoring.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: ff272c833d75d6a0e94c189f3f4565acfd972100e8dd225a0f0379bda981eb4a
---

# tests/test_resume_tailoring.py

> Reorder-only resume tailoring (latex_tailor) and JD fit scoring (jd_skills). Uses a synthetic LaTeX resume; never the applicant's data/resume.tex. Compilation tests skip when pdflatex is not installed.

Generated structural note. Source file is authoritative: `tests/test_resume_tailoring.py` (sha256 `ff272c833d75d6a0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_resume_tailoring.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 13232 bytes |
| Source sha256 | `ff272c833d75d6a0e94c189f3f4565acfd972100e8dd225a0f0379bda981eb4a` |

## Entry points

- `master_file` (public_function, line 82) — via `pytest.fixture`
- `test_skill_matching_respects_word_boundaries` (public_function, line 101)
- `test_requirements_split_required_and_preferred` (public_function, line 109)
- `test_fit_rewards_target_roles_and_caps_off_target_and_senior` (public_function, line 116)
- `test_title_skill_is_core_requirement` (public_function, line 129)
- `test_fit_smooths_tiny_skill_lists` (public_function, line 139)
- `test_reorders_by_skill_evidence_and_keeps_pinned_last` (public_function, line 146)
- `test_leadership_and_comments_are_untouched` (public_function, line 158)
- `test_no_reorder_without_skill_evidence` (public_function, line 166)
- `test_tailored_source_is_a_permutation` (public_function, line 173)
- `test_verification_catches_added_or_changed_content` (public_function, line 179)
- `test_low_fit_short_jd_and_disabled_use_master` (public_function, line 191)
- `test_unreadable_master_never_raises` (public_function, line 205)
- `test_builds_verifies_and_caches_a_tailored_pdf` (public_function, line 215) — via `needs_latex`
- `test_missing_unused_package_is_stubbed` (public_function, line 226) — via `needs_latex`
- `test_resolver_uploads_the_per_job_resume` (public_function, line 237)
- `test_adds_only_jd_requested_verified_skills_to_the_right_row` (public_function, line 258)
- `test_verification_rejects_unverified_additions` (public_function, line 272)
- `test_tailored_pdf_includes_verified_skill` (public_function, line 280) — via `needs_latex`
- `test_old_resume_builds_are_pruned_after_keep_days` (public_function, line 290)

## Classes

- None.

## Functions

- `_no_real_profile_skills(monkeypatch)` (line 76) — Never read the applicant's real skills fact in tests.
- `master_file(tmp_path: Path)` (line 82)
- `_settings(tmp_path: Path, master: Path, **over)` (line 88)
- `_relevance(jd: str=JD_AI, title: str='AI Engineer')` (line 94)
- `test_skill_matching_respects_word_boundaries()` (line 101)
- `test_requirements_split_required_and_preferred()` (line 109)
- `test_fit_rewards_target_roles_and_caps_off_target_and_senior()` (line 116)
- `test_title_skill_is_core_requirement()` (line 129)
- `test_fit_smooths_tiny_skill_lists()` (line 139)
- `test_reorders_by_skill_evidence_and_keeps_pinned_last(master_file)` (line 146)
- `test_leadership_and_comments_are_untouched(master_file)` (line 158)
- `test_no_reorder_without_skill_evidence(master_file)` (line 166)
- `test_tailored_source_is_a_permutation(master_file)` (line 173)
- `test_verification_catches_added_or_changed_content(master_file)` (line 179)
- `test_low_fit_short_jd_and_disabled_use_master(tmp_path, master_file, monkeypatch)` (line 191)
- `test_unreadable_master_never_raises(tmp_path)` (line 205)
- `test_builds_verifies_and_caches_a_tailored_pdf(tmp_path, master_file)` (line 215)
- `test_missing_unused_package_is_stubbed(tmp_path)` (line 226)
- `test_resolver_uploads_the_per_job_resume(tmp_path)` (line 237)
- `test_adds_only_jd_requested_verified_skills_to_the_right_row(master_file)` (line 258)
- `test_verification_rejects_unverified_additions(master_file)` (line 272)
- `test_tailored_pdf_includes_verified_skill(tmp_path, master_file)` (line 280)
- `test_old_resume_builds_are_pruned_after_keep_days(tmp_path)` (line 290)

## Imports (first-party)

- [[apps__application_intelligence__resume__jd_skills|apps/application_intelligence/resume/jd_skills.py]] — evidence: `static_import`
- [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`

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

