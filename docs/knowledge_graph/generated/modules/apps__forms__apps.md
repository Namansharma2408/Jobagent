---
kind: source-module
source_path: apps/forms/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: forms
language: python
extraction: exact
sha256: cfa358903f61583ba491d447d64be6aab6f7f183e7ab49c08ffd87eb885df3ae
---

# apps/forms/apps.py

Generated structural note. Source file is authoritative: `apps/forms/apps.py` (sha256 `cfa358903f61583b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/forms/apps.py` |
| Subsystem | `forms` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 147 bytes |
| Source sha256 | `cfa358903f61583ba491d447d64be6aab6f7f183e7ab49c08ffd87eb885df3ae` |

## Entry points

- `FormsConfig` (public_class, line 4)
- `forms` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `FormsConfig` (line 4) — inherits AppConfig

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

