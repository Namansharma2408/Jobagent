---
kind: source-module
source_path: apps/browser/validator.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: c71fc66c980948a8ec45e83cc2ce3f55b99d40afd4240f00bb50fe3022a73352
---

# apps/browser/validator.py

Generated structural note. Source file is authoritative: `apps/browser/validator.py` (sha256 `c71fc66c980948a8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/validator.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2342 bytes |
| Source sha256 | `c71fc66c980948a8ec45e83cc2ce3f55b99d40afd4240f00bb50fe3022a73352` |

## Entry points

- `ActionValidator` (public_class, line 8)

## Classes

- `ActionValidator` (line 8)
  - methods: `validate`

## Functions

- None.

## Imports (first-party)

- [[apps__browser__state|apps/browser/state.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

