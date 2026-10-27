---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# Testing map

Which tests exist, how they are selected, and which ones to run for a
change in a given subsystem.

The authoritative version of the profile rules lives in `docs/testing.md`
and `pytest.ini`. This note maps them onto the subsystems.

## Profiles

| Profile | Command | Marker | Typical cost |
| --- | --- | --- | --- |
| fast | `make test-fast` | `not (soak or e2e or integration)` | ~12 s |
| contract | `make test-contract` | `contract` | seconds |
| integration | `make test-integration` | `integration` | tens of seconds |
| e2e | `make test-e2e` | `e2e` | ~1–2 min |
| soak | `make test-soak` | `soak` | ~40 min |
| full | `make test-full` | (none) | ~36 min |

```bash
source venv/bin/activate
make test-fast
make lint          # ruff check .
```

**A green `fast` profile is never proof that the whole suite passes.**
`docs/testing.md` is explicit about this; the slow soak coverage is
retained on purpose and must not be removed to save time.

Marker assignment is centralised in `tests/conftest.py::pytest_collection_modifyitems`
and is deliberately conservative: an unmarked test still runs in `fast`.

## Which profile covers what

| Marker | Test files |
| --- | --- |
| `soak` | `test_soak.py`, `test_recovery_verification.py` |
| `e2e` | `test_browser_manager.py`, `test_application_*.py`, `test_upload_validation.py`, `test_failure_injection.py`, `test_form_engine_fixes.py`, `test_people_connect_*.py`, `test_wellfound_live_*.py`, `test_people_cli.py` |
| `integration` | `test_discovery_*.py`, `test_leadgen_{cli,dedup,discovery,exports,outreach,pipeline,scoring}.py`, `test_ats_worker.py`, `test_health_transitions.py`, `test_pacing*.py`, `test_state_machine.py`, `test_database_graph.py`, `test_graph_migration.py`, `test_integration_flow.py`, `test_jobagent_throughput.py`, `test_scanner_bulk.py`, `test_needs_review_harvest.py`, `test_form_readiness.py`, `test_django_models.py`, `test_observability.py`, `test_opencode_provider.py`, `test_openrouter_provider.py`, `test_local_model_hybrid.py`, `test_external_applications.py`, `test_job_queue.py`, `test_question_ontology_compiler.py` |
| `contract` | `test_ats_*.py`, `test_ats_registry.py`, `test_board_adapters.py`, `test_boards_registry.py`, `test_source_registry.py`, `test_indeed_integration.py`, `test_leadgen_sources.py` |
| unmarked (fast) | everything else — unit tests and focused regressions |

## Subsystem → test mapping

The generated [[docs/knowledge_graph/generated/TESTS]] note lists, for every test file, the
first-party modules it imports. That mapping is derived from the AST and
is the strongest static signal available. The table below is the
curated, intent-level view.

