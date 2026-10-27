---
kind: source-module
source_path: apps/applications/intelligence/form_fingerprint.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: ba8433fa46a62f4f384ebcbdcea32f1017ebaf2b47d4716bfeb8c5f0e07120cd
---

# apps/applications/intelligence/form_fingerprint.py

Generated structural note. Source file is authoritative: `apps/applications/intelligence/form_fingerprint.py` (sha256 `ba8433fa46a62f4f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/form_fingerprint.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8142 bytes |
| Source sha256 | `ba8433fa46a62f4f384ebcbdcea32f1017ebaf2b47d4716bfeb8c5f0e07120cd` |

## Entry points

- `ControlDistribution` (public_class, line 11) — via `dataclass`
- `QuestionCategoryDistribution` (public_class, line 62) — via `dataclass`
- `FormFingerprint` (public_class, line 124) — via `dataclass`
- `compute_form_fingerprint` (public_function, line 190)

## Classes

- `ControlDistribution` (line 11)
  - methods: `from_fields`, `to_dict`, `total`, `control_types_present`
- `QuestionCategoryDistribution` (line 62)
  - methods: `from_fields`, `to_dict`, `categories_present`
- `FormFingerprint` (line 124)
  - methods: `required_ratio`, `complexity_score`, `to_dict`, `similarity_signature`

## Functions

- `compute_form_fingerprint(snapshot, step_count: int=1, has_review: bool=False, has_submit: bool=False)` (line 190)

## Imports (first-party)

- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__init|apps/applications/intelligence/__init__.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__patterns__form_pattern|apps/applications/patterns/form_pattern.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__applications__patterns__matcher|apps/applications/patterns/matcher.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_form_readiness|tests/test_form_readiness.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

