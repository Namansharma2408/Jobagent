---
kind: source-module
source_path: apps/knowledge/resolution/answer_cache.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: ca08051c661c3e3089a5b856bd92362b17f96e7541f5d4024dec74a589fc0d54
---

# apps/knowledge/resolution/answer_cache.py

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/answer_cache.py` (sha256 `ca08051c661c3e30…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/answer_cache.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5765 bytes |
| Source sha256 | `ca08051c661c3e3089a5b856bd92362b17f96e7541f5d4024dec74a589fc0d54` |

## Entry points

- `is_sensitive` (public_function, line 35)
- `AnswerCache` (public_class, line 40)

## Classes

- `AnswerCache` (line 40)
  - methods: `__init__`, `get`, `put`, `invalidate`, `_normalize`, `_key`, `_save`

## Functions

- `is_sensitive(question: str)` (line 35) — True when an answer must always be re-derived, never cached.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/answer_cache.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

