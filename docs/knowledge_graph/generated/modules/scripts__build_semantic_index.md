---
kind: source-module
source_path: scripts/build_semantic_index.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 5f13539c15255ff77d06648fc0ad82d06e0ce175cd61287c7ce921a6ad0f6906
---

# scripts/build_semantic_index.py

Generated structural note. Source file is authoritative: `scripts/build_semantic_index.py` (sha256 `5f13539c15255ff7…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/build_semantic_index.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 3248 bytes |
| Source sha256 | `5f13539c15255ff77d06648fc0ad82d06e0ce175cd61287c7ce921a6ad0f6906` |

## Entry points

- `embed` (public_function, line 24)
- `main` (public_function, line 44)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `embed(text: str)` (line 24)
- `main()` (line 44)

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Config/data paths:
- `config/knowledge.json`
- `config/semantic_index.json`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

