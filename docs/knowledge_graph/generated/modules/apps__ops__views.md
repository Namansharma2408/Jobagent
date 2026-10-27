---
kind: source-module
source_path: apps/ops/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: ops
language: python
extraction: exact
sha256: 4bba5ce7f537b28eb63238149a4956f51f13841af7739fce87e1baf8b57b1c72
---

# apps/ops/views.py

> Operational views: health probe.

Generated structural note. Source file is authoritative: `apps/ops/views.py` (sha256 `4bba5ce7f537b28e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/ops/views.py` |
| Subsystem | `ops` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 380 bytes |
| Source sha256 | `4bba5ce7f537b28eb63238149a4956f51f13841af7739fce87e1baf8b57b1c72` |

## Entry points

- `health` (public_function, line 9)

## Classes

- None.

## Functions

- `health(request)` (line 9) — Liveness/readiness probe over the shared SQLite database.

## Imports (first-party)

- No first-party imports detected.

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

