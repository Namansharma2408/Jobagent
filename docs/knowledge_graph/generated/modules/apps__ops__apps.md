---
kind: source-module
source_path: apps/ops/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: ops
language: python
extraction: exact
sha256: 5197bb1ca75f69cdb4ffc6a8a79268aca7d60932547f6bdb2eaa05b8b6e8be21
---

# apps/ops/apps.py

> AppConfig for operational views (health probes, dashboards).

Generated structural note. Source file is authoritative: `apps/ops/apps.py` (sha256 `5197bb1ca75f69cd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/ops/apps.py` |
| Subsystem | `ops` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 279 bytes |
| Source sha256 | `5197bb1ca75f69cdb4ffc6a8a79268aca7d60932547f6bdb2eaa05b8b6e8be21` |

## Entry points

- `OpsConfig` (public_class, line 8)
- `ops` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `OpsConfig` (line 8) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

