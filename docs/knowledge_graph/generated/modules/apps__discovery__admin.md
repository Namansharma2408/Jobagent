---
kind: source-module
source_path: apps/discovery/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 0534359aa869a609bceb8f0216e3f58fd814a8e4102fb17a4cb9552c237a9596
---

# apps/discovery/admin.py

Generated structural note. Source file is authoritative: `apps/discovery/admin.py` (sha256 `0534359aa869a609…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/admin.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 387 bytes |
| Source sha256 | `0534359aa869a609bceb8f0216e3f58fd814a8e4102fb17a4cb9552c237a9596` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__models|apps/discovery/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

