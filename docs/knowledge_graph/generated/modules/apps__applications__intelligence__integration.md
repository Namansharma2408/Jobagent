---
kind: source-module
source_path: apps/applications/intelligence/integration.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 11869d290fa5abafa621ac1cd06b8e9b6e7f8f7687ccabd6248d7d2f09da32db
---

# apps/applications/intelligence/integration.py

> Application Intelligence Integration - ties JD and Question intelligence into the application workflow. This module provides the main integration point for the Application Intelligence Engine, connecting it with the existing DeterministicApplicationAgent workflow.

Generated structural note. Source file is authoritative: `apps/applications/intelligence/integration.py` (sha256 `11869d290fa5abaf…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/integration.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 44933 bytes |
| Source sha256 | `11869d290fa5abafa621ac1cd06b8e9b6e7f8f7687ccabd6248d7d2f09da32db` |

## Entry points

- `FormDetectionInput` (public_class, line 96) — via `dataclass`
- `FormDetectionOutput` (public_class, line 110) — via `dataclass`
- `CandidateAnswerInput` (public_class, line 121) — via `dataclass`
- `ValidatedAnswer` (public_class, line 129) — via `dataclass`
- `extract_job_description_from_page` (public_function, line 144)
- `classify_questions_with_job_context` (public_function, line 458)
- `ApplicationIntelligenceContext` (public_class, line 481) — via `dataclass`
- `ApplicationIntelligenceEngine` (public_class, line 523)
- `get_application_intelligence` (public_function, line 1086)
- `reset_application_intelligence` (public_function, line 1106)
- `extract_job_intelligence` (public_function, line 1120)
- `extract_question_intelligence` (public_function, line 1152)

## Classes

- `FormDetectionInput` (line 96) — Typed input for form detection - replaces ad-hoc arguments.
- `FormDetectionOutput` (line 110) — Typed output for form detection - replaces dict return.
- `CandidateAnswerInput` (line 121) — Input for candidate answer generation.
- `ValidatedAnswer` (line 129) — Validated answer ready for form filling.
- `ApplicationIntelligenceContext` (line 481) — Runtime context for an application with intelligence data.
- `ApplicationIntelligenceEngine` (line 523) — Main engine for Application Intelligence - orchestrates JD and Question intelligence.
  - methods: `__init__`, `start_application`, `on_job_opened`, `on_easy_apply_detected`, `on_form_detected`, `_merge_question_sets`, `generate_candidate_answers`, `map_answers_to_form_controls`, `_questions_match`, `on_form_processing`, `on_blocked`, `on_needs_review`, `on_review`, `on_next_transition`, `record_outcome`, `on_form_processing`, `on_blocked`, `record_outcome`, `_extract_job_description`, `_generate_form_hints`, `_get_transformer`

## Functions

- `_get_job_intelligence()` (line 19)
- `_get_question_intelligence()` (line 45)
- `_get_job_classification()` (line 75)
- `_get_candidate_intelligence()` (line 79)
- `extract_job_description_from_page(page: Page)` (line 144) — Extract job description and metadata from a job page. Returns dict with: title, company, location, description, raw_text, url, extracted_at Supports multiple ATS layouts (LinkedIn, Greenhouse, Lever,…
- `_extract_linkedin_jd(page: Page)` (line 207) — Extract JD from LinkedIn job page.
- `_extract_greenhouse_jd(page: Page)` (line 301) — Extract JD from Greenhouse-hosted job page (often in iframe).
- `_extract_lever_jd(page: Page)` (line 366) — Extract JD from Lever-hosted job page.
- `_extract_generic_jd(page: Page)` (line 416) — Generic JD extraction fallback.
- `classify_questions_with_job_context(question_set: Any, job_context: Any, ollama_model: str='qwen3.5:9b', ollama_base_url: str='http://127.0.0.1:11434', enable_llm: bool=False)` (line 458) — Classify questions using JobContext for context-aware classification.
- `get_application_intelligence(ollama_model: str='qwen3.5:9b', ollama_base_url: str='http://127.0.0.1:11434', ollama_timeout: float=120.0, enable_llm: bool=False, confidence_threshold: float=0.6)` (line 1086) — Get or create the global Application Intelligence Engine.
- `reset_application_intelligence()` (line 1106) — Reset the global engine (for testing).
- `extract_job_intelligence(jd_text: str, job_id: str, job_url: str='', title: str='', company_name: str='', enable_llm: bool=False)` (line 1120) — Convenience function to extract and classify job intelligence.
- `extract_question_intelligence(page: Page, job_id: str, job_url: str='', enable_llm: bool=False)` (line 1152) — Convenience function to extract and classify question intelligence.

## Imports (first-party)

- [[apps__application_intelligence__context__init|apps/application_intelligence/context/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__init|apps/application_intelligence/questions/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__questions__schemas|apps/application_intelligence/questions/schemas.py]] — evidence: `static_import`
- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`
- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__applications__intelligence__init|apps/applications/intelligence/__init__.py]] — evidence: `static_import`
- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `static_import`

## Related tests

- [[tests__test_form_engine_fixes|tests/test_form_engine_fixes.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_indeed_integration|tests/test_indeed_integration.py]] — evidence: `name_heuristic`
- [[tests__test_integration_flow|tests/test_integration_flow.py]] — evidence: `name_heuristic`
- [[tests__test_linkedin_discovery_integration|tests/test_linkedin_discovery_integration.py]] — evidence: `name_heuristic`
- [[tests__test_pacing_integration|tests/test_pacing_integration.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

