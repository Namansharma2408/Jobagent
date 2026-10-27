---
kind: source-module
source_path: apps/knowledge/db/repository.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: bfe63d6f889ad4e686f44aa987806959f1685a5111282787eead077d8845f222
---

# apps/knowledge/db/repository.py

Generated structural note. Source file is authoritative: `apps/knowledge/db/repository.py` (sha256 `bfe63d6f889ad4e6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/db/repository.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 23427 bytes |
| Source sha256 | `bfe63d6f889ad4e686f44aa987806959f1685a5111282787eead077d8845f222` |

## Entry points

- `normalize_name` (public_function, line 29)
- `to_json` (public_function, line 53)
- `from_json` (public_function, line 61)
- `QuestionRepository` (public_class, line 71)
- `GraphRepository` (public_class, line 198)
- `ApplicationRepository` (public_class, line 516)
- `UserQuestionRepository` (public_class, line 679)
- `LLMRunRepository` (public_class, line 765)
- `AuditLogRepository` (public_class, line 836)
- `SystemSettingRepository` (public_class, line 884)

## Classes

- `QuestionRepository` (line 71)
  - methods: `__init__`, `get_by_id`, `get_by_semantic_key`, `get_all`, `get_with_embeddings`, `get_embedding`, `update_answer`
- `GraphRepository` (line 198)
  - methods: `__init__`, `get_or_create_entity`, `find_entities_by_name`, `get_entity`, `list_entities`, `count_entities`, `add_fact`, `find_fact`, `facts_for_subject`, `count_facts`, `add_relationship`, `relationships_for_entity`, `count_relationships`
- `ApplicationRepository` (line 516)
  - methods: `__init__`, `create_application`, `get_application`, `list_applications`, `upsert_question`, `questions_for_application`, `set_answer`
- `UserQuestionRepository` (line 679)
  - methods: `__init__`, `create`, `get`, `pending`, `set_status`
- `LLMRunRepository` (line 765)
  - methods: `__init__`, `log_run`, `recent`, `counts_by_provider`
- `AuditLogRepository` (line 836)
  - methods: `__init__`, `record`, `recent`
- `SystemSettingRepository` (line 884)
  - methods: `__init__`, `get`, `set`, `all_settings`

## Functions

- `normalize_name(value: str)` (line 29) — Lowercase + collapse whitespace/punctuation for dedupe keys.
- `to_json(value: Any)` (line 53)
- `from_json(value: str | None)` (line 61)

## Imports (first-party)

- [[apps__knowledge__db__models|apps/knowledge/db/models.py]] — evidence: `static_import`

## Dependents

- [[apps__knowledge__db__init|apps/knowledge/db/__init__.py]] — evidence: `static_import`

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

