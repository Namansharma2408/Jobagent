---
kind: source-module
source_path: apps/knowledge/mappings/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 12e875128cab9eda2780ad119686fe622690d4a27d640d83fb216bfe4b641b3f
---

# apps/knowledge/mappings/__init__.py

Generated structural note. Source file is authoritative: `apps/knowledge/mappings/__init__.py` (sha256 `12e875128cab9eda…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/mappings/__init__.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 916 bytes |
| Source sha256 | `12e875128cab9eda2780ad119686fe622690d4a27d640d83fb216bfe4b641b3f` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__mappings__patterns|apps/knowledge/mappings/patterns.py]] — evidence: `static_import`
- [[apps__knowledge__mappings__semantic|apps/knowledge/mappings/semantic.py]] — evidence: `static_import`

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

