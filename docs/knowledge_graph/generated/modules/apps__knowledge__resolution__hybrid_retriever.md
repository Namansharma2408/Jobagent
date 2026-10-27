---
kind: source-module
source_path: apps/knowledge/resolution/hybrid_retriever.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 8f0b374b1fff9a6cdec41b21ae8850cc0e32b72ea6bde6dd48af98171e4b02c3
---

# apps/knowledge/resolution/hybrid_retriever.py

> Hybrid BM25 + embedding retrieval with metadata filters and reranking (contract §21). Supports: - BM25 keyword search over question/question_metadata - Embedding-based semantic search - Metadata filters (context, source, fact_key, answer_mode, technology, field_kind, etc.) - Scored reranking: combined = w1*embedding + w2*bm25 + w3*metadata_bonus - Deterministic, reproducible ordering

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/hybrid_retriever.py` (sha256 `8f0b374b1fff9a6c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/hybrid_retriever.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11783 bytes |
| Source sha256 | `8f0b374b1fff9a6cdec41b21ae8850cc0e32b72ea6bde6dd48af98171e4b02c3` |

## Entry points

- `BM25Index` (public_class, line 31)
- `HybridRetriever` (public_class, line 103)

## Classes

- `BM25Index` (line 31) — Simple BM25 index for keyword search over questions and metadata.
  - methods: `__init__`, `_build`, `_tokenize`, `bm25_score`, `search`
- `HybridRetriever` (line 103) — Hybrid BM25 + embedding retrieval with metadata filters and reranking.
  - methods: `__init__`, `_embed`, `_cosine_similarity`, `_get_text`, `_metadata_bonus`, `retrieve`, `search_with_filters`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__resolution__resolution_service|apps/knowledge/resolution/resolution_service.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/semantic_index.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

