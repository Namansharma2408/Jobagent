---
kind: source-module
source_path: tests/test_local_model_hybrid.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 0badd36bfeb1f98a9e20b76809b751892ba30060f84e2973a942815fab6af3f2
---

# tests/test_local_model_hybrid.py

> Hybrid classifier tests: deterministic vetoes vs local-model fallback. The default campaign mode is ``rules_only`` (no model download, no network). Opt into ``rules_then_local_model`` to consult a local Ollama service for otherwise-ambiguous profiles. Deterministic rules are always authoritative; the model never overrides hard safety vetoes. Strict boundaries: - No Hugging Face / Transformers / m…

Generated structural note. Source file is authoritative: `tests/test_local_model_hybrid.py` (sha256 `0badd36bfeb1f98a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_local_model_hybrid.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 25841 bytes |
| Source sha256 | `0badd36bfeb1f98a9e20b76809b751892ba30060f84e2973a942815fab6af3f2` |

## Entry points

- `test_classification` (public_function, line 181) — via `pytest.mark.parametrize('title,expected', [('Founder', RoleCategory.FOUNDER), ('Co-Founder', RoleCategory.FOUNDER), ('CEO', RoleCategory.FOUNDER), ('CTO', RoleCategory.ENGINEERING), ('Chief Technology Officer', RoleCategory.ENGINEERING), ('Founder & CEO', RoleCategory.FOUNDER), ('Founder & CTO', RoleCategory.FOUNDER), ('CEO & Co-Founder', RoleCategory.FOUNDER), ('Co-Founder & Head of Engineering', RoleCategory.FOUNDER), ('Founder & Sales', RoleCategory.FOUNDER), ('Director of Sales & Co-Founder', RoleCategory.FOUNDER), ('VP Engineering', RoleCategory.ENGINEERING), ('Head of Engineering', RoleCategory.ENGINEERING), ('Director of Engineering', RoleCategory.ENGINEERING), ('Engineering Director', RoleCategory.ENGINEERING), ('Engineering Manager', RoleCategory.ENGINEERING), ('Head of Technology', RoleCategory.ENGINEERING), ('Technical Lead', RoleCategory.ENGINEERING), ('Director of Engineering & Product', RoleCategory.ENGINEERING), ('Software Engineer', RoleCategory.ENGINEERING), ('Founding Engineer, RelicX', RoleCategory.ENGINEERING), ('Founding Software Engineer', RoleCategory.ENGINEERING), ('Senior Software Engineer', RoleCategory.ENGINEERING), ('Staff Software Engineer', RoleCategory.ENGINEERING), ('Principal Engineer', RoleCategory.ENGINEERING), ('Backend Engineer', RoleCategory.ENGINEERING), ('Full Stack Developer', RoleCategory.ENGINEERING), ('SRE', RoleCategory.ENGINEERING), ('DevOps Engineer', RoleCategory.ENGINEERING), ('Solutions Architect', RoleCategory.ENGINEERING), ('Technical Recruiter', RoleCategory.RECRUITING), ('Talent Acquisition', RoleCategory.RECRUITING), ('Talent Acquisition Specialist', RoleCategory.RECRUITING), ('Recruiting Manager', RoleCategory.RECRUITING), ('Head of Talent', RoleCategory.RECRUITING), ('HR Manager', RoleCategory.RECRUITING), ('Human Resources Manager', RoleCategory.RECRUITING), ('Hiring Manager', RoleCategory.RECRUITING), ('Engineering Intern', RoleCategory.EXCLUDED), ('Software Engineering Intern', RoleCategory.EXCLUDED), ('Software Intern', RoleCategory.EXCLUDED), ('HR Intern', RoleCategory.EXCLUDED), ('Marketing Intern', RoleCategory.EXCLUDED), ('Student', RoleCategory.EXCLUDED), ('Graduate Program Trainee', RoleCategory.EXCLUDED), ('Volunteer', RoleCategory.EXCLUDED), ('Marketing Manager', RoleCategory.EXCLUDED), ('Sales Director', RoleCategory.EXCLUDED), ('Account Executive', RoleCategory.EXCLUDED), ('Business Development', RoleCategory.EXCLUDED), ('SEO Specialist', RoleCategory.EXCLUDED), ('Customer Support', RoleCategory.EXCLUDED), ('Customer Success', RoleCategory.EXCLUDED), ('Finance Manager', RoleCategory.EXCLUDED), ('Accounting Lead', RoleCategory.EXCLUDED), ('Legal Counsel', RoleCategory.EXCLUDED), ('Operations Manager', RoleCategory.EXCLUDED), ('Office Manager', RoleCategory.EXCLUDED), ('Receptionist', RoleCategory.EXCLUDED), ('PR Manager', RoleCategory.EXCLUDED)])`
- `test_ambiguous_is_unknown` (public_function, line 205) — via `pytest.mark.parametrize('title', ['Strategy & BizOps', 'Strategy and BizOps', 'Business Operations', 'Building and orchestrating agents that get shit done', 'Building AI agents for startups', 'Startup operator | AI enthusiast', 'Technology enthusiast', 'Digital transformation professional', 'Ninja', 'Rock star', '', '  ', 'Learning to code', 'Techie'])`
- `test_ambiguous_titles_are_not_engineering` (public_function, line 222) — via `pytest.mark.parametrize('title', ['Solutions Engineer', 'Product Engineer', 'Technical Product Manager', 'Product Manager', 'Developer Advocate', 'Developer Relations'])`
- `test_sales_engineer_is_excluded_not_engineering` (public_function, line 228)
- `test_solutions_engineer_is_unknown_not_engineering` (public_function, line 234)
- `test_software_sales_not_engineering` (public_function, line 240)
- `test_engineering_intern_not_classified_as_engineering` (public_function, line 246)
- `test_student_with_tech_words_still_excluded` (public_function, line 252)
- `test_founder_overrides_exclusion` (public_function, line 257)
- `test_founder_intern_is_founder` (public_function, line 262)
- `test_current_engineering_beats_historical_founder_pipe` (public_function, line 268)
- `test_current_cto_beats_historical_founder` (public_function, line 273)
- `test_historical_founder_headline_does_not_promote_current_engineer` (public_function, line 278)
- `test_former_founder_current_title_is_not_a_founder_target` (public_function, line 290) — via `pytest.mark.parametrize('title', ['Former Founder', 'Ex-Co-Founder', 'Previous co-founder'])`
- `test_founder_role_must_match_target_company_when_named` (public_function, line 294)
- `test_external_founder_headline_does_not_override_current_sales_role` (public_function, line 305)
- `test_current_role_extraction_prefers_company_segment` (public_function, line 313)
- `test_current_role_extraction_prefers_now_marker` (public_function, line 324)
- `test_vague_company_headlines_stay_unknown` (public_function, line 335)
- `test_local_model_rescues_semantic_engineering` (public_function, line 405) — via `pytest.mark.parametrize('title,expected_category', [('Platform & infrastructure', RoleCategory.ENGINEERING), ('People connector', RoleCategory.RECRUITING)])`
- `test_rules_win_and_model_is_not_consulted` (public_function, line 423) — via `pytest.mark.parametrize('title,expected_category', [('Engineering Leader @ Rewst', RoleCategory.ENGINEERING), ('Founding Engineer @ Kepler', RoleCategory.ENGINEERING)])`
- `test_local_model_vetoes_block_promotion` (public_function, line 449) — via `pytest.mark.parametrize('title', ['Curriculum Developer at Rewst', 'Instructional Developer', 'Technical Product Manager', 'Product Manager', 'Developer Advocate'])`
- `test_curriculum_veto_blocks_model` (public_function, line 461)
- `test_historical_cto_blocks_model` (public_function, line 472)
- `test_other_company_founder_blocks_model` (public_function, line 482)
- `test_ambiguous_developer_advocate_blocks_model` (public_function, line 492)
- `test_excluded_department_blocks_model` (public_function, line 502)
- `test_empty_title_never_consults_model` (public_function, line 512)
- `test_low_score_falls_back_to_unknown` (public_function, line 527)
- `test_model_unavailable_falls_back_safely` (public_function, line 547)
- `test_ranking_deterministic_tie_break` (public_function, line 564)
- `test_cache_reuse_when_evidence_unchanged` (public_function, line 581)
- `test_cache_reversion_when_version_changes` (public_function, line 602)
- `test_config_mode_is_rules_only_by_default` (public_function, line 622)
- `test_config_opts_into_model` (public_function, line 627)
- `test_metrics_snapshot` (public_function, line 649)
- `test_metrics_accumulate_across_runs` (public_function, line 663)
- `test_role_category_aliases` (public_function, line 687)
- `test_classification_method_defaults_to_rule` (public_function, line 700)
- `test_local_model_method_set_when_model_used` (public_function, line 705)

## Classes

- `_FakeOllamaModel` (line 64) — Fake Ollama generate response returning strict JSON. The ``generate`` method accepts ``model`` and ``prompt`` keyword args (as the real client does) and returns a dict-like with a ``response`` key co…
  - methods: `__init__`, `generate`
- `_FakeLocalModel` (line 359) — Fake local-model classifier with a .classify() method. Derives the prediction from the classification text so it stands in for a real model when the campaign is in rules_then_local_model mode: engine…
  - methods: `classify`

## Functions

- `_fake_local_prediction(category, confidence, evidence='', reason='')` (line 44) — Build a LocalModelPrediction for test injection. ``LocalModelPrediction.category`` is a plain string, so coerce the RoleCategory enum members callers pass in down to their values.
- `_opt_into_model()` (line 92) — Return a config dict that opts the campaign into the local model. This simulates ``PEOPLE_CLASSIFIER_MODE=rules_then_local_model`` or ``PEOPLE_ZERO_SHOT_ENABLED=1`` in the old scheme.
- `test_classification(title, expected)` (line 181)
- `test_ambiguous_is_unknown(title)` (line 205)
- `test_ambiguous_titles_are_not_engineering(title)` (line 222)
- `test_sales_engineer_is_excluded_not_engineering()` (line 228)
- `test_solutions_engineer_is_unknown_not_engineering()` (line 234)
- `test_software_sales_not_engineering()` (line 240)
- `test_engineering_intern_not_classified_as_engineering()` (line 246)
- `test_student_with_tech_words_still_excluded()` (line 252)
- `test_founder_overrides_exclusion()` (line 257)
- `test_founder_intern_is_founder()` (line 262) — Pathological: intern text but clearly founder role.
- `test_current_engineering_beats_historical_founder_pipe()` (line 268)
- `test_current_cto_beats_historical_founder()` (line 273)
- `test_historical_founder_headline_does_not_promote_current_engineer()` (line 278)
- `test_former_founder_current_title_is_not_a_founder_target(title)` (line 290)
- `test_founder_role_must_match_target_company_when_named()` (line 294)
- `test_external_founder_headline_does_not_override_current_sales_role()` (line 305)
- `test_current_role_extraction_prefers_company_segment()` (line 313)
- `test_current_role_extraction_prefers_now_marker()` (line 324)
- `test_vague_company_headlines_stay_unknown()` (line 335)
- `_classify_with_model(title, headline='', company='', mode='rules_then_local_model')` (line 384) — Classify using the local-model fallback path.
- `test_local_model_rescues_semantic_engineering(title, expected_category)` (line 405) — When rules yield UNKNOWN, the local model may rescue the classification.
- `test_rules_win_and_model_is_not_consulted(title, expected_category)` (line 423) — Titles rules already resolve never reach the model. These are no longer vague: the deterministic engineering ontology classifies them, so the fallback must stay untouched and the result must keep its…
- `test_local_model_vetoes_block_promotion(title)` (line 449) — Deterministic vetoes never reach the model; model returns UNKNOWN.
- `test_curriculum_veto_blocks_model()` (line 461) — Curriculum Developer must never become ENGINEERING, even with model.
- `test_historical_cto_blocks_model()` (line 472)
- `test_other_company_founder_blocks_model()` (line 482)
- `test_ambiguous_developer_advocate_blocks_model()` (line 492)
- `test_excluded_department_blocks_model()` (line 502)
- `test_empty_title_never_consults_model()` (line 512)
- `test_low_score_falls_back_to_unknown()` (line 527) — Model confidence below threshold → UNKNOWN (rules-only path also gives UNKNOWN).
- `test_model_unavailable_falls_back_safely()` (line 547) — When the model client cannot be created, classification stays deterministic.
- `test_ranking_deterministic_tie_break()` (line 564)
- `test_cache_reuse_when_evidence_unchanged()` (line 581) — classify_profile reuses the persisted result when evidence hash matches.
- `test_cache_reversion_when_version_changes()` (line 602) — A different classifier version forces reclassification.
- `test_config_mode_is_rules_only_by_default()` (line 622)
- `test_config_opts_into_model()` (line 627) — Explicit PEOPLE_CLASSIFIER_MODE opt-in reaches the local model path.
- `test_metrics_snapshot()` (line 649)
- `test_metrics_accumulate_across_runs()` (line 663)
- `test_role_category_aliases()` (line 687) — The expanded alias set from the task taxonomy works correctly.
- `test_classification_method_defaults_to_rule()` (line 700)
- `test_local_model_method_set_when_model_used()` (line 705)

## Imports (first-party)

- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `static_import`
- [[apps__outreach__local_model|apps/outreach/local_model.py]] — evidence: `static_import`
- [[apps__outreach__people_config|apps/outreach/people_config.py]] — evidence: `static_import`
- [[apps__outreach__ranking|apps/outreach/ranking.py]] — evidence: `static_import`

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

Environment variables:
- `PEOPLE_CLASSIFIER_MODE`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/TESTING_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

