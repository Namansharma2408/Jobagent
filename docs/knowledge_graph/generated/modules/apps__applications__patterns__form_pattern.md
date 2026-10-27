---
kind: source-module
source_path: apps/applications/patterns/form_pattern.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: af6df94d104fc9c5b5e50937209ec90f306f6095ff0a1b0a2fb10ca679e894fa
---

# apps/applications/patterns/form_pattern.py

Generated structural note. Source file is authoritative: `apps/applications/patterns/form_pattern.py` (sha256 `af6df94d104fc9c5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/patterns/form_pattern.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9877 bytes |
| Source sha256 | `af6df94d104fc9c5b5e50937209ec90f306f6095ff0a1b0a2fb10ca679e894fa` |

## Entry points

- `PatternStatus` (public_class, line 11)
- `PatternScope` (public_class, line 18)
- `FieldConcept` (public_class, line 25) — via `dataclass`
- `WorkflowStepPattern` (public_class, line 43) — via `dataclass`
- `FormPattern` (public_class, line 61) — via `dataclass`
- `PatternObservation` (public_class, line 244) — via `dataclass`

## Classes

- `PatternStatus` (line 11) — inherits str, Enum
- `PatternScope` (line 18) — inherits str, Enum
- `FieldConcept` (line 25)
  - methods: `to_dict`
- `WorkflowStepPattern` (line 43)
  - methods: `to_dict`
- `FormPattern` (line 61)
  - methods: `to_dict`, `from_dict`, `success_rate`, `is_healthy`, `should_promote`, `should_demote`, `record_success`, `record_failure`, `record_drift`, `_recalculate_confidence`, `promote`, `demote`
- `PatternObservation` (line 244)
  - methods: `to_dict`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__init|apps/applications/patterns/__init__.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__applications__patterns__matcher|apps/applications/patterns/matcher.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `name_heuristic`
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

