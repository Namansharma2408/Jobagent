---
kind: source-module
source_path: apps/discovery/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: discovery
language: python
extraction: exact
sha256: 49359a8b6c27342ab3b0e545881d3f5a96e05b5496c615b40cf883e8ed17fa09
---

# apps/discovery/apps.py

Generated structural note. Source file is authoritative: `apps/discovery/apps.py` (sha256 `49359a8b6c27342a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/discovery/apps.py` |
| Subsystem | `discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 155 bytes |
| Source sha256 | `49359a8b6c27342ab3b0e545881d3f5a96e05b5496c615b40cf883e8ed17fa09` |

## Entry points

- `DiscoveryConfig` (public_class, line 4)
- `discovery` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `DiscoveryConfig` (line 4) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Discovery]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

