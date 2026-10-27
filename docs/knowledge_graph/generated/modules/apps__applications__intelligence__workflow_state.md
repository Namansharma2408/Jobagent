---
kind: source-module
source_path: apps/applications/intelligence/workflow_state.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: e64035fbf08dbf3e5fe1fcd53543c4af0fd16ab0f036b1bab26ff31eaec8a72f
---

# apps/applications/intelligence/workflow_state.py

Generated structural note. Source file is authoritative: `apps/applications/intelligence/workflow_state.py` (sha256 `e64035fbf08dbf3e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/workflow_state.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6886 bytes |
| Source sha256 | `e64035fbf08dbf3e5fe1fcd53543c4af0fd16ab0f036b1bab26ff31eaec8a72f` |

## Entry points

- `ApplicationWorkflowState` (public_class, line 9)
- `StateTransition` (public_class, line 73) — via `dataclass`
- `ApplicationWorkflowHistory` (public_class, line 93) — via `dataclass`
- `WorkflowStateTracker` (public_class, line 175)

## Classes

- `ApplicationWorkflowState` (line 9) — inherits str, Enum
- `StateTransition` (line 73)
  - methods: `to_dict`
- `ApplicationWorkflowHistory` (line 93)
  - methods: `add_transition`, `end`, `is_terminal`, `is_success`, `needs_review`, `is_failure`, `is_skipped`, `get_duration_ms`, `get_state_path`, `to_dict`
- `WorkflowStateTracker` (line 175)
  - methods: `__init__`, `transition`, `complete`, `get_history`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__intelligence__init|apps/applications/intelligence/__init__.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__workflow_pattern|apps/applications/patterns/workflow_pattern.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_discovery_state|tests/test_discovery_state.py]] — evidence: `name_heuristic`
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`
- [[tests__test_state_machine|tests/test_state_machine.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

