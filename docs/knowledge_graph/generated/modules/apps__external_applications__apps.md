---
kind: source-module
source_path: apps/external_applications/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 5200146883ebac5ed4166c5ce163f6521abbdfedc138f48a7a8c5f8b9a7bdddb
---

# apps/external_applications/apps.py

Generated structural note. Source file is authoritative: `apps/external_applications/apps.py` (sha256 `5200146883ebac5e…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/apps.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 164 bytes |
| Source sha256 | `5200146883ebac5ed4166c5ce163f6521abbdfedc138f48a7a8c5f8b9a7bdddb` |

## Entry points

- `ExternalApplicationsConfig` (public_class, line 4)
- `external_applications` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `ExternalApplicationsConfig` (line 4) — inherits AppConfig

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

