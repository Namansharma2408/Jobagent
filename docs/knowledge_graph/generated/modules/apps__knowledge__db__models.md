---
kind: source-module
source_path: apps/knowledge/db/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: a1eed8aa9f25acd063500f9a7ab0d7fb31767b5b3e22518e0a2a64b1bd2225f0
---

# apps/knowledge/db/models.py

Generated structural note. Source file is authoritative: `apps/knowledge/db/models.py` (sha256 `a1eed8aa9f25acd0…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/db/models.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 18753 bytes |
| Source sha256 | `a1eed8aa9f25acd063500f9a7ab0d7fb31767b5b3e22518e0a2a64b1bd2225f0` |

## Entry points

- `utc_now` (public_function, line 20)
- `Question` (public_class, line 24)
- `QuestionAlias` (public_class, line 177)
- `CandidateEntity` (public_class, line 209)
- `CandidateFact` (public_class, line 276)
- `CandidateRelationship` (public_class, line 376)
- `Application` (public_class, line 450)
- `ApplicationQuestion` (public_class, line 515)
- `UserQuestion` (public_class, line 649)
- `LLMRun` (public_class, line 730)
- `AuditLog` (public_class, line 802)
- `SystemSetting` (public_class, line 851)
- `QuestionKeyword` (public_class, line 871)

## Classes

- `Question` (line 24) — inherits Base
- `QuestionAlias` (line 177) — inherits Base
- `CandidateEntity` (line 209) — inherits Base
- `CandidateFact` (line 276) — inherits Base
- `CandidateRelationship` (line 376) — inherits Base
- `Application` (line 450) — inherits Base
- `ApplicationQuestion` (line 515) — inherits Base
- `UserQuestion` (line 649) — inherits Base
- `LLMRun` (line 730) — inherits Base
- `AuditLog` (line 802) — inherits Base
- `SystemSetting` (line 851) — inherits Base
- `QuestionKeyword` (line 871) — inherits Base

## Functions

- `utc_now()` (line 20)

## Data model

- `Question` — sqlalchemy model, table `questions`
- `QuestionAlias` — sqlalchemy model, table `question_aliases`
- `CandidateEntity` — sqlalchemy model, table `candidate_entities`
- `CandidateFact` — sqlalchemy model, table `candidate_facts`
- `CandidateRelationship` — sqlalchemy model, table `candidate_relationships`
- `Application` — sqlalchemy model, table `applications`
- `ApplicationQuestion` — sqlalchemy model, table `application_questions`
- `UserQuestion` — sqlalchemy model, table `user_questions`
- `LLMRun` — sqlalchemy model, table `llm_runs`
- `AuditLog` — sqlalchemy model, table `audit_log`
- `SystemSetting` — sqlalchemy model, table `system_settings`
- `QuestionKeyword` — sqlalchemy model, table `question_keywords`

## Imports (first-party)

- [[apps__knowledge__db__engine|apps/knowledge/db/engine.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`
- [[apps__knowledge__db__repository|apps/knowledge/db/repository.py]] — evidence: `static_import`
- [[tests__conftest|tests/conftest.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

