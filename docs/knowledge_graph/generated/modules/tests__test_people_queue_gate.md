---
kind: source-module
source_path: tests/test_people_queue_gate.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: ec121406fa16940e1f2e3f3de701072a7c85452d592069f2f2d7cc402762be08
---

# tests/test_people_queue_gate.py

> Persistent people queue + strict exploration gate. Covers the mandatory behaviours of the queue-first People Outreach orchestration: - every discovered candidate is persisted immediately and durably, - one candidate has at most one actionable queue entry, - multiple companies may reference the same candidate without losing provenance, - an interrupted run preserves every persisted queue entry, -…

Generated structural note. Source file is authoritative: `tests/test_people_queue_gate.py` (sha256 `ec121406fa16940e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_people_queue_gate.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 29942 bytes |
| Source sha256 | `ec121406fa16940e1f2e3f3de701072a7c85452d592069f2f2d7cc402762be08` |

## Entry points

- `test_discovered_candidate_is_persisted_immediately` (public_function, line 174)
- `test_discovery_persists_all_records` (public_function, line 191)
- `test_classification_persists_provenance` (public_function, line 207)
- `test_duplicate_profile_urls_create_no_duplicate_queue_entries` (public_function, line 238)
- `test_url_variants_do_not_create_second_identity` (public_function, line 257)
- `test_normalization_migrates_legacy_keys` (public_function, line 269)
- `test_multiple_companies_reference_same_candidate_without_losing_provenance` (public_function, line 296)
- `test_interrupted_run_preserves_every_persisted_queue_entry` (public_function, line 323)
- `test_queue_state_survives_process_restart` (public_function, line 345)
- `test_new_exploration_rejected_when_unresolved_queue_entry_exists` (public_function, line 364)
- `test_new_exploration_permitted_when_all_entries_are_terminal` (public_function, line 381) — via `pytest.mark.parametrize('terminal_state', ['resolved', 'skipped'])`
- `test_gate_blocks_until_every_outstanding_entry_is_resolved` (public_function, line 400)
- `test_terminal_candidates_do_not_block_the_gate` (public_function, line 419)
- `test_blocked_and_error_entries_prevent_next_run` (public_function, line 444) — via `pytest.mark.parametrize('blocking_state', ['blocked', 'error'])`
- `test_blocked_entry_cannot_silently_disappear` (public_function, line 466)
- `test_gate_cannot_be_bypassed_by_lower_level_service` (public_function, line 493)
- `test_gate_also_enforced_inside_run_exploration` (public_function, line 509)
- `test_concurrent_starts_cannot_launch_overlapping_explorations` (public_function, line 525)
- `test_lock_cannot_be_released_by_a_stranger` (public_function, line 550)
- `test_expired_lock_can_be_taken_over_after_a_crash` (public_function, line 558)
- `test_run_releases_lock_even_when_body_raises` (public_function, line 570)
- `test_parallel_workflow_runs_only_one_explores` (public_function, line 585)
- `test_invalid_transition_is_rejected_and_state_is_unchanged` (public_function, line 617)
- `test_transition_to_unknown_candidate_is_rejected` (public_function, line 633)
- `test_queue_update_failure_rolls_back` (public_function, line 642)
- `test_protection_signal_halts_and_preserves_queue` (public_function, line 693)
- `test_protection_signal_during_outreach_leaves_remaining_candidates` (public_function, line 723)
- `test_unknown_action_outcome_is_never_marked_successful` (public_function, line 773)
- `test_observation_error_does_not_invent_a_success` (public_function, line 792)
- `test_reconciliation_is_idempotent_and_does_not_replay_actions` (public_function, line 816)
- `test_reconciliation_reports_discrepancy_for_unranked_eligible` (public_function, line 843)
- `test_historical_resolved_candidates_remain_queryable` (public_function, line 859)
- `test_resolved_history_across_many_runs_stays_queryable` (public_function, line 881)
- `test_finalize_and_process_queue_promote_new_candidates` (public_function, line 908)

## Classes

- `_FakePage` (line 60) — Minimal stand-in for a Playwright page. ``protection`` (when set) raises a LinkedInProtectionError from goto, simulating LinkedIn raising a protection signal.
  - methods: `__init__`, `goto`, `content`
- `_Delay` (line 82)
- `_Config` (line 87) — Attribute bag standing in for PeopleCampaignConfig.
  - methods: `delay_for`
- `_Pacing` (line 103)
  - methods: `wait`

## Functions

- `_store(tmp_path: Path)` (line 108)
- `_discover(store: PeopleCandidateStore, profile_url: str, *, name: str='Example Person', title: str='Software Engineer', company: str='acme')` (line 112)
- `_discover_and_classify(store: PeopleCandidateStore, profile_url: str, *, name: str='Example Person', category: str='ENGINEERING', confidence: float=0.95, company: str='acme')` (line 126)
- `_workflow(page, store)` (line 146)
- `_queue(store: PeopleCandidateStore, profile_url: str)` (line 156)
- `_protection_error()` (line 160)
- `test_discovered_candidate_is_persisted_immediately(tmp_path: Path)` (line 174)
- `test_discovery_persists_all_records(tmp_path: Path)` (line 191)
- `test_classification_persists_provenance(tmp_path: Path)` (line 207)
- `test_duplicate_profile_urls_create_no_duplicate_queue_entries(tmp_path: Path)` (line 238)
- `test_url_variants_do_not_create_second_identity(tmp_path: Path)` (line 257) — A trailing-slash / query-string variant is the same person.
- `test_normalization_migrates_legacy_keys(tmp_path: Path)` (line 269) — Stores self-heal legacy non-canonical keys on open.
- `test_multiple_companies_reference_same_candidate_without_losing_provenance(tmp_path: Path)` (line 296)
- `test_interrupted_run_preserves_every_persisted_queue_entry(tmp_path: Path)` (line 323)
- `test_queue_state_survives_process_restart(tmp_path: Path)` (line 345)
- `test_new_exploration_rejected_when_unresolved_queue_entry_exists(tmp_path: Path)` (line 364)
- `test_new_exploration_permitted_when_all_entries_are_terminal(tmp_path: Path, terminal_state: str)` (line 381)
- `test_gate_blocks_until_every_outstanding_entry_is_resolved(tmp_path: Path)` (line 400)
- `test_terminal_candidates_do_not_block_the_gate(tmp_path: Path)` (line 419) — Resolved/skipped history is outstanding-free by definition.
- `test_blocked_and_error_entries_prevent_next_run(tmp_path: Path, blocking_state: str)` (line 444)
- `test_blocked_entry_cannot_silently_disappear(tmp_path: Path)` (line 466) — A BLOCKED item needs an explicit decision; it is never auto-dropped.
- `test_gate_cannot_be_bypassed_by_lower_level_service(tmp_path: Path)` (line 493) — Calling process_company() directly still faces the gate.
- `test_gate_also_enforced_inside_run_exploration(tmp_path: Path)` (line 509)
- `test_concurrent_starts_cannot_launch_overlapping_explorations(tmp_path: Path)` (line 525)
- `test_lock_cannot_be_released_by_a_stranger(tmp_path: Path)` (line 550)
- `test_expired_lock_can_be_taken_over_after_a_crash(tmp_path: Path)` (line 558) — A crashed run cannot block the campaign forever.
- `test_run_releases_lock_even_when_body_raises(tmp_path: Path)` (line 570)
- `test_parallel_workflow_runs_only_one_explores(tmp_path: Path)` (line 585) — Two threads racing run(): exactly one explores at a time.
- `test_invalid_transition_is_rejected_and_state_is_unchanged(tmp_path: Path)` (line 617)
- `test_transition_to_unknown_candidate_is_rejected(tmp_path: Path)` (line 633)
- `test_queue_update_failure_rolls_back(tmp_path: Path, monkeypatch)` (line 642) — A failing write leaves the previous state intact.
- `test_protection_signal_halts_and_preserves_queue(tmp_path: Path)` (line 693) — A protection signal stops live activity without losing candidates.
- `test_protection_signal_during_outreach_leaves_remaining_candidates(tmp_path: Path)` (line 723) — Outreach stops on the first protected profile; the rest stay queued.
- `test_unknown_action_outcome_is_never_marked_successful(tmp_path: Path)` (line 773)
- `test_observation_error_does_not_invent_a_success(tmp_path: Path)` (line 792)
- `test_reconciliation_is_idempotent_and_does_not_replay_actions(tmp_path: Path)` (line 816)
- `test_reconciliation_reports_discrepancy_for_unranked_eligible(tmp_path: Path)` (line 843)
- `test_historical_resolved_candidates_remain_queryable(tmp_path: Path)` (line 859)
- `test_resolved_history_across_many_runs_stays_queryable(tmp_path: Path)` (line 881)
- `test_finalize_and_process_queue_promote_new_candidates(tmp_path: Path)` (line 908)

## Imports (first-party)

- [[apps__outreach__people_store|apps/outreach/people_store.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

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

