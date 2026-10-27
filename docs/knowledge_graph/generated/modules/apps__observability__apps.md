---
kind: source-module
source_path: apps/observability/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: observability
language: python
extraction: exact
sha256: 214d85b39bed33c56fd273be57e42ac82a94f16ab18b78c2eea5a25957f37735
---

# apps/observability/apps.py

> AppConfig for LLM runs, audit logs and system settings.

Generated structural note. Source file is authoritative: `apps/observability/apps.py` (sha256 `214d85b39bed33c5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/observability/apps.py` |
| Subsystem | `observability` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 297 bytes |
| Source sha256 | `214d85b39bed33c56fd273be57e42ac82a94f16ab18b78c2eea5a25957f37735` |

## Entry points

- `ObservabilityConfig` (public_class, line 8)
- `observability` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `ObservabilityConfig` (line 8) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Pacing-and-Retries]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

