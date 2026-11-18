---
kind: source-module
source_path: apps/application_intelligence/questions/schemas.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: e951940e14039792f20461692881ef4c34e756c7f77f135d14b5bce192f2e2a9
---

# apps/application_intelligence/questions/schemas.py

> Pydantic schemas for Question Intelligence Engine. Canonical data models for structured question understanding and classification.

Generated structural note. Source file is authoritative: `apps/application_intelligence/questions/schemas.py` (sha256 `e951940e14039792…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/questions/schemas.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 15821 bytes |
| Source sha256 | `e951940e14039792f20461692881ef4c34e756c7f77f135d14b5bce192f2e2a9` |

## Entry points

- `QuestionCategory` (public_class, line 18)
- `QuestionSubcategory` (public_class, line 39)
- `AnswerType` (public_class, line 150)
- `QuestionCriticality` (public_class, line 172)
- `QuestionSource` (public_class, line 182)
- `ConfidenceLevel` (public_class, line 190)
- `QuestionOption` (public_class, line 202)
- `ExtractedQuestion` (public_class, line 212)
- `QuestionClassificationResult` (public_class, line 278)
- `QuestionSet` (public_class, line 288)
- `ProfileMapping` (public_class, line 322)

## Classes

- `QuestionCategory` (line 18) — inherits str, Enum — High-level question categories.
- `QuestionSubcategory` (line 39) — inherits str, Enum — Granular question subcategories.
- `AnswerType` (line 150) — inherits str, Enum — Expected answer type for the question.
- `QuestionCriticality` (line 172) — inherits str, Enum — How critical this question is for application.
- `QuestionSource` (line 182) — inherits str, Enum — Where the question came from.
- `ConfidenceLevel` (line 190) — inherits str, Enum — Classification confidence.
- `QuestionOption` (line 202) — inherits BaseModel — An option for select/radio/checkbox questions.
- `ExtractedQuestion` (line 212) — inherits BaseModel — A question extracted from an application form.
  - methods: `to_summary_dict`
- `QuestionClassificationResult` (line 278) — inherits BaseModel — Result of question classification with evidence.
- `QuestionSet` (line 288) — inherits BaseModel — A collection of questions from one application form.
  - methods: `get_by_category`, `get_by_subcategory`, `get_knockout_questions`, `get_required_questions`, `get_unclassified`
- `ProfileMapping` (line 322) — inherits BaseModel — Maps a question subcategory to profile fact keys.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__application_intelligence__init|apps/application_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__init|apps/application_intelligence/questions/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__classifier|apps/application_intelligence/questions/classifier.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__extractor|apps/application_intelligence/questions/extractor.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__normalizer|apps/application_intelligence/questions/normalizer.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

