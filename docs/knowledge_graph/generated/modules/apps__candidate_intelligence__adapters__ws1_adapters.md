---
kind: source-module
source_path: apps/candidate_intelligence/adapters/ws1_adapters.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 10ab9335c6c17de13c8d7069f7a96b310fd80e1a48d94050f262b16e5c44056d
---

# apps/candidate_intelligence/adapters/ws1_adapters.py

> Candidate Intelligence — WS1 Integration Adapters. Adapters for consuming JobContext and ClassifiedQuestion from Workstream 1.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/adapters/ws1_adapters.py` (sha256 `10ab9335c6c17de1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/adapters/ws1_adapters.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 28665 bytes |
| Source sha256 | `10ab9335c6c17de13c8d7069f7a96b310fd80e1a48d94050f262b16e5c44056d` |

## Entry points

- `AnswerTypeWS1` (public_class, line 23)
- `ClassifiedQuestion` (public_class, line 33)
- `ClassifiedQuestionCollection` (public_class, line 51)
- `JobContextAdapter` (public_class, line 63)
- `ClassifiedQuestionAdapter` (public_class, line 195)
- `VerifiedAnswerAdapter` (public_class, line 241)
- `JobContextFixtureAdapter` (public_class, line 285)
- `ClassifiedQuestionFixtureAdapter` (public_class, line 499)
- `negotiate_version` (public_function, line 663)
- `check_job_context_compatibility` (public_function, line 673)
- `check_question_collection_compatibility` (public_function, line 680)

## Classes

- `AnswerTypeWS1` (line 23) — inherits str, Enum
- `ClassifiedQuestion` (line 33) — inherits BaseModel
- `ClassifiedQuestionCollection` (line 51) — inherits BaseModel
- `JobContextAdapter` (line 63) — Adapts WS1 JobContext for WS2 consumption.
  - methods: `__init__`, `_validate_version`, `get_required_skills`, `get_preferred_skills`, `get_all_skills`, `get_experience_requirements`, `get_location_requirements`, `get_legal_requirements`, `get_compensation`, `get_job_classification`, `get_company_info`, `get_role_info`, `to_summary_dict`, `is_minimal`, `get_warnings`
- `ClassifiedQuestionAdapter` (line 195) — Adapts WS1 ClassifiedQuestionCollection for WS2 consumption.
  - methods: `__init__`, `_validate_version`, `get_all_questions`, `get_questions_by_category`, `get_high_risk_questions`, `get_questions_needing_evidence`, `get_by_answer_type`, `get_select_questions`, `get_text_questions`, `get_question`, `get_canonical_ids`
- `VerifiedAnswerAdapter` (line 241) — Adapts WS2 GeneratedAnswer for WS1 form executor consumption.
  - methods: `to_form_executor_format`, `is_ready_for_submission`, `get_human_review_info`
- `JobContextFixtureAdapter` (line 285) — inherits JobContextAdapter — Fixture JobContext for development/testing.
  - methods: `create_backend_engineer_job`, `create_ai_engineer_job`, `create_fullstack_job`
- `ClassifiedQuestionFixtureAdapter` (line 499) — inherits ClassifiedQuestionAdapter — Fixture classified questions for development/testing.
  - methods: `create_standard_application`

## Functions

- `negotiate_version(consumer_version: str, producer_version: str)` (line 663) — Check if versions are compatible (same MAJOR).
- `check_job_context_compatibility(job_context: JobContext)` (line 673) — Check if JobContext is compatible with WS2.
- `check_question_collection_compatibility(collection: ClassifiedQuestionCollection)` (line 680) — Check if question collection is compatible with WS2.

## Imports (first-party)

- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_board_adapters|tests/test_board_adapters.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

