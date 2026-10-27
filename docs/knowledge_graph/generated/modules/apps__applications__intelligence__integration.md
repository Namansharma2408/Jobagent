---
kind: source-module
source_path: apps/applications/intelligence/integration.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: ff25a8950ba2d569049e08de0748795d1081a3d2b9003ee80630e4cfeb9e7dea
---

# apps/applications/intelligence/integration.py

Generated structural note. Source file is authoritative: `apps/applications/intelligence/integration.py` (sha256 `ff25a8950ba2d569…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/integration.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 14826 bytes |
| Source sha256 | `ff25a8950ba2d569049e08de0748795d1081a3d2b9003ee80630e4cfeb9e7dea` |

## Entry points

- `ApplicationIntelligenceContext` (public_class, line 40) — via `dataclass`
- `ApplicationIntelligence` (public_class, line 112)
- `get_application_intelligence` (public_function, line 432)

## Classes

- `ApplicationIntelligenceContext` (line 40)
  - methods: `transition_workflow`, `record_step`, `record_transition`, `complete`
- `ApplicationIntelligence` (line 112)
  - methods: `__init__`, `start_application`, `on_job_opened`, `on_easy_apply_detected`, `on_application_opening`, `on_form_detected`, `on_form_processing`, `on_next_transition`, `on_review`, `on_submit_ready`, `on_submission_attempted`, `on_confirmed`, `on_needs_review`, `on_blocked`, `on_failed`, `record_outcome`, `get_hints`, `get_workflow_history`, `_emit_event`, `get_stats`, `shutdown`

## Functions

- `get_application_intelligence(storage_path: str='data/form_patterns.json', config: LearningConfig | None=None, enabled: bool=True)` (line 432)

## Imports (first-party)

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`
- [[apps__applications__intelligence__workflow_state|apps/applications/intelligence/workflow_state.py]] — evidence: `static_import`
- [[apps__applications__patterns__form_pattern|apps/applications/patterns/form_pattern.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__applications__patterns__matcher|apps/applications/patterns/matcher.py]] — evidence: `static_import`
- [[apps__applications__patterns__workflow_pattern|apps/applications/patterns/workflow_pattern.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/form_patterns.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

