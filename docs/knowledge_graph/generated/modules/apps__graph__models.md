---
kind: source-module
source_path: apps/graph/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: graph
language: python
extraction: exact
sha256: 988d08f8a287d80271f61244f740270834b2587bfa280115b005d882d52433d0
---

# apps/graph/models.py

> Knowledge graph models. Port of ``candidate_entities`` / ``candidate_facts`` / ``candidate_relationships`` from ``core/database/models.py``, including the original UniqueConstraints.

Generated structural note. Source file is authoritative: `apps/graph/models.py` (sha256 `988d08f8a287d802…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/graph/models.py` |
| Subsystem | `graph` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4136 bytes |
| Source sha256 | `988d08f8a287d80271f61244f740270834b2587bfa280115b005d882d52433d0` |

## Entry points

- `CandidateEntity` (public_class, line 13)
- `CandidateFact` (public_class, line 41)
- `CandidateRelationship` (public_class, line 80)

## Classes

- `CandidateEntity` (line 13) — inherits models.Model
  - methods: `__str__`
- `CandidateFact` (line 41) — inherits models.Model
  - methods: `__str__`
- `CandidateRelationship` (line 80) — inherits models.Model
  - methods: `__str__`

## Functions

- None.

## Data model

- `CandidateEntity` — django model, table `candidate_entities`
- `CandidateFact` — django model, table `candidate_facts`
- `CandidateRelationship` — django model, table `candidate_relationships`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__graph__admin|apps/graph/admin.py]] — evidence: `static_import`
- [[apps__knowledge__api|apps/knowledge/api.py]] — evidence: `static_import`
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

