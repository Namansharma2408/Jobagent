---
kind: source-module
source_path: apps/application_intelligence/questions/normalizer.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 7eaee9a4aeb1ced27c6fa2849b12b1a55ab9a5ce2b265cc4c0cf6c8a30d98251
---

# apps/application_intelligence/questions/normalizer.py

> Question Normalizer - normalizes and enriches extracted questions. Takes raw extracted questions and normalizes them for consistent classification, deduplication, and profile mapping.

Generated structural note. Source file is authoritative: `apps/application_intelligence/questions/normalizer.py` (sha256 `7eaee9a4aeb1ced2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/questions/normalizer.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 16128 bytes |
| Source sha256 | `7eaee9a4aeb1ced27c6fa2849b12b1a55ab9a5ce2b265cc4c0cf6c8a30d98251` |

## Entry points

- `NormalizationResult` (public_class, line 27) — via `dataclass`
- `QuestionNormalizer` (public_class, line 34)
- `normalize_question_set` (public_function, line 413)

## Classes

- `NormalizationResult` (line 27) — Result of question normalization.
- `QuestionNormalizer` (line 34) — Normalizes and enriches extracted questions.
  - methods: `__init__`, `normalize`, `_normalize_question`, `_clean_question_text`, `_normalize_options`, `_clean_option_label`, `_clean_option_value`, `_normalize_answer_type`, `_build_validation_rules`, `_reclassify`, `_get_profile_mapping`, `_merge_questions`

## Functions

- `normalize_question_set(question_set: QuestionSet)` (line 413) — Convenience function to normalize a question set.

## Imports (first-party)

- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__schemas|apps/application_intelligence/questions/schemas.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__questions__init|apps/application_intelligence/questions/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

