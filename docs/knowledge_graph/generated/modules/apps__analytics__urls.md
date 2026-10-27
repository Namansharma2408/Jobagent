---
kind: source-module
source_path: apps/analytics/urls.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: analytics
language: python
extraction: exact
sha256: 06616fee7fb12857e4b57e90007d6a02261da1aef2b9b683cb6e24010e888df0
---

# apps/analytics/urls.py

> URLs for analytics, outreach, error, and log endpoints (mounted at /api/).

Generated structural note. Source file is authoritative: `apps/analytics/urls.py` (sha256 `06616fee7fb12857…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/analytics/urls.py` |
| Subsystem | `analytics` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 188 bytes |
| Source sha256 | `06616fee7fb12857e4b57e90007d6a02261da1aef2b9b683cb6e24010e888df0` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__analytics__views|apps/analytics/views.py]] — evidence: `static_import`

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