| Subsystem | Primary tests | Profile |
| --- | --- | --- |
| Discovery engine | `test_discovery_engine.py`, `test_discovery_pipeline.py`, `test_discovery_identity.py`, `test_discovery_dedup.py`, `test_discovery_persistence.py`, `test_discovery_queue.py`, `test_discovery_state.py`, `test_discovery_concurrency.py` | integration |
| Source registry | `test_source_registry.py`, `test_ats_registry.py` | contract |
| ATS providers | `test_ats_greenhouse.py`, `test_ats_lever.py`, `test_ats_ashby.py`, `test_ats_indeed.py`, `test_ats_worker.py` | contract / integration |
| Board adapters | `test_board_adapters.py`, `test_boards_registry.py` | contract |
| LinkedIn | `test_linkedin_board.py`, `test_linkedin_discovery.py`, `test_linkedin_discovery_integration.py`, `test_linkedin_dom_fixtures.py` | contract / integration / e2e |
| Indeed | `test_indeed_integration.py`, `test_ats_indeed.py` | contract |
| Indeed browser discovery | `test_indeed_browser_discovery.py` | (unmarked — runs in `fast`) |
| Indeed discovery persistence | `test_indeed_discovery_persistence.py` | integration |
| Indeed card accounting | `test_indeed_card_accounting.py` | (unmarked — runs in `fast`) |
| Indeed application surface | `test_indeed_surface_observation.py` | (unmarked — runs in `fast`) |
| Approval ledger isolation | `test_approval_ledger_isolation.py` | (unmarked — runs in `fast`; the isolation fixture in `tests/conftest.py` is autouse for **every** test) |
| Career pages | `test_career_pages.py` | fast |
| Browser | `test_browser_manager.py`, `test_browser_profile_config.py` | e2e |
| Application lifecycle | `test_application_worker.py`, `test_application_dry_run.py`, `test_application_matrix.py`, `test_application_hardening.py`, `test_application_exploration.py` | e2e |
| Form engine | `test_form_engine_fixes.py`, `test_form_readiness.py`, `test_scanner_bulk.py`, `test_upload_validation.py` | integration / e2e |
| Pacing / retries | `test_pacing.py`, `test_pacing_integration.py`, `test_state_machine.py` | integration |
| Health / observability | `test_health_transitions.py`, `test_observability.py`, `test_failure_injection.py` | integration / e2e |
| Knowledge / truth | `test_truth_contract.py`, `test_phase10_facts_rules.py`, `test_question_ontology_compiler.py`, `test_local_model_hybrid.py` | integration |
| Profile facts | `test_profile_facts.py` | fast |
| External applications | `test_external_applications.py` | integration |
| Outreach | `test_outreach.py`, `test_people_*.py` | fast / e2e |
| Database / models | `test_django_models.py`, `test_database_graph.py`, `test_graph_migration.py` | integration |
| Wellfound DOM | `test_wellfound_dom_*.py`, `test_wellfound_hardening.py`, `test_wellfound_review_fixes.py` | fast |
| Knowledge graph | `test_knowledge_graph.py` | fast |
| Lead discovery | `test_leadgen_{personas,companies,geo,queries,validation}.py` | fast |
| Lead discovery (DB) | `test_leadgen_{cli,dedup,discovery,exports,outreach,pipeline,scoring}.py` | integration |
| Lead discovery (adapters) | `test_leadgen_sources.py` | contract |

## Choosing what to run

| Change | Minimum | Then |
| --- | --- | --- |
| A pure helper in `apps/forms/` | `make test-fast` | `make test-integration` |
| A discovery provider | `make test-contract` | `make test-integration` |
| The application agent or Easy Apply | `make test-fast` | `make test-e2e` |
| The state machine or the queue | `make test-integration` | `make test-full` |
| Anything touching pacing or retries | `make test-integration` | `make test-soak` (long) |
| A knowledge or truth-resolution change | `make test-fast` | `make test-integration` |
| The knowledge-graph tooling | `venv/bin/python -m pytest tests/test_knowledge_graph.py -q` | `make test-fast` |

## Knowledge-graph tests

`tests/test_knowledge_graph.py` is the regression suite for this vault.
It covers discovery of Python modules, import edges, symbol extraction,
test mapping, note-id uniqueness, link resolution, exclusion rules,
hash-based freshness detection, deleted-source detection, build
determinism, curated-note preservation, diagnostics for malformed
sources, the no-write guarantee of `check`, path-traversal rejection,
and the guarantee that the generator never launches a browser or submits
an application.

It lives in the `fast` profile (it is unmarked) so it runs on every
ordinary edit.

## Fixtures

- `tests/fixtures/` — HTML fixtures (LinkedIn cards, people-page
  structures). Read-only inputs, not generated output.
- `tests/forms/generated/` — a large generated fixture corpus. It is
  **excluded** from the knowledge-graph index (it is generated data, not
  source) but is still used by the form tests.
- `tests/form_results/` — runner output. Excluded from the index and
  git-ignored.
- `tests/fakes.py` — shared Playwright/Django fakes.

## Reporting results honestly

State the exact command and the exact result. Do not report the full
suite as passing unless `make test-full` actually ran. If only the fast
profile ran, say so.
