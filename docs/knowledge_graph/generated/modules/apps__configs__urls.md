---
kind: source-module
source_path: apps/configs/urls.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: configs
language: python
extraction: exact
sha256: e27058d98b529a04140591b512e6bc8b22999a714e3b1eb08221a16cd6251764
---

# apps/configs/urls.py

> URLs for config CRUD. Legacy URL shapes are preserved (``PUT /api/config/search``, ``POST`` + ``DELETE /api/config/career_pages``, etc.) by dispatching on the HTTP method inside a single path.

Generated structural note. Source file is authoritative: `apps/configs/urls.py` (sha256 `e27058d98b529a04…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/configs/urls.py` |
| Subsystem | `configs` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1295 bytes |
| Source sha256 | `e27058d98b529a04140591b512e6bc8b22999a714e3b1eb08221a16cd6251764` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- apps/configs/__init__.py — evidence: `static_import`
- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

