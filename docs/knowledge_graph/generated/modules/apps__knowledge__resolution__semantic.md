---
kind: source-module
source_path: apps/knowledge/resolution/semantic.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 5920251e9e351171e16f0eaefb0813371011046d0bcbe7f19cdd3af11da345c5
---

# apps/knowledge/resolution/semantic.py

Generated structural note. Source file is authoritative: `apps/knowledge/resolution/semantic.py` (sha256 `5920251e9e351171…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/resolution/semantic.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2987 bytes |
| Source sha256 | `5920251e9e351171e16f0eaefb0813371011046d0bcbe7f19cdd3af11da345c5` |

## Entry points

- `SemanticRetriever` (public_class, line 23)

## Classes

- `SemanticRetriever` (line 23)
  - methods: `__init__`, `search`, `_embed`, `_cosine_similarity`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[scripts__test_hybrid_search|scripts/test_hybrid_search.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/semantic_index.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

