---
kind: source-module
source_path: apps/knowledge/resolution/hybrid_search.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 2431770ce209ea1d562cf83bff41b3066ef661c93b6a7fec529a2a33af00e0f0
---

# apps/knowledge/resolution/hybrid_search.py

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/hybrid_search.py` (sha256 `2431770ce209ea1d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/hybrid_search.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 20464 bytes |
| Source sha256 | `2431770ce209ea1d562cf83bff41b3066ef661c93b6a7fec529a2a33af00e0f0` |

## Entry points

- `HybridSearchResult` (public_class, line 177) — via `dataclass(slots=True)`
- `normalize_text` (public_function, line 198)
- `tokenize` (public_function, line 250)
- `extract_entities` (public_function, line 278)
- `build_search_text` (public_function, line 320)
- `calculate_keyword_score` (public_function, line 383)
- `calculate_semantic_term_score` (public_function, line 420)
- `calculate_entity_score` (public_function, line 498)
- `is_direct_match` (public_function, line 541)
- `calculate_metadata_score` (public_function, line 583)
- `calculate_hybrid_score` (public_function, line 655)
- `HybridSearch` (public_class, line 748)

## Classes

- `HybridSearchResult` (line 177)
- `HybridSearch` (line 748) — Hybrid lexical + semantic retriever. `entries` should contain the knowledge entries. `semantic_search` must be a callable: semantic_search(query, top_k) returning: [ { "canonical": "...", "similarity…
  - methods: `__init__`, `_keyword_candidates`, `search`

## Functions

- `normalize_text(text: str)` (line 198) — Normalize text while preserving important technology names such as C++, .NET, etc.
- `tokenize(text: str)` (line 250) — Convert text into useful lexical tokens. Special technology tokens are preserved through normalization.
- `extract_entities(text: str)` (line 278) — Extract known technology/domain entities. Example: "How many years of C++ experience?" -> {"c++"}
- `build_search_text(entry: dict[str, Any])` (line 320) — Construct the searchable representation of a knowledge entry. This is deliberately richer than just the question.
- `calculate_keyword_score(query: str, entry: dict[str, Any])` (line 383)
- `calculate_semantic_term_score(query: str, entry: dict[str, Any])` (line 420)
- `calculate_entity_score(query: str, entry: dict[str, Any])` (line 498)
- `is_direct_match(query: str, entry: dict[str, Any])` (line 541)
- `calculate_metadata_score(query: str, entry: dict[str, Any])` (line 583) — Lightweight metadata matching. Supports optional: entry["metadata"] = { "category": "...", "domain": "...", "entity": "...", "question_type": "..." } We intentionally keep this conservative.
- `calculate_hybrid_score(query: str, entry: dict[str, Any], semantic_score: float)` (line 655)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[scripts__test_hybrid_search|scripts/test_hybrid_search.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

