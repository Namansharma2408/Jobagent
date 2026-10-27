---
kind: source-module
source_path: apps/applications/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: c699261d04c982d429c69f5f622a45cbba11f4be8fbbcbe85927e9768b3aaa22
---

# apps/applications/apps.py

> AppConfig for job applications and their form questions.

Generated structural note. Source file is authoritative: `apps/applications/apps.py` (sha256 `c699261d04c982d4…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/apps.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 295 bytes |
| Source sha256 | `c699261d04c982d429c69f5f622a45cbba11f4be8fbbcbe85927e9768b3aaa22` |

## Entry points

- `ApplicationsConfig` (public_class, line 8)
- `applications` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `ApplicationsConfig` (line 8) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

