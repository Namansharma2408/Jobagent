---
kind: source-module
source_path: apps/knowledge/store.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: a62ba7f5c1de19f1f7e11b0c90cb02485630450c97c16a4af190316500a6ec1c
---

# apps/knowledge/store.py

Generated structural note. Source file is authoritative: `apps/knowledge/store.py` (sha256 `a62ba7f5c1de19f1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/store.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 27920 bytes |
| Source sha256 | `a62ba7f5c1de19f1f7e11b0c90cb02485630450c97c16a4af190316500a6ec1c` |

## Entry points

- `KnowledgeStore` (public_class, line 14)

## Classes

- `KnowledgeStore` (line 14) — Persistent knowledge store for form answers. Important distinction: 1. Trusted answers - profile-derived - manually supplied - deterministic - previously verified 2. Unknown questions - questions we…
  - methods: `__init__`, `_load`, `_save`, `_build_indexes`, `_ensure_indexes`, `canonical`, `_normalize`, `get_answer`, `_extract_answer`, `save`, `save_generated`, `record_unknown`, `answer_exists`, `clear_answer`, `retrieve`, `invalidate_indexes`

## Functions

- None.

## Imports (first-party)

- [[apps__forms__normalizer|apps/forms/normalizer.py]] — evidence: `static_import`

## Dependents

- [[apps__applications__exploration__indeed|apps/applications/exploration/indeed.py]] — evidence: `static_import`
- [[apps__applications__form_resolver|apps/applications/form_resolver.py]] — evidence: `static_import`
- [[apps__external_applications__google_forms__resolver|apps/external_applications/google_forms/resolver.py]] — evidence: `static_import`
- [[apps__forms__context_pack|apps/forms/context_pack.py]] — evidence: `static_import`
- [[apps__forms__dynamic|apps/forms/dynamic.py]] — evidence: `static_import`
- [[apps__forms__resolver|apps/forms/resolver.py]] — evidence: `static_import`
- [[apps__knowledge__core|apps/knowledge/core.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]] — evidence: `static_import`
- [[apps__knowledge__store_compat|apps/knowledge/store_compat.py]] — evidence: `static_import`
- [[apps__questions__hitl|apps/questions/hitl.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[scripts__profile_real_browser_8d|scripts/profile_real_browser_8d.py]] — evidence: `static_import`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `static_import`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `static_import`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `static_import`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `static_import`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `static_import`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `static_import`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `test_reference`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `test_reference`
- [[tests__test_failure_injection|tests/test_failure_injection.py]] — evidence: `test_reference`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `test_reference`
- [[tests__test_recovery_verification|tests/test_recovery_verification.py]] — evidence: `test_reference`
- [[tests__test_soak|tests/test_soak.py]] — evidence: `test_reference`
- [[tests__test_upload_validation|tests/test_upload_validation.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/knowledge.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

