---
kind: source-module
source_path: tests/test_leadgen_web_discovery.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: tests
language: python
extraction: exact
sha256: 34d8ee0b14dd0e6b9137ff030c08158a15bc59d68902504837066b0e0ff69dc9
---

# tests/test_leadgen_web_discovery.py

> The web discovery source: permitted public pages -> contact records. Every test uses fixture HTML or a mocked HTTP boundary. A mocked transport proves the *adapter* behaves correctly; it is never evidence that a live collection produced real contacts.

Generated structural note. Source file is authoritative: `tests/test_leadgen_web_discovery.py` (sha256 `34d8ee0b14dd0e6b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `tests/test_leadgen_web_discovery.py` |
| Subsystem | `tests` |
| Language | `python` |
| Extraction | `exact` |
| Role | `test` |
| Source size | 35221 bytes |
| Source sha256 | `34d8ee0b14dd0e6b9137ff030c08158a15bc59d68902504837066b0e0ff69dc9` |

## Entry points

- `FakeResponse` (public_class, line 93)
- `FakeSession` (public_class, line 107)
- `FakeFetcher` (public_class, line 124)
- `make_adapter` (public_function, line 143)
- `test_the_apollo_adapter_is_gone` (public_function, line 166)
- `test_the_web_discovery_adapter_is_registered` (public_function, line 171)
- `test_no_apollo_module_is_importable` (public_function, line 180)
- `test_valid_profile_urls_are_canonicalised` (public_function, line 202) — via `pytest.mark.parametrize('url,expected', [('https://www.linkedin.com/in/ada-lovelace', 'https://www.linkedin.com/in/ada-lovelace'), ('http://uk.linkedin.com/in/ada-lovelace/', 'https://www.linkedin.com/in/ada-lovelace'), ('//www.linkedin.com/in/ada-lovelace', 'https://www.linkedin.com/in/ada-lovelace'), ('https://www.linkedin.com/in/ada-lovelace?trk=foo', 'https://www.linkedin.com/in/ada-lovelace'), ('https://www.linkedin.com/pub/ada-lovelace', 'https://www.linkedin.com/in/ada-lovelace')])`
- `test_invalid_profile_urls_are_rejected` (public_function, line 221) — via `pytest.mark.parametrize('url', ['', '   ', 'https://www.linkedin.com/company/analytical', 'https://www.linkedin.com/jobs/view/12345', 'https://www.linkedin.com/posts/ada', 'https://example.com/in/ada-lovelace', 'https://www.linkedin.com/in/', 'https://www.linkedin.com/in/a', 'not a url at all', 'https://www.linkedin.com/in/ada lovelace'])`
- `test_duplicate_profile_urls_are_removed` (public_function, line 225)
- `test_a_permitted_result_page_yields_the_profile_urls` (public_function, line 243)
- `test_an_empty_result_page_yields_no_records` (public_function, line 253)
- `test_the_result_title_carries_the_professional_facts` (public_function, line 258)
- `test_the_at_and_at_sign_forms_are_both_understood` (public_function, line 265)
- `test_a_title_without_a_name_yields_no_facts` (public_function, line 272)
- `test_international_names_survive_the_parser` (public_function, line 278)
- `test_a_snippet_may_expose_an_explicit_location` (public_function, line 284)
- `test_employee_counts_are_read_from_a_public_page` (public_function, line 309) — via `pytest.mark.parametrize('text,expected', [('7,348 (2024)', (7348, None, None)), ('1200', (1200, None, None)), ('51-200', (None, 51, 200)), ('51 - 200 employees', (None, 51, 200)), ('100 to 200', (None, 100, 200)), ('unknown', (None, None, None)), ('', (None, None, None))])`
- `test_the_wikipedia_infobox_supplies_the_company_facts` (public_function, line 313)
- `test_a_page_without_an_infobox_states_no_size` (public_function, line 323)
- `test_a_403_is_a_permanent_refusal` (public_function, line 334)
- `test_a_404_is_a_protocol_error` (public_function, line 340)
- `test_a_429_is_a_rate_limit` (public_function, line 346)
- `test_a_5xx_is_a_transient_error` (public_function, line 352)
- `test_the_index_protection_page_is_a_soft_refusal` (public_function, line 358)
- `test_a_persistent_protection_page_is_reported_as_blocked` (public_function, line 375)
- `test_a_permanent_refusal_is_never_retried` (public_function, line 390)
- `test_robots_disallow_a_path` (public_function, line 404)
- `test_robots_allow_a_path` (public_function, line 418)
- `test_a_host_without_robots_is_not_restricted` (public_function, line 429)
- `test_a_blocked_path_is_never_fetched` (public_function, line 439)
- `test_a_page_of_results_becomes_contact_records` (public_function, line 474)
- `test_a_record_without_a_name_is_kept_as_a_candidate` (public_function, line 488)
- `test_the_query_text_restricts_the_result_to_profile_urls` (public_function, line 502)
- `test_the_company_site_channel_reads_the_links_a_company_publishes` (public_function, line 510)
- `test_the_enrichment_of_a_person_is_a_no_op` (public_function, line 530)
- `test_the_company_site_query_text_names_the_company` (public_function, line 535)
- `test_a_company_page_is_one_page_of_the_company_channel` (public_function, line 541)
- `test_the_company_website_is_resolved_from_the_public_article` (public_function, line 548)
- `test_a_slug_is_never_looked_up_in_the_public_article_index` (public_function, line 562)
- `test_the_operator_assisted_backend_reads_saved_result_pages` (public_function, line 577)
- `test_the_operator_assisted_backend_reports_a_missing_directory` (public_function, line 588)
- `test_the_company_enrichment_uses_the_public_article` (public_function, line 596)
- `test_an_employer_without_public_size_evidence_stays_unknown` (public_function, line 613)
- `test_a_link_label_is_not_a_name` (public_function, line 621)
- `test_a_phrase_is_not_a_role` (public_function, line 632)
- `test_a_link_label_is_never_stored_as_a_name` (public_function, line 641) — via `pytest.mark.django_db`
- `test_a_stored_link_label_is_cleared_on_the_next_sighting` (public_function, line 667) — via `pytest.mark.django_db`
- `test_a_phrase_is_not_a_persona` (public_function, line 694) — via `pytest.mark.django_db`
- `test_the_records_are_persisted_with_provenance_and_are_idempotent` (public_function, line 708) — via `pytest.mark.django_db`
- `test_a_contact_without_a_name_is_stored_and_queued_for_review` (public_function, line 731) — via `pytest.mark.django_db`
- `test_a_suppressed_contact_is_never_stored` (public_function, line 759) — via `pytest.mark.django_db`
- `test_a_contact_of_an_unknown_size_company_is_not_eligible` (public_function, line 783) — via `pytest.mark.django_db`
- `test_the_eligible_query_set_agrees_with_the_property` (public_function, line 799) — via `pytest.mark.django_db`
- `test_the_company_size_boundaries` (public_function, line 822) — via `pytest.mark.django_db,pytest.mark.parametrize('employees,expected_eligible', [(49, False), (50, True), (5000, True), (5001, False)])`
- `test_a_failed_transaction_leaves_no_half_written_contact` (public_function, line 840) — via `pytest.mark.django_db`
- `test_a_run_stops_at_the_record_budget` (public_function, line 879) — via `pytest.mark.django_db`
- `test_an_interrupted_run_is_resumed_and_does_not_duplicate` (public_function, line 901) — via `pytest.mark.django_db`
- `test_a_blocked_source_is_recorded_as_blocked` (public_function, line 932) — via `pytest.mark.django_db`
- `test_the_export_contains_no_email_or_phone_column` (public_function, line 955) — via `pytest.mark.django_db`
- `test_the_exported_files_match_the_database` (public_function, line 966) — via `pytest.mark.django_db`

## Classes

- `FakeResponse` (line 93) — A minimal stand-in for a ``requests`` response.
  - methods: `__init__`, `content`
- `FakeSession` (line 107) — A session that answers from a table of canned responses.
  - methods: `__init__`, `get`
- `FakeFetcher` (line 124) — A fetcher stub that returns prepared outcomes.
  - methods: `__init__`, `get`

## Functions

- `make_adapter(responses=None, **config)` (line 143)
- `test_the_apollo_adapter_is_gone()` (line 166)
- `test_the_web_discovery_adapter_is_registered()` (line 171)
- `test_no_apollo_module_is_importable()` (line 180)
- `test_valid_profile_urls_are_canonicalised(url, expected)` (line 202)
- `test_invalid_profile_urls_are_rejected(url)` (line 221)
- `test_duplicate_profile_urls_are_removed()` (line 225)
- `test_a_permitted_result_page_yields_the_profile_urls()` (line 243)
- `test_an_empty_result_page_yields_no_records()` (line 253)
- `test_the_result_title_carries_the_professional_facts()` (line 258)
- `test_the_at_and_at_sign_forms_are_both_understood()` (line 265)
- `test_a_title_without_a_name_yields_no_facts()` (line 272)
- `test_international_names_survive_the_parser()` (line 278)
- `test_a_snippet_may_expose_an_explicit_location()` (line 284)
- `test_employee_counts_are_read_from_a_public_page(text, expected)` (line 309)
- `test_the_wikipedia_infobox_supplies_the_company_facts()` (line 313)
- `test_a_page_without_an_infobox_states_no_size()` (line 323)
- `test_a_403_is_a_permanent_refusal()` (line 334)
- `test_a_404_is_a_protocol_error()` (line 340)
- `test_a_429_is_a_rate_limit()` (line 346)
- `test_a_5xx_is_a_transient_error()` (line 352)
- `test_the_index_protection_page_is_a_soft_refusal()` (line 358) — One access-protection page is a throttle, not a closed door. The index asked this client to slow down. The request is reported as a soft refusal so the caller can back off - the announced identity is…
- `test_a_persistent_protection_page_is_reported_as_blocked()` (line 375) — When the refusals persist the source is reported as blocked.
- `test_a_permanent_refusal_is_never_retried()` (line 390)
- `test_robots_disallow_a_path(monkeypatch)` (line 404)
- `test_robots_allow_a_path(monkeypatch)` (line 418)
- `test_a_host_without_robots_is_not_restricted()` (line 429)
- `test_a_blocked_path_is_never_fetched()` (line 439)
- `_query(**filters)` (line 460)
- `test_a_page_of_results_becomes_contact_records()` (line 474)
- `test_a_record_without_a_name_is_kept_as_a_candidate()` (line 488)
- `test_the_query_text_restricts_the_result_to_profile_urls()` (line 502)
- `test_the_company_site_channel_reads_the_links_a_company_publishes()` (line 510)
- `test_the_enrichment_of_a_person_is_a_no_op()` (line 530)
- `test_the_company_site_query_text_names_the_company()` (line 535)
- `test_a_company_page_is_one_page_of_the_company_channel()` (line 541)
- `test_the_company_website_is_resolved_from_the_public_article()` (line 548)
- `test_a_slug_is_never_looked_up_in_the_public_article_index()` (line 562) — A slug would too easily resolve to a different employer.
- `test_the_operator_assisted_backend_reads_saved_result_pages(tmp_path)` (line 577)
- `test_the_operator_assisted_backend_reports_a_missing_directory(tmp_path)` (line 588)
- `test_the_company_enrichment_uses_the_public_article()` (line 596)
- `test_an_employer_without_public_size_evidence_stays_unknown()` (line 613)
- `test_a_link_label_is_not_a_name()` (line 621)
- `test_a_phrase_is_not_a_role()` (line 632)
- `test_a_link_label_is_never_stored_as_a_name()` (line 641)
- `test_a_stored_link_label_is_cleared_on_the_next_sighting()` (line 667)
- `test_a_phrase_is_not_a_persona()` (line 694)
- `test_the_records_are_persisted_with_provenance_and_are_idempotent()` (line 708)
- `test_a_contact_without_a_name_is_stored_and_queued_for_review()` (line 731)
- `test_a_suppressed_contact_is_never_stored()` (line 759)
- `test_a_contact_of_an_unknown_size_company_is_not_eligible()` (line 783)
- `test_the_eligible_query_set_agrees_with_the_property()` (line 799)
- `test_the_company_size_boundaries(employees, expected_eligible)` (line 822)
- `test_a_failed_transaction_leaves_no_half_written_contact()` (line 840)
- `test_a_run_stops_at_the_record_budget()` (line 879)
- `test_an_interrupted_run_is_resumed_and_does_not_duplicate()` (line 901)
- `test_a_blocked_source_is_recorded_as_blocked()` (line 932)
- `test_the_export_contains_no_email_or_phone_column()` (line 955)
- `test_the_exported_files_match_the_database(tmp_path)` (line 966)

## Imports (first-party)

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__exports|apps/leadgen/exports.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `static_import`
- [[apps__leadgen__queries|apps/leadgen/queries.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__registry|apps/leadgen/sources/registry.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`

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

