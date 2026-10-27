---
kind: source-module
source_path: apps/authagent/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: authagent
language: python
extraction: exact
sha256: 2171b0aff82edbe1de27d4a15810bab0ea5cd18c6859552bb414794a13fc9f7b
---

# apps/authagent/apps.py

Generated structural note. Source file is authoritative: `apps/authagent/apps.py` (sha256 `2171b0aff82edbe1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/authagent/apps.py` |
| Subsystem | `authagent` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 155 bytes |
| Source sha256 | `2171b0aff82edbe1de27d4a15810bab0ea5cd18c6859552bb414794a13fc9f7b` |

## Entry points

- `AuthagentConfig` (public_class, line 4)
- `authagent` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `AuthagentConfig` (line 4) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

