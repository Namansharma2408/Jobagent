---
kind: source-module
source_path: apps/outreach/people_store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 933811ed684739a12a125c6e77516cf49eb38106ac8a9eabc5404d766761b52f
---

# apps/outreach/people_store.py

> Persistent candidate store (sqlite) for the People-page workflow. Lives in the existing project database (data/jobagent.db by default) so we do NOT introduce a second database. Identity key is the canonical profile URL.

Generated structural note. Source file is authoritative: `apps/outreach/people_store.py` (sha256 `933811ed684739a1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/people_store.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 47079 bytes |
| Source sha256 | `933811ed684739a12a125c6e77516cf49eb38106ac8a9eabc5404d766761b52f` |

## Entry points

- `outstanding_statuses` (public_function, line 106)
- `InvalidCandidateTransition` (public_class, line 208)
- `PeopleCandidateStore` (public_class, line 216)

## Classes

- `InvalidCandidateTransition` (line 208) — inherits ValueError — Raised when a candidate status transition is not allowed.
- `PeopleCandidateStore` (line 216)
  - methods: `__init__`, `_connect`, `_migrate_columns`, `_ensure_schema_migrations`, `migration_status`, `_init`, `upsert_discovery`, `upsert_classification`, `set_status`, `record_observation_error`, `reopen_for_connection_state_verification`, `get`, `already_processed`, `counts_by_status`, `queue_counts_by_state`, `has_outstanding_work`, `candidates_by_status`, `get_outstanding`, `fetch_queue_batch`, `list_for_review`, `_record_manual_decision`, `resolve_candidate`, `skip_candidate`, `can_start_exploration`, `acquire_exploration_lock`, `release_exploration_lock`, `exploration_lock_state`, `validate_transition`, `safe_transition`, `reconciliation_report`

## Functions

- `outstanding_statuses()` (line 106) — Return the set of queue states that block a new exploration run.

## Data model

- SQL table `linkedin_people_candidates` created or referenced here.
- SQL table `people_exploration_lock` created or referenced here.
- SQL table `people_schema_migrations` created or referenced here.

## Imports (first-party)

- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`

## Dependents

- [[apps__company_intel__management__commands__company_intel_people|apps/company_intel/management/commands/company_intel_people.py]] — evidence: `static_import`
- [[apps__company_intel__orchestration|apps/company_intel/orchestration.py]] — evidence: `static_import`
- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[main|main.py]] — evidence: `static_import`
- [[supervisor|supervisor.py]] — evidence: `static_import`
- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `static_import`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `static_import`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `static_import`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `static_import`

## Related tests

- [[tests__test_company_intel_people|tests/test_company_intel_people.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `test_reference`
- [[tests__test_people_queue_gate|tests/test_people_queue_gate.py]] — evidence: `test_reference`
- [[tests__test_people_queue_processing|tests/test_people_queue_processing.py]] — evidence: `test_reference`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_linkedin|tests/test_wellfound_dom_linkedin.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_cli|tests/test_people_cli.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `name_heuristic`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`
- [[tests__test_people_parser|tests/test_people_parser.py]] — evidence: `name_heuristic`
- [[tests__test_people_ranking|tests/test_people_ranking.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

