---
kind: source-module
source_path: apps/notifications/views.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: cfdec50c21d2ffd30c1ccb70b41a8d8c17895c4101205dce8df3387082dba3fd
---

# apps/notifications/views.py

> Views for the JobAgent notifications app. Exposes the webhook endpoints for supported communication channels.

Generated structural note. Source file is authoritative: `apps/notifications/views.py` (sha256 `cfdec50c21d2ffd3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/views.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 371 bytes |
| Source sha256 | `cfdec50c21d2ffd30c1ccb70b41a8d8c17895c4101205dce8df3387082dba3fd` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__notifications__webhook|apps/notifications/webhook.py]] — evidence: `static_import`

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

