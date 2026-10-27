---
kind: source-module
source_path: apps/questions/apps.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 176ef915611c6b74e5a0559a50d4940c15a639deb3f133c299425fef4510d2b0
---

# apps/questions/apps.py

> AppConfig for the question bank. ``ready()`` re-establishes the FTS5 index that the FastAPI dashboard used to bootstrap in its lifespan hook. It is skipped under pytest so tests control index lifecycle explicitly.

Generated structural note. Source file is authoritative: `apps/questions/apps.py` (sha256 `176ef915611c6b74…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/apps.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 902 bytes |
| Source sha256 | `176ef915611c6b74e5a0559a50d4940c15a639deb3f133c299425fef4510d2b0` |

## Entry points

- `QuestionsConfig` (public_class, line 15)
- `questions` (django_app_config, line 1) — via `django.INSTALLED_APPS`

## Classes

- `QuestionsConfig` (line 15) — inherits AppConfig
  - methods: `ready`

## Functions

- None.

## Imports (first-party)

- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `PYTEST_CURRENT_TEST`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

