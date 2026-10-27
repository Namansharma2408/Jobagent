---
kind: source-module
source_path: apps/applications/patterns/workflow_pattern.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: eb8b35b4272a130754fa3364553969cfeae2abedbd5a298837681a9f843612cc
---

# apps/applications/patterns/workflow_pattern.py

Generated structural note. Source file is authoritative: `apps/applications/patterns/workflow_pattern.py` (sha256 `eb8b35b4272a1307…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/patterns/workflow_pattern.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11872 bytes |
| Source sha256 | `eb8b35b4272a130754fa3364553969cfeae2abedbd5a298837681a9f843612cc` |

## Entry points

- `TransitionType` (public_class, line 11)
- `ReviewPatternType` (public_class, line 20)
- `WorkflowTransition` (public_class, line 28) — via `dataclass`
- `WorkflowStepDetail` (public_class, line 50) — via `dataclass`
- `WorkflowPattern` (public_class, line 74) — via `dataclass`
- `WorkflowPatternMatch` (public_class, line 135) — via `dataclass`
- `WorkflowPatternTracker` (public_class, line 142)

## Classes

- `TransitionType` (line 11) — inherits str, Enum
- `ReviewPatternType` (line 20) — inherits str, Enum
- `WorkflowTransition` (line 28)
  - methods: `to_dict`
- `WorkflowStepDetail` (line 50)
  - methods: `to_dict`
- `WorkflowPattern` (line 74)
  - methods: `to_dict`, `from_dict`, `get_expected_transitions`, `get_common_review_step`
- `WorkflowPatternMatch` (line 135)
- `WorkflowPatternTracker` (line 142)
  - methods: `__init__`, `start_workflow`, `record_step`, `record_transition`, `complete_workflow`, `_determine_review_pattern`, `_find_matching_pattern`, `match_workflow`, `get_patterns`, `get_stats`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__workflow_state|apps/applications/intelligence/workflow_state.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__init|apps/applications/patterns/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_workflow|tests/test_people_workflow.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

