---
kind: source-module
source_path: apps/outreach/discovery/__main__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: e7022347f9806562e5239311725c22ff76247f2d8f0467ab040deda3d4a332e5
---

# apps/outreach/discovery/__main__.py

> ``python -m apps.outreach.discovery`` entry point.

Generated structural note. Source file is authoritative: `apps/outreach/discovery/__main__.py` (sha256 `e7022347f9806562…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/__main__.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 197 bytes |
| Source sha256 | `e7022347f9806562e5239311725c22ff76247f2d8f0467ab040deda3d4a332e5` |

## Entry points

- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

