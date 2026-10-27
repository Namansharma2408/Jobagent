---
kind: source-module
source_path: apps/knowledge/resolution/resolution_service.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 0a3417ec193efeeab776de88a5e5f83d57e0877e554cc8c673fcc4fd7ebb0360
---

# apps/knowledge/resolution/resolution_service.py

> Hybrid BM25 + embedding retrieval with metadata filters and reranking (contract §21). Supports: - BM25 keyword search over question/question_metadata - Embedding-based semantic search - Metadata filters (context, source, fact_key, answer_mode, technology, field_kind, etc.) - Scored reranking: combined = w1*embedding + w2*bm25 + w3*metadata_bonus - Deterministic, reproducible ordering

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/resolution_service.py` (sha256 `0a3417ec193efeea…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/resolution_service.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11143 bytes |
| Source sha256 | `0a3417ec193efeeab776de88a5e5f83d57e0877e554cc8c673fcc4fd7ebb0360` |

## Entry points

- `Resolution` (public_class, line 29) — via `dataclass`
- `ResolutionService` (public_class, line 42)

## Classes

- `Resolution` (line 29) — Result of a deterministic truth-resolution pipeline.
- `ResolutionService` (line 42)
  - methods: `__init__`, `resolve`, `_has_experience`, `_rank_projects_for_technology`

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__question_mapping|apps/knowledge/question_mapping.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__answer_cache|apps/knowledge/resolution/answer_cache.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__hybrid_retriever|apps/knowledge/resolution/hybrid_retriever.py]] — evidence: `static_import`
- [[apps__knowledge__resolution__llm_resolver|apps/knowledge/resolution/llm_resolver.py]] — evidence: `static_import`
- [[apps__knowledge__truth_resolver|apps/knowledge/truth_resolver.py]] — evidence: `static_import`

## Dependents

- [[scripts__test_resolution_service|scripts/test_resolution_service.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

