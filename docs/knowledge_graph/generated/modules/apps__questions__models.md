---
kind: source-module
source_path: apps/questions/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 67f03fc44dd166f33255c52b253755fe61da60422af2898304a1b1f21df3a8b5
---

# apps/questions/models.py

> Question bank models. Faithful Django ORM port of the SQLAlchemy tables in ``core/database/models.py``. Tables are ``managed = False`` and pinned to their legacy names so Django shares the existing ``data/jobagent.db`` with the SQLAlchemy layer without ever rewriting its schema.

Generated structural note. Source file is authoritative: `apps/questions/models.py` (sha256 `67f03fc44dd166f3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/models.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3024 bytes |
| Source sha256 | `67f03fc44dd166f33255c52b253755fe61da60422af2898304a1b1f21df3a8b5` |

## Entry points

- `Question` (public_class, line 14)
- `QuestionAlias` (public_class, line 54)
- `QuestionKeyword` (public_class, line 74)

## Classes

- `Question` (line 14) — inherits models.Model
  - methods: `__str__`
- `QuestionAlias` (line 54) — inherits models.Model
  - methods: `__str__`
- `QuestionKeyword` (line 74) — inherits models.Model
  - methods: `__str__`

## Functions

- None.

## Data model

- `Question` — django model, table `questions`
- `QuestionAlias` — django model, table `question_aliases`
- `QuestionKeyword` — django model, table `question_keywords`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__knowledge__api|apps/knowledge/api.py]] — evidence: `static_import`
- [[apps__questions__admin|apps/questions/admin.py]] — evidence: `static_import`
- [[apps__questions__api|apps/questions/api.py]] — evidence: `static_import`
- [[tests__django_db_fixture|tests/django_db_fixture.py]] — evidence: `static_import`
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `static_import`

## Related tests

- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

