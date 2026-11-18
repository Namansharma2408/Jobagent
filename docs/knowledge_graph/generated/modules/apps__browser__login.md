---
kind: source-module
source_path: apps/browser/login.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: ecf657d43f3922d467be3b69488432101456d572d0777ffd5125845ad03ff5ce
---

# apps/browser/login.py

> Manual sign-in using an ordinary Chrome process, never Playwright login.

Generated structural note. Source file is authoritative: `apps/browser/login.py` (sha256 `ecf657d43f3922d4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/login.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1902 bytes |
| Source sha256 | `ecf657d43f3922d467be3b69488432101456d572d0777ffd5125845ad03ff5ce` |

## Entry points

- `manual_sign_in` (public_function, line 15)

## Classes

- None.

## Functions

- `manual_sign_in()` (line 15)

## Imports (first-party)

- apps/browser/__init__.py — evidence: `static_import`
- [[apps__browser__manager|apps/browser/manager.py]] — evidence: `static_import`
- [[apps__core__config|apps/core/config.py]] — evidence: `static_import`

## Dependents

- [[main|main.py]] — evidence: `static_import`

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

