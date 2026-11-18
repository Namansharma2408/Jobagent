---
kind: source-module
source_path: apps/application_intelligence/questions/classifier.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 74246d09b4e7e49f527685730b836cdcaf1b5f459e56552a27b9a734e76faa83
---

# apps/application_intelligence/questions/classifier.py

> Question Classifier - classifies questions using deterministic + LLM hybrid approach. Uses deterministic alias matching first, then LLM for ambiguous cases.

Generated structural note. Source file is authoritative: `apps/application_intelligence/questions/classifier.py` (sha256 `74246d09b4e7e49f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/questions/classifier.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 29069 bytes |
| Source sha256 | `74246d09b4e7e49f527685730b836cdcaf1b5f459e56552a27b9a734e76faa83` |

## Entry points

- `ClassificationResult` (public_class, line 28) — via `dataclass`
- `QuestionClassifier` (public_class, line 36)
- `classify_question_set` (public_function, line 534)

## Classes

- `ClassificationResult` (line 28) — Result of question classification.
- `QuestionClassifier` (line 36) — Classifies questions using deterministic + LLM hybrid approach.
  - methods: `__init__`, `classify`, `_deterministic_classify`, `_profile_key_to_subcategory`, `_subcategory_to_category`, `_keyword_classify`, `_llm_classify`, `_build_classification_prompt`, `_get_system_prompt`, `_call_ollama`, `_parse_llm_response`, `classify_single`

## Functions

- `classify_question_set(question_set: QuestionSet, ollama_model: str='qwen3.5:9b', ollama_base_url: str='http://127.0.0.1:11434', enable_llm: bool=True)` (line 534) — Convenience function to classify a question set.

## Imports (first-party)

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

