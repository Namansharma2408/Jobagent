---
kind: source-module
source_path: apps/application_intelligence/questions/extractor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 2bb4f33ab5c42e4cc1b0e9ada5e70f35b61cdd426a17a3f68aac491f2f59914e
---

# apps/application_intelligence/questions/extractor.py

> Question Extractor - extracts and structures questions from application forms. Reuses the existing form scanner infrastructure to extract questions, then normalizes and enriches them for the question intelligence engine.

Generated structural note. Source file is authoritative: `apps/application_intelligence/questions/extractor.py` (sha256 `2bb4f33ab5c42e4c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/questions/extractor.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 34286 bytes |
| Source sha256 | `2bb4f33ab5c42e4cc1b0e9ada5e70f35b61cdd426a17a3f68aac491f2f59914e` |

## Entry points

- `ExtractionResult` (public_class, line 42) — via `dataclass`
- `QuestionExtractor` (public_class, line 50)
- `extract_questions_from_page` (public_function, line 687)

## Classes

- `ExtractionResult` (line 42) — Result of question extraction.
- `QuestionExtractor` (line 50) — Extracts questions from application forms using the existing scanner.
  - methods: `__init__`, `extract_from_page`, `extract_from_snapshot`, `_convert_form_fields`, `_convert_field`, `_field_kind_to_answer_type`, `_classify_question`, `_profile_key_to_subcategory`, `_subcategory_to_category`, `_keyword_classify`, `_determine_criticality`, `_get_profile_mapping`, `_convert_options`, `_identify_knockout_values`, `_build_validation_rules`, `_generate_question_id`, `_generate_form_id`

## Functions

- `extract_questions_from_page(page: Page, form_id: str='', page_url: str='')` (line 687) — Convenience function to extract questions from a page.

## Imports (first-party)

- [[apps__application_intelligence__questions__schemas|apps/application_intelligence/questions/schemas.py]] — evidence: `static_import`
- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__scanner|apps/forms/scanner.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__questions__init|apps/application_intelligence/questions/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

