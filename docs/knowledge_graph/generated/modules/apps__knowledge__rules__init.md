---
kind: source-module
source_path: apps/knowledge/rules/__init__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: e29c666443447f1373582fefe32a0a70fb5fa25b7ec2105bdb407284b59f2454
---

# apps/knowledge/rules/__init__.py

Generated structural note. Source file is authoritative: `apps/knowledge/rules/__init__.py` (sha256 `e29c666443447f13…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/rules/__init__.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 839 bytes |
| Source sha256 | `e29c666443447f1373582fefe32a0a70fb5fa25b7ec2105bdb407284b59f2454` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__rules__authorization|apps/knowledge/rules/authorization.py]] — evidence: `static_import`
- [[apps__knowledge__rules__country|apps/knowledge/rules/country.py]] — evidence: `static_import`
- [[apps__knowledge__rules__date|apps/knowledge/rules/date.py]] — evidence: `static_import`
- [[apps__knowledge__rules__engine|apps/knowledge/rules/engine.py]] — evidence: `static_import`
- [[apps__knowledge__rules__experience|apps/knowledge/rules/experience.py]] — evidence: `static_import`
- [[apps__knowledge__rules__profile|apps/knowledge/rules/profile.py]] — evidence: `static_import`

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

