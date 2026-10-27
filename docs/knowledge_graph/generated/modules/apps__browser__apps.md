---
kind: source-module
source_path: apps/browser/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: browser
language: python
extraction: exact
sha256: 013d75b3956954acdad31aabbaa3c89147c50e6c3884ff5b5a50d8121833b08c
---

# apps/browser/apps.py

Generated structural note. Source file is authoritative: `apps/browser/apps.py` (sha256 `013d75b3956954ac…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/browser/apps.py` |
| Subsystem | `browser` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 151 bytes |
| Source sha256 | `013d75b3956954acdad31aabbaa3c89147c50e6c3884ff5b5a50d8121833b08c` |

## Entry points

- `BrowserConfig` (public_class, line 4)
- `browser` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `BrowserConfig` (line 4) — inherits AppConfig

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

- Subsystem: [[docs/knowledge_graph/systems/Browser]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

