---
kind: source-module
source_path: apps/jobboards/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: jobboards
language: python
extraction: exact
sha256: 105a887f35c136d6b275bcc7b4ab82b07e9c583ee8981f2236ac50db4d98cc7c
---

# apps/jobboards/apps.py

Generated structural note. Source file is authoritative: `apps/jobboards/apps.py` (sha256 `105a887f35c136d6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/jobboards/apps.py` |
| Subsystem | `jobboards` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 155 bytes |
| Source sha256 | `105a887f35c136d6b275bcc7b4ab82b07e9c583ee8981f2236ac50db4d98cc7c` |

## Entry points

- `JobboardsConfig` (public_class, line 4)
- `jobboards` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `JobboardsConfig` (line 4) — inherits AppConfig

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

