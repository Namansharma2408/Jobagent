---
kind: source-module
source_path: apps/applications/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 59547e15590015838c56ee80c1529ba7146058aa39b26a7a08c67e4333f80a62
---

# apps/applications/models.py

> Application models, including human-in-the-loop user questions.

Generated structural note. Source file is authoritative: `apps/applications/models.py` (sha256 `59547e1559001583…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/models.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4081 bytes |
| Source sha256 | `59547e15590015838c56ee80c1529ba7146058aa39b26a7a08c67e4333f80a62` |

## Entry points

- `Application` (public_class, line 8)
- `ApplicationQuestion` (public_class, line 32)
- `UserQuestion` (public_class, line 80)

## Classes

- `Application` (line 8) — inherits models.Model
  - methods: `__str__`
- `ApplicationQuestion` (line 32) — inherits models.Model
  - methods: `__str__`
- `UserQuestion` (line 80) — inherits models.Model
  - methods: `__str__`

## Functions

- None.

## Data model

- `Application` — django model, table `applications`
- `ApplicationQuestion` — django model, table `application_questions`
- `UserQuestion` — django model, table `user_questions`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__admin|apps/applications/admin.py]] — evidence: `static_import`
- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__jobboards__boards__linkedin_board|apps/jobboards/boards/linkedin_board.py]] — evidence: `static_import`
- [[apps__knowledge__api|apps/knowledge/api.py]] — evidence: `static_import`
- [[tests__django_db_fixture|tests/django_db_fixture.py]] — evidence: `static_import`
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `static_import`

## Related tests

- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

