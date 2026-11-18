---
kind: source-module
source_path: apps/email_discovery/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: email_discovery
language: python
extraction: exact
sha256: ae2413d60b4c6ca18b1fd64d4d8c9e4f8db3e2b2fd574ba3e180b0e42f53cc33
---

# apps/email_discovery/apps.py

> Email Discovery App Configuration.

Generated structural note. Source file is authoritative: `apps/email_discovery/apps.py` (sha256 `ae2413d60b4c6ca1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/email_discovery/apps.py` |
| Subsystem | `email_discovery` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 368 bytes |
| Source sha256 | `ae2413d60b4c6ca18b1fd64d4d8c9e4f8db3e2b2fd574ba3e180b0e42f53cc33` |

## Entry points

- `EmailDiscoveryConfig` (public_class, line 8)
- `email_discovery` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `EmailDiscoveryConfig` (line 8) — inherits AppConfig
  - methods: `ready`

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

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

