---
kind: source-module
source_path: apps/knowledge/db/fts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: knowledge
language: python
extraction: exact
sha256: a38dd86f4d6e6c379538123e87cdb9e9202c3e9f7487cd0f8c4ee454c6f5d17b
---

# apps/knowledge/db/fts.py

> FTS5 index over the question bank. The index is an EXTERNAL CONTENT table bound to the ``question_search`` view (``content='question_search'``): text is stored once and the index only holds postings. This avoids the classic sync bugs of trigger-maintained regular FTS tables (stale postings after delete+reinsert of the same rowid). The view flattens each question into one searchable row: question…

Generated structural note. Source file is authoritative: `apps/knowledge/db/fts.py` (sha256 `a38dd86f4d6e6c37…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/knowledge/db/fts.py` |
| Subsystem | `knowledge` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4772 bytes |
| Source sha256 | `a38dd86f4d6e6c379538123e87cdb9e9202c3e9f7487cd0f8c4ee454c6f5d17b` |

## Entry points

- `create_fts` (public_function, line 70)
- `rebuild_fts` (public_function, line 99)
- `ensure_fts` (public_function, line 114)
- `search_question_ids` (public_function, line 128)

## Classes

- None.

## Functions

- `_fts_table_sql(engine: Engine)` (line 59)
- `create_fts(engine: Engine)` (line 70) — Create the content view and the external-content FTS5 table. A legacy FTS table without the external-content marker (from an earlier trigger-based design) is dropped and recreated so the index always…
- `rebuild_fts(engine: Engine)` (line 99) — Re-index every question row. Returns the indexed row count.
- `ensure_fts(engine: Engine)` (line 114) — Create the index if missing and rebuild it. Returns True when the index table was newly created (or replaced a legacy table), False when it already existed. Safe to call on every startup.
- `search_question_ids(engine: Engine, query: str, *, limit: int=20)` (line 128) — Run an FTS MATCH query and return matching question ids. Rows are always joined against ``questions`` so stale postings can never return ids that no longer exist.

## Imports (first-party)

- No first-party imports detected.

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

