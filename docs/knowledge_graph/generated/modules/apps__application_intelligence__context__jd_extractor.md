---
kind: source-module
source_path: apps/application_intelligence/context/jd_extractor.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: application_intelligence
language: python
extraction: exact
sha256: 936809efaa8489da72b5a09618a6c9411b794f26fcf880738cf6926a8b899101
---

# apps/application_intelligence/context/jd_extractor.py

> Job Description Extractor - orchestrates deterministic + LLM extraction. This module coordinates the extraction pipeline: 1. Deterministic extraction (regex-based, fast, high precision) 2. LLM extraction (for complex/ambiguous fields) 3. Normalization and validation 4. Evidence aggregation

Generated structural note. Source file is authoritative: `apps/application_intelligence/context/jd_extractor.py` (sha256 `936809efaa8489da…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/application_intelligence/context/jd_extractor.py` |
| Subsystem | `application_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 24139 bytes |
| Source sha256 | `936809efaa8489da72b5a09618a6c9411b794f26fcf880738cf6926a8b899101` |

## Entry points

- `ExtractionResult` (public_class, line 69) — via `dataclass`
- `JDExporter` (public_class, line 78)
- `extract_job_context` (public_function, line 584)

## Classes

- `ExtractionResult` (line 69) — Result of JD extraction with all evidence.
- `JDExporter` (line 78) — Orchestrates JD extraction from raw text to structured JobContext.
  - methods: `__init__`, `_get_ollama_client`, `extract`, `_build_context_from_evidence`, `_run_llm_extraction`, `_identify_gaps`, `_build_llm_prompt`, `_llm_system_prompt`, `_parse_llm_response`, `_merge_llm_facts`, `_validate_completeness`

## Functions

- `_convert_evidence_bundle(bundle: EvidenceEvidenceBundle)` (line 48) — Convert evidence bundle from evidence module to schemas module.
- `extract_job_context(raw_text: str, source_url: str='', job_id: str='', title: str='', company_name: str='', enable_llm: bool=False)` (line 584) — Convenience function to extract job context.

## Imports (first-party)

- [[apps__application_intelligence__context__evidence|apps/application_intelligence/context/evidence.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__parser|apps/application_intelligence/context/parser.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__schemas|apps/application_intelligence/context/schemas.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]] — evidence: `static_import`

## Dependents

- [[apps__application_intelligence__context__init|apps/application_intelligence/context/__init__.py]] — evidence: `static_import`
- [[apps__application_intelligence__context__jd_intelligence|apps/application_intelligence/context/jd_intelligence.py]] — evidence: `static_import`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `static_import`

## Related tests

- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

