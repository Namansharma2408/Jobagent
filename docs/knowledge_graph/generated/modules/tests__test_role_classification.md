---
kind: source-module
source_path: tests/test_role_classification.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 728e7e44d78ad6402c82c7bf4800c4023c79f234da01cdfdf8a9e2c288073462
---

# tests/test_role_classification.py

> Deterministic classification tests: campaign ontology, current-role rules, exclusions, ambiguous -> UNKNOWN, vague-wording traps, robustness.

Generated structural note. Source file is authoritative: `tests/test_role_classification.py` (sha256 `728e7e44d78ad640…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_role_classification.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 16275 bytes |
| Source sha256 | `728e7e44d78ad6402c82c7bf4800c4023c79f234da01cdfdf8a9e2c288073462` |

## Entry points

- `test_classification` (public_function, line 86) — via `pytest.mark.parametrize('title,expected', [('Founder', RoleCategory.FOUNDER), ('Co-Founder', RoleCategory.FOUNDER), ('CEO', RoleCategory.FOUNDER), ('CTO', RoleCategory.ENGINEERING), ('Chief Technology Officer', RoleCategory.ENGINEERING), ('Founder & CEO', RoleCategory.FOUNDER), ('Founder & CTO', RoleCategory.FOUNDER), ('CEO & Co-Founder', RoleCategory.FOUNDER), ('Co-Founder & Head of Engineering', RoleCategory.FOUNDER), ('Founder & Sales', RoleCategory.FOUNDER), ('Director of Sales & Co-Founder', RoleCategory.FOUNDER), ('VP Engineering', RoleCategory.ENGINEERING), ('Head of Engineering', RoleCategory.ENGINEERING), ('Director of Engineering', RoleCategory.ENGINEERING), ('Engineering Director', RoleCategory.ENGINEERING), ('Engineering Manager', RoleCategory.ENGINEERING), ('Head of Technology', RoleCategory.ENGINEERING), ('Technical Lead', RoleCategory.ENGINEERING), ('Director of Engineering & Product', RoleCategory.ENGINEERING), ('Software Engineer', RoleCategory.ENGINEERING), ('Founding Engineer, RelicX', RoleCategory.ENGINEERING), ('Founding Software Engineer', RoleCategory.ENGINEERING), ('Senior Software Engineer', RoleCategory.ENGINEERING), ('Staff Software Engineer', RoleCategory.ENGINEERING), ('Principal Engineer', RoleCategory.ENGINEERING), ('Backend Engineer', RoleCategory.ENGINEERING), ('Full Stack Developer', RoleCategory.ENGINEERING), ('SRE', RoleCategory.ENGINEERING), ('DevOps Engineer', RoleCategory.ENGINEERING), ('Solutions Architect', RoleCategory.ENGINEERING), ('Technical Recruiter', RoleCategory.RECRUITING), ('Talent Acquisition', RoleCategory.RECRUITING), ('Talent Acquisition Specialist', RoleCategory.RECRUITING), ('Recruiting Manager', RoleCategory.RECRUITING), ('Head of Talent', RoleCategory.RECRUITING), ('HR Manager', RoleCategory.RECRUITING), ('Human Resources Manager', RoleCategory.RECRUITING), ('Hiring Manager', RoleCategory.RECRUITING), ('Engineering Intern', RoleCategory.EXCLUDED), ('Software Engineering Intern', RoleCategory.EXCLUDED), ('Software Intern', RoleCategory.EXCLUDED), ('HR Intern', RoleCategory.EXCLUDED), ('Marketing Intern', RoleCategory.EXCLUDED), ('Student', RoleCategory.EXCLUDED), ('Graduate Program Trainee', RoleCategory.EXCLUDED), ('Volunteer', RoleCategory.EXCLUDED), ('Marketing Manager', RoleCategory.EXCLUDED), ('Sales Director', RoleCategory.EXCLUDED), ('Account Executive', RoleCategory.EXCLUDED), ('Business Development', RoleCategory.EXCLUDED), ('SEO Specialist', RoleCategory.EXCLUDED), ('Customer Support', RoleCategory.EXCLUDED), ('Customer Success', RoleCategory.EXCLUDED), ('Finance Manager', RoleCategory.EXCLUDED), ('Accounting Lead', RoleCategory.EXCLUDED), ('Legal Counsel', RoleCategory.EXCLUDED), ('Operations Manager', RoleCategory.EXCLUDED), ('Office Manager', RoleCategory.EXCLUDED), ('Receptionist', RoleCategory.EXCLUDED), ('PR Manager', RoleCategory.EXCLUDED)])`
- `test_engineering_positives` (public_function, line 131) — via `pytest.mark.parametrize('title', ['Senior Software Engineer at B-Stock', 'Senior AI Forward Deployed Engineer', 'Senior AI Forward Deployed Engineer | Building AI systems', 'AI Forward Deployed Engineer', 'Forward Deployed Engineer', 'Backend Engineer', 'Frontend Engineer', 'Full Stack Engineer', 'Platform Engineer', 'Infrastructure Engineer', 'DevOps Engineer', 'Site Reliability Engineer', 'SRE', 'AI Engineer', 'ML Engineer', 'Machine Learning Engineer', 'Data Engineer', 'Security Engineer', 'QA Engineer', 'Test Engineer', 'Engineering Manager', 'Engineering Lead', 'Technical Lead', 'Director of Engineering', 'VP Engineering', 'VP of Engineering', 'CTO', 'Chief Technology Officer', 'Founding Engineer', 'Founding Software Engineer', 'Research Engineer'])`
- `test_founder_positives` (public_function, line 153) — via `pytest.mark.parametrize('title', ['Founder', 'Co-Founder', 'Founder & CEO', 'Co-Founder & CTO', 'Founder / CTO', 'Co-Founder & Head of Engineering', 'CEO', 'Chief Executive Officer'])`
- `test_recruiting_positives` (public_function, line 174) — via `pytest.mark.parametrize('title', ['Technical Recruiter', 'Engineering Recruiter', 'Recruiter', 'Talent Acquisition', 'Head of Talent', 'Talent Partner', 'People Operations'])`
- `test_excluded_positives` (public_function, line 195) — via `pytest.mark.parametrize('title', ['VP Customer Success', 'VP of Customer Success', 'Sales Manager', 'Marketing Director', 'Student', 'Working Student', 'Software Engineering Intern', 'Software Engineering Internship', 'Apprentice'])`
- `test_ambiguous_is_unknown` (public_function, line 220) — via `pytest.mark.parametrize('title', ['Strategy & BizOps', 'Strategy and BizOps', 'Business Operations', 'Building and orchestrating agents that get shit done', 'Building AI agents for startups', 'Startup operator | AI enthusiast', 'Technology enthusiast', 'Digital transformation professional', 'Ninja', 'Rock star', '', '  ', 'Learning to code', 'Techie'])`
- `test_ambiguous_titles_are_not_engineering` (public_function, line 237) — via `pytest.mark.parametrize('title', ['Solutions Engineer', 'Product Engineer', 'Technical Product Manager', 'Product Manager', 'Developer Advocate', 'Developer Relations'])`
- `test_sales_engineer_is_excluded_not_engineering` (public_function, line 244)
- `test_solutions_engineer_is_unknown_not_engineering` (public_function, line 250)
- `test_software_sales_not_engineering` (public_function, line 256)
- `test_engineering_intern_not_classified_as_engineering` (public_function, line 262)
- `test_student_with_tech_words_still_excluded` (public_function, line 268)
- `test_founder_overrides_exclusion` (public_function, line 273)
- `test_founder_intern_is_founder` (public_function, line 278)
- `test_current_engineering_beats_historical_founder_pipe` (public_function, line 290)
- `test_current_cto_beats_historical_founder` (public_function, line 295)
- `test_historical_founder_headline_does_not_promote_current_engineer` (public_function, line 300)
- `test_former_founder_current_title_is_not_a_founder_target` (public_function, line 312) — via `pytest.mark.parametrize('title', ['Former Founder', 'Ex-Co-Founder', 'Previous co-founder'])`
- `test_founder_headline_without_current_role_evidence_stays_unknown` (public_function, line 316)
- `test_founder_role_must_match_target_company_when_named` (public_function, line 320)
- `test_external_founder_headline_does_not_override_current_sales_role` (public_function, line 331)
- `test_current_role_extraction_prefers_company_segment` (public_function, line 339)
- `test_current_role_extraction_prefers_now_marker` (public_function, line 348)
- `test_matching_is_case_insensitive` (public_function, line 358)
- `test_punctuation_does_not_break_matching` (public_function, line 368)
- `test_duplicate_title_variants_behave_consistently` (public_function, line 380)
- `test_weak_keywords_do_not_cause_false_positives` (public_function, line 393)
- `test_classification_is_deterministic` (public_function, line 410)
- `test_every_classification_has_reason_confidence_evidence_source` (public_function, line 429)
- `test_only_five_distinct_categories_emitted` (public_function, line 452)

## Classes

- None.

## Functions

- `test_classification(title, expected)` (line 86)
- `test_engineering_positives(title)` (line 131)
- `test_founder_positives(title)` (line 153)
- `test_recruiting_positives(title)` (line 174)
- `test_excluded_positives(title)` (line 195)
- `test_ambiguous_is_unknown(title)` (line 220)
- `test_ambiguous_titles_are_not_engineering(title)` (line 237)
- `test_sales_engineer_is_excluded_not_engineering()` (line 244)
- `test_solutions_engineer_is_unknown_not_engineering()` (line 250)
- `test_software_sales_not_engineering()` (line 256)
- `test_engineering_intern_not_classified_as_engineering()` (line 262)
- `test_student_with_tech_words_still_excluded()` (line 268)
- `test_founder_overrides_exclusion()` (line 273)
- `test_founder_intern_is_founder()` (line 278) — Pathological: intern text but clearly founder role.
- `test_current_engineering_beats_historical_founder_pipe()` (line 290)
- `test_current_cto_beats_historical_founder()` (line 295)
- `test_historical_founder_headline_does_not_promote_current_engineer()` (line 300)
- `test_former_founder_current_title_is_not_a_founder_target(title)` (line 312)
- `test_founder_headline_without_current_role_evidence_stays_unknown()` (line 316)
- `test_founder_role_must_match_target_company_when_named()` (line 320)
- `test_external_founder_headline_does_not_override_current_sales_role()` (line 331)
- `test_current_role_extraction_prefers_company_segment()` (line 339)
- `test_current_role_extraction_prefers_now_marker()` (line 348)
- `test_matching_is_case_insensitive()` (line 358)
- `test_punctuation_does_not_break_matching()` (line 368)
- `test_duplicate_title_variants_behave_consistently()` (line 380)
- `test_weak_keywords_do_not_cause_false_positives()` (line 393)
- `test_classification_is_deterministic()` (line 410)
- `test_every_classification_has_reason_confidence_evidence_source()` (line 429)
- `test_only_five_distinct_categories_emitted()` (line 452)

## Imports (first-party)

- [[apps__outreach__classification|apps/outreach/classification.py]] — evidence: `static_import`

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

