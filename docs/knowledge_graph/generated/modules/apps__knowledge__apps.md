---
kind: source-module
source_path: apps/knowledge/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: 73cfafca104f52d28b2ef6cf86fbbbce52688ba6f6219da7d0174dcc5d766b8d
---

# apps/knowledge/apps.py

Generated structural note. Source file is authoritative: `apps/knowledge/apps.py` (sha256 `73cfafca104f52d2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/apps.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 155 bytes |
| Source sha256 | `73cfafca104f52d28b2ef6cf86fbbbce52688ba6f6219da7d0174dcc5d766b8d` |

## Entry points

- `KnowledgeConfig` (public_class, line 4)
- `knowledge` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `KnowledgeConfig` (line 4) — inherits AppConfig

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

