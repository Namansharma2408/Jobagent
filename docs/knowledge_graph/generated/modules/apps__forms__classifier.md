---
kind: source-module
source_path: apps/forms/classifier.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: b272af307607de06198b64f4173d6896ce3ef99c502a5e6b4de86e0fa070876c
---

# apps/forms/classifier.py

Generated structural note. Source file is authoritative: `apps/forms/classifier.py` (sha256 `b272af307607de06…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/classifier.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 22474 bytes |
| Source sha256 | `b272af307607de06198b64f4173d6896ce3ef99c502a5e6b4de86e0fa070876c` |

## Entry points

- `QuestionCategory` (public_class, line 11)
- `ClassificationResult` (public_class, line 52) — via `dataclass`
- `QuestionClassifier` (public_class, line 59)
- `get_classifier` (public_function, line 524)

## Classes

- `QuestionCategory` (line 11) — inherits Enum
- `ClassificationResult` (line 52)
- `QuestionClassifier` (line 59) — Explicit question classification layer. Conservative: only high-confidence classifications enable deterministic paths. Low confidence -> LLM fallback may be needed.
  - methods: `__init__`, `classify`, `_kind_aligned`, `_options_aligned`, `_profile_has_data`, `_looks_like_country_selector`, `_looks_like_country_code_selector`

## Functions

- `get_classifier()` (line 524)

## Imports (first-party)

- [[apps__forms__models|apps/forms/models.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`
- [[apps__applications__patterns__learning_adapter|apps/applications/patterns/learning_adapter.py]] — evidence: `static_import`
- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__knowledge__analytics__legacy|apps/knowledge/analytics/legacy.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__indexes__resolution_index|apps/knowledge/indexes/resolution_index.py]] — evidence: `static_import`
- [[apps__knowledge__learning__learning_pipeline|apps/knowledge/learning/learning_pipeline.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`

## Related tests

- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

