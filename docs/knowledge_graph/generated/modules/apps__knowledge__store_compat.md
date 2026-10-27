---
kind: source-module
source_path: apps/knowledge/store_compat.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 66b2842e31445786d603ed2bce7f0e0f230bffca39e882c1000f629a1088d107
---

# apps/knowledge/store_compat.py

Generated structural note. Source file is authoritative: `apps/knowledge/store_compat.py` (sha256 `66b2842e31445786…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/store_compat.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 150 bytes |
| Source sha256 | `66b2842e31445786d603ed2bce7f0e0f230bffca39e882c1000f629a1088d107` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_operator_store|tests/test_leadgen_operator_store.py]] — evidence: `name_heuristic`
- [[tests__test_people_store|tests/test_people_store.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

