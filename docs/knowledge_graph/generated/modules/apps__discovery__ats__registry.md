---
kind: source-module
source_path: apps/discovery/ats/registry.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: e15c7724b152eb9d630363466809a0e927e296db448e3cfeb82191bdda46b039
---

# apps/discovery/ats/registry.py

> Backwards-compatible import path: the registry lives in base.

Generated structural note. Source file is authoritative: `apps/discovery/ats/registry.py` (sha256 `e15c7724b152eb9d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/ats/registry.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 263 bytes |
| Source sha256 | `e15c7724b152eb9d630363466809a0e927e296db448e3cfeb82191bdda46b039` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__discovery__ats__base|apps/discovery/ats/base.py]] — evidence: `static_import`

## Dependents

- [[apps__discovery__ats__init|apps/discovery/ats/__init__.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_ats_registry|tests/test_ats_registry.py]] — evidence: `name_heuristic`
- [[tests__test_boards_registry|tests/test_boards_registry.py]] — evidence: `name_heuristic`
- [[tests__test_source_registry|tests/test_source_registry.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

