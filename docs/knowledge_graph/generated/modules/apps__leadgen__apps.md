---
kind: source-module
source_path: apps/leadgen/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 6ee4b797f02a570d5712bfdc800df6ad9e2782c19f62d60b94cfe6494691274d
---

# apps/leadgen/apps.py

Generated structural note. Source file is authoritative: `apps/leadgen/apps.py` (sha256 `6ee4b797f02a570d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/apps.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 218 bytes |
| Source sha256 | `6ee4b797f02a570d5712bfdc800df6ad9e2782c19f62d60b94cfe6494691274d` |

## Entry points

- `LeadgenConfig` (public_class, line 4)
- `leadgen` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `LeadgenConfig` (line 4) — inherits AppConfig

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

