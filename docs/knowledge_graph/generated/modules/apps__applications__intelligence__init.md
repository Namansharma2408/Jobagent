---
kind: source-module
source_path: apps/applications/intelligence/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: cd50b3af60aba17cb2c64329bb57c401c8f327a9737b707137e03c4b1187f52d
---

# apps/applications/intelligence/__init__.py

Generated structural note. Source file is authoritative: `apps/applications/intelligence/__init__.py` (sha256 `cd50b3af60aba17c…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/intelligence/__init__.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1772 bytes |
| Source sha256 | `cd50b3af60aba17cb2c64329bb57c401c8f327a9737b707137e03c4b1187f52d` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__applications__intelligence__adaptive_hints|apps/applications/intelligence/adaptive_hints.py]] — evidence: `static_import`
- [[apps__applications__intelligence__form_fingerprint|apps/applications/intelligence/form_fingerprint.py]] — evidence: `static_import`
- [[apps__applications__intelligence__integration|apps/applications/intelligence/integration.py]] — evidence: `static_import`
- [[apps__applications__intelligence__workflow_state|apps/applications/intelligence/workflow_state.py]] — evidence: `static_import`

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

