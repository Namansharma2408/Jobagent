---
kind: source-module
source_path: apps/questions/api.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 9119b94df7deebc8f472a64084dc174da3c8487ed35bab014e9e9e26f250a48e
---

# apps/questions/api.py

> Question bank JSON API (Django ORM port of the FastAPI endpoints). Covers ``GET /api/questions/meta``, ``GET /api/questions``, ``POST /api/questions``, ``PUT /api/questions/{id}``, ``DELETE /api/questions/{id}``` with the same filtering, sorting, pagination, semantic-key conflict handling, and embedding invalidation as the original.

Generated structural note. Source file is authoritative: `apps/questions/api.py` (sha256 `9119b94df7deebc8…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/api.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8809 bytes |
| Source sha256 | `9119b94df7deebc8f472a64084dc174da3c8487ed35bab014e9e9e26f250a48e` |

## Entry points

- `questions_meta` (public_function, line 46) — via `api`
- `questions_meta` (registered, line 46) — via `api`
- `models_count` (public_function, line 64)
- `list_questions` (public_function, line 71) — via `api`
- `list_questions` (registered, line 71) — via `api`
- `create_question` (public_function, line 136) — via `csrf_exempt,api`
- `create_question` (registered, line 136) — via `api`
- `update_question` (public_function, line 178) — via `csrf_exempt,api`
- `update_question` (registered, line 178) — via `api`
- `delete_question` (public_function, line 240) — via `csrf_exempt,api`
- `delete_question` (registered, line 240) — via `api`

## Classes

- None.

## Functions

- `_question_to_dict(q: Question)` (line 20)
- `questions_meta(request: HttpRequest)` (line 46)
- `models_count()` (line 64)
- `list_questions(request: HttpRequest)` (line 71)
- `_validated_payload(payload: dict)` (line 126)
- `create_question(request: HttpRequest)` (line 136)
- `update_question(request: HttpRequest, qid: int)` (line 178)
- `delete_question(request: HttpRequest, qid: int)` (line 240)

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__questions__models|apps/questions/models.py]] — evidence: `static_import`

## Dependents

- [[apps__questions__urls_api|apps/questions/urls_api.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

