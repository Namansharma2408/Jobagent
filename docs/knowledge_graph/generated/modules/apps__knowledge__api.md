---
kind: source-module
source_path: apps/knowledge/api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: e8cc9f434afbc422c9da86d03165179e572280f5efb7f760d1ddf5b13024347c
---

# apps/knowledge/api.py

> Management API for the knowledge layer.

Generated structural note. Source file is authoritative: `apps/knowledge/api.py` (sha256 `e8cc9f434afbc422…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/api.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 792 bytes |
| Source sha256 | `e8cc9f434afbc422c9da86d03165179e572280f5efb7f760d1ddf5b13024347c` |

## Entry points

- `stats` (public_function, line 12)

## Classes

- None.

## Functions

- `stats(request)` (line 12) — Row counts across the shared knowledge database.

## Imports (first-party)

- [[apps__applications__models|apps/applications/models.py]] — evidence: `static_import`
- [[apps__graph__models|apps/graph/models.py]] — evidence: `static_import`
- [[apps__questions__models|apps/questions/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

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

