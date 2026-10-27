---
kind: source-module
source_path: apps/questions/urls_api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 6b918ded2971a9beda21f952584ac13b20a319d3878b10b64de59448bd33e23d
---

# apps/questions/urls_api.py

> URLs for the question bank JSON API (mounted at /api/questions/).

Generated structural note. Source file is authoritative: `apps/questions/urls_api.py` (sha256 `6b918ded2971a9be…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/urls_api.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1221 bytes |
| Source sha256 | `6b918ded2971a9beda21f952584ac13b20a319d3878b10b64de59448bd33e23d` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__questions__api|apps/questions/api.py]] — evidence: `static_import`
- [[apps__questions__hitl|apps/questions/hitl.py]] — evidence: `static_import`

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

