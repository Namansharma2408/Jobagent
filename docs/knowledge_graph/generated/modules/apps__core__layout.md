---
kind: source-module
source_path: apps/core/layout.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: core
language: python
extraction: exact
sha256: a715bf70358f8f50c18dd2ee89b787b4b4c2a405e201d2cdb8ff051fcc848a80
---

# apps/core/layout.py

> Filesystem layout shared by the dashboard-layer apps. Mirrors the legacy ``dashboard/app.py`` constants so every ported view reads/writes the exact same files the agent core uses.

Generated structural note. Source file is authoritative: `apps/core/layout.py` (sha256 `a715bf70358f8f50…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/core/layout.py` |
| Subsystem | `core` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 808 bytes |
| Source sha256 | `a715bf70358f8f50c18dd2ee89b787b4b4c2a405e201d2cdb8ff051fcc848a80` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__analytics__views|apps/analytics/views.py]] — evidence: `static_import`
- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__configs__views|apps/configs/views.py]] — evidence: `static_import`
- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__questions__hitl|apps/questions/hitl.py]] — evidence: `static_import`
- [[apps__runs__views|apps/runs/views.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

