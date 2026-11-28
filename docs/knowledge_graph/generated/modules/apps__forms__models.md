---
kind: source-module
source_path: apps/forms/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: 3172a0d609d98b92d74c87c88bb07db5e2db7e1e4d0107b744228e56de310b9a
---

# apps/forms/models.py

Generated structural note. Source file is authoritative: `apps/forms/models.py` (sha256 `3172a0d609d98b92…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/models.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1733 bytes |
| Source sha256 | `3172a0d609d98b92d74c87c88bb07db5e2db7e1e4d0107b744228e56de310b9a` |

## Entry points

- `FieldKind` (public_class, line 8)
- `ResolutionSource` (public_class, line 24)
- `FormOption` (public_class, line 34) — via `dataclass(frozen=True)`
- `LocatorSpec` (public_class, line 41) — via `dataclass(frozen=True)`
- `FormField` (public_class, line 47) — via `dataclass`
- `PhoneGroup` (public_class, line 73) — via `dataclass`
- `FormSnapshot` (public_class, line 79) — via `dataclass`
- `Resolution` (public_class, line 86) — via `dataclass`

## Classes

- `FieldKind` (line 8) — inherits str, Enum
- `ResolutionSource` (line 24) — inherits str, Enum
- `FormOption` (line 34)
- `LocatorSpec` (line 41)
- `FormField` (line 47)
  - methods: `actionable`
- `PhoneGroup` (line 73)
- `FormSnapshot` (line 79)
- `Resolution` (line 86)

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__applications__exploration__runner|apps/applications/exploration/runner.py]] — evidence: `static_import`
- [[apps__applications__exploration__schema|apps/applications/exploration/schema.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__init|apps/forms/__init__.py]] — evidence: `static_import`
- [[apps__forms__classifier|apps/forms/classifier.py]] — evidence: `static_import`
- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__country_resolver|apps/forms/country_resolver.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__engine|apps/forms/engine.py]] — evidence: `static_import`
- [[apps__forms__executor|apps/forms/executor.py]] — evidence: `static_import`
- [[apps__forms__phone|apps/forms/phone.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`
- [[apps__forms__validator|apps/forms/validator.py]] — evidence: `static_import`
- [[apps__forms__verifier|apps/forms/verifier.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `static_import`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `static_import`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `static_import`
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `static_import`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `test_reference`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `test_reference`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`
- [[tests__test_question_intents|tests/test_question_intents.py]] — evidence: `test_reference`
- [[tests__test_resume_tailoring|tests/test_resume_tailoring.py]] — evidence: `test_reference`
- [[tests__test_scanner_bulk|tests/test_scanner_bulk.py]] — evidence: `test_reference`
- [[tests__test_selective_apply|tests/test_selective_apply.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

