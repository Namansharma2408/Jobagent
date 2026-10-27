---
kind: source-module
source_path: apps/graph/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: graph
language: python
extraction: exact
sha256: b67cfb13f7405c31b217c3ddbc6d7c3b99575fa0ef93926dc0fb88e28b8e1b65
---

# apps/graph/apps.py

> AppConfig for the knowledge graph.

Generated structural note. Source file is authoritative: `apps/graph/apps.py` (sha256 `b67cfb13f7405c31…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/graph/apps.py` |
| Subsystem | `graph` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 262 bytes |
| Source sha256 | `b67cfb13f7405c31b217c3ddbc6d7c3b99575fa0ef93926dc0fb88e28b8e1b65` |

## Entry points

- `GraphConfig` (public_class, line 8)
- `graph` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `GraphConfig` (line 8) — inherits AppConfig

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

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

