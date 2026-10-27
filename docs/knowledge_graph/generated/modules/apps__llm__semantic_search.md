---
kind: source-module
source_path: apps/llm/semantic_search.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: llm
language: python
extraction: exact
sha256: 1f874634dbd388eed9bc94a3942a87d26d5fac771efae6025b4948c447df7065
---

# apps/llm/semantic_search.py

Generated structural note. Source file is authoritative: `apps/llm/semantic_search.py` (sha256 `1f874634dbd388ee…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/llm/semantic_search.py` |
| Subsystem | `llm` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3863 bytes |
| Source sha256 | `1f874634dbd388eed9bc94a3942a87d26d5fac771efae6025b4948c447df7065` |

## Entry points

- `SemanticSearch` (public_class, line 15)

## Classes

- `SemanticSearch` (line 15)
  - methods: `__init__`, `_load_knowledge`, `_embed`, `_cosine_similarity`, `search`

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

