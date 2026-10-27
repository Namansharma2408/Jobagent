---
kind: source-module
source_path: jobagent_django/jinja2.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: django
language: python
extraction: exact
sha256: 1f31eecdf2018606ba7d8ff12e87b11145e55d9741490038dd45e406622229e3
---

# jobagent_django/jinja2.py

> Shared Jinja2 environment for JobAgent pages. Every template receives ``url`` (``django.urls.reverse``) and ``static`` as globals so pages never hard-code paths.

Generated structural note. Source file is authoritative: `jobagent_django/jinja2.py` (sha256 `1f31eecdf2018606…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `jobagent_django/jinja2.py` |
| Subsystem | `django` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 458 bytes |
| Source sha256 | `1f31eecdf2018606ba7d8ff12e87b11145e55d9741490038dd45e406622229e3` |

## Entry points

- `environment` (public_function, line 13)

## Classes

- None.

## Functions

- `environment(**options)` (line 13)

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

