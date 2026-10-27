---
kind: source-module
source_path: apps/pacing/state_machine.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: pacing
language: python
extraction: exact
sha256: e558c3d505a41e17906bee34e7e2c9609d98a4843903e2cf24d52320fffd3853
---

# apps/pacing/state_machine.py

> Explicit application state machine.

Generated structural note. Source file is authoritative: `apps/pacing/state_machine.py` (sha256 `e558c3d505a41e17…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/pacing/state_machine.py` |
| Subsystem | `pacing` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4206 bytes |
| Source sha256 | `e558c3d505a41e17906bee34e7e2c9609d98a4843903e2cf24d52320fffd3853` |

## Entry points

- `ApplicationState` (public_class, line 8)
- `InvalidTransitionError` (public_class, line 126)
- `can_transition` (public_function, line 130)
- `transition` (public_function, line 136)

## Classes

- `ApplicationState` (line 8) — inherits str, Enum
- `InvalidTransitionError` (line 126) — inherits ValueError

## Functions

- `can_transition(source: ApplicationState, target: ApplicationState)` (line 130)
- `transition(source: ApplicationState, target: ApplicationState)` (line 136)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__application_dry_run|apps/applications/management/commands/application_dry_run.py]] — evidence: `static_import`
- [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]] — evidence: `static_import`
- [[apps__applications__management__commands__explore_applications|apps/applications/management/commands/explore_applications.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__discovery__ats__worker|apps/discovery/ats/worker.py]] — evidence: `static_import`
- [[apps__discovery__management__commands__job_pipeline|apps/discovery/management/commands/job_pipeline.py]] — evidence: `static_import`
- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`
- [[apps__discovery__queue|apps/discovery/queue.py]] — evidence: `static_import`
- [[apps__discovery__service|apps/discovery/service.py]] — evidence: `static_import`
- [[apps__wellfound_dom__orchestrator|apps/wellfound_dom/orchestrator.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `static_import`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `static_import`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `static_import`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `static_import`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `static_import`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `static_import`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `static_import`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `static_import`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `static_import`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `static_import`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `static_import`
- [[tests__test_state_machine|tests/test_state_machine.py]] — evidence: `static_import`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `test_reference`
- [[tests__test_approval_ledger_isolation|tests/test_approval_ledger_isolation.py]] — evidence: `test_reference`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `test_reference`
- [[tests__test_discovery_dedup|tests/test_discovery_dedup.py]] — evidence: `test_reference`
- [[tests__test_discovery_engine|tests/test_discovery_engine.py]] — evidence: `test_reference`
- [[tests__test_discovery_pipeline|tests/test_discovery_pipeline.py]] — evidence: `test_reference`
- [[tests__test_discovery_queue|tests/test_discovery_queue.py]] — evidence: `test_reference`
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `test_reference`
- [[tests__test_job_queue|tests/test_job_queue.py]] — evidence: `test_reference`
- [[tests__test_knowledge_graph|tests/test_knowledge_graph.py]] — evidence: `test_reference`
- [[tests__test_pacing|tests/test_pacing.py]] — evidence: `test_reference`
- [[tests__test_state_machine|tests/test_state_machine.py]] — evidence: `test_reference`
- [[tests__test_wellfound_dom_orchestrator|tests/test_wellfound_dom_orchestrator.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

