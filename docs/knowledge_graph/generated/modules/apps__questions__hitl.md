---
kind: source-module
source_path: apps/questions/hitl.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 109e277aa3d1905bc3cd6d413e1baf2a30517dd5e62d1a2fcba38ff14dfc6965
---

# apps/questions/hitl.py

> Human-in-the-loop pending-question views. Faithful port of the FastAPI ``/api/questions/pending``, ``/answer``, ``/pending/{key}`` (dismiss), and ``/index/status`` endpoints over ``config/knowledge.json``.

Generated structural note. Source file is authoritative: `apps/questions/hitl.py` (sha256 `109e277aa3d1905b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/hitl.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11567 bytes |
| Source sha256 | `109e277aa3d1905bc3cd6d413e1baf2a30517dd5e62d1a2fcba38ff14dfc6965` |

## Entry points

- `pending_questions` (public_function, line 148) — via `api`
- `pending_questions` (registered, line 148) — via `api`
- `answer_pending_question` (public_function, line 182) — via `csrf_exempt,api`
- `answer_pending_question` (registered, line 182) — via `api`
- `dismiss_pending_question` (public_function, line 272) — via `csrf_exempt,api`
- `dismiss_pending_question` (registered, line 272) — via `api`
- `questions_index_status` (public_function, line 304) — via `api`
- `questions_index_status` (registered, line 304) — via `api`

## Classes

- None.

## Functions

- `_load_knowledge_document()` (line 27) — Tolerant loader — tolerates a missing or malformed file.
- `_atomic_write_knowledge(data: dict)` (line 37)
- `_normalized_question(text: str)` (line 46)
- `_resolved_answer_keys(data: dict)` (line 50) — Canonical keys + normalized question texts that already have usable answers.
- `_metadata_of(entry: dict)` (line 69)
- `_pending_question_items(data: dict)` (line 74) — Aggregate unresolved questions from knowledge.json. Sources merged under their canonical key: - unknown_questions[] recorded by the form engine at runtime (authoritative for ask counts / options / ki…
- `pending_questions(request: HttpRequest)` (line 148)
- `_finalize_answered_entry(canonical: str, preserved: dict)` (line 161) — KnowledgeStore.save() owns the on-disk format; this only stamps the dashboard bookkeeping fields (answer_status + preserved semantic enrichment from any prior entry) onto the freshly saved entry.
- `answer_pending_question(request: HttpRequest)` (line 182)
- `dismiss_pending_question(request: HttpRequest, key: str)` (line 272) — Dismiss without deleting history: mark status 'dismissed' in place.
- `questions_index_status(request: HttpRequest)` (line 304) — Compare config/knowledge.json freshness against the semantic index artifact.

## Imports (first-party)

- [[apps__core__api|apps/core/api.py]] — evidence: `static_import`
- [[apps__core__layout|apps/core/layout.py]] — evidence: `static_import`
- [[apps__knowledge__store|apps/knowledge/store.py]] — evidence: `static_import`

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

