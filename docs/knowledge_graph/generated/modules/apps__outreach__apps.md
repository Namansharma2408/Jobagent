---
kind: source-module
source_path: apps/outreach/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: af8e965b79a01438959b391b80b0c3f58c69b7753f766e159044bff92dbcadb8
---

# apps/outreach/apps.py

Generated structural note. Source file is authoritative: `apps/outreach/apps.py` (sha256 `af8e965b79a01438…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/apps.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 153 bytes |
| Source sha256 | `af8e965b79a01438959b391b80b0c3f58c69b7753f766e159044bff92dbcadb8` |

## Entry points

- `OutreachConfig` (public_class, line 4)
- `outreach` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `OutreachConfig` (line 4) — inherits AppConfig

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

