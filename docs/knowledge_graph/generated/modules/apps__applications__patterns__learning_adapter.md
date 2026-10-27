---
kind: source-module
source_path: apps/applications/patterns/learning_adapter.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 0ed6a220e1aa04312eb4fe44bc6479d21b02bf60b495bde0cfcaa0366361fa43
---

# apps/applications/patterns/learning_adapter.py

Generated structural note. Source file is authoritative: `apps/applications/patterns/learning_adapter.py` (sha256 `0ed6a220e1aa0431…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/patterns/learning_adapter.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20186 bytes |
| Source sha256 | `0ed6a220e1aa04312eb4fe44bc6479d21b02bf60b495bde0cfcaa0366361fa43` |

## Entry points

- `LearningConfig` (public_class, line 31) — via `dataclass`
- `PatternLearningAdapter` (public_class, line 44)

## Classes

- `LearningConfig` (line 31)
- `PatternLearningAdapter` (line 44)
  - methods: `__init__`, `_load`, `save`, `record_form_observation`, `record_form_outcome`, `record_pattern_mismatch`, `_extract_field_concepts`, `_extract_entity_from_concept`, `_extract_workflow_shape`, `_check_and_learn_new_pattern`, `_update_company_stats`, `_update_role_stats`, `_prune_observations`, `_evict_stale_patterns`, `_emit_event`, `get_learning_stats`, `get_hot_patterns`, `get_problematic_patterns`, `explain_match`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`
- [[apps__applications__patterns__form_pattern|apps/applications/patterns/form_pattern.py]] — evidence: `static_import`
- [[apps__applications__patterns__matcher|apps/applications/patterns/matcher.py]] — evidence: `static_import`
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__observability__integration|apps/observability/integration.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__init|apps/applications/patterns/__init__.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/form_patterns.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

