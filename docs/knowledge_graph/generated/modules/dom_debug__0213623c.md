---
kind: source-module
source_path: dom-debug.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: root
language: python
extraction: exact
sha256: f0078dceb983b2d40d3e30810df94c469cf24052d3d2c1dc93f60b306922a526
---

# dom-debug.py

Generated structural note. Source file is authoritative: `dom-debug.py` (sha256 `f0078dceb983b2d4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `dom-debug.py` |
| Subsystem | `root` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1770 bytes |
| Source sha256 | `f0078dceb983b2d40d3e30810df94c469cf24052d3d2c1dc93f60b306922a526` |

## Entry points

- `main` (public_function, line 14)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `main()` (line 14)

## Imports (first-party)

- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__browser__dom|apps/browser/dom.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

