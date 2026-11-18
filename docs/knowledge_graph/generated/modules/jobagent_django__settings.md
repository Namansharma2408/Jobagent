---
kind: source-module
source_path: jobagent_django/settings.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: django
language: python
extraction: exact
sha256: 64eb2e7d3457284a7c7b1b0b2a271209efb807d447a4c6f97fb31029593b459a
---

# jobagent_django/settings.py

> Django settings for the JobAgent project. Layout notes: - One SQLite database (``data/jobagent.db``) shared with the legacy SQLAlchemy layer in ``apps.knowledge.db``. JobAgent domain tables are declared ``managed = False`` in the apps and pinned to their existing names, so Django never rewrites them; only Django's own tables (admin, auth, sessions, migrations) are created by ``manage.py migrate``…

Generated structural note. Source file is authoritative: `jobagent_django/settings.py` (sha256 `64eb2e7d3457284a…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `jobagent_django/settings.py` |
| Subsystem | `django` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4994 bytes |
| Source sha256 | `64eb2e7d3457284a7c7b1b0b2a271209efb807d447a4c6f97fb31029593b459a` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_DEBUG`
- `DJANGO_SECRET_KEY`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

