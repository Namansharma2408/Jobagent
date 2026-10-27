---
kind: source-module
source_path: apps/interview_bank/__main__.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: interview_bank
language: python
extraction: exact
sha256: 6ef9b30f99d285a648a014c479448ba85bb7c33aca9e25f49a775fb9f80357b5
---

# apps/interview_bank/__main__.py

> Local-first SQLite CLI for behavioral interview stories.

Generated structural note. Source file is authoritative: `apps/interview_bank/__main__.py` (sha256 `6ef9b30f99d285a6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/interview_bank/__main__.py` |
| Subsystem | `interview_bank` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 9191 bytes |
| Source sha256 | `6ef9b30f99d285a648a014c479448ba85bb7c33aca9e25f49a775fb9f80357b5` |

## Entry points

- `now` (public_function, line 38)
- `connect` (public_function, line 39)
- `cmd_init` (public_function, line 48)
- `cmd_questions` (public_function, line 51)
- `cmd_coverage` (public_function, line 62)
- `ask` (public_function, line 72)
- `cmd_add_story` (public_function, line 73)
- `cmd_stories` (public_function, line 85)
- `cmd_link` (public_function, line 89)
- `cmd_add_question` (public_function, line 93)
- `cmd_export` (public_function, line 96)
- `build_parser` (public_function, line 106)
- `main` (public_function, line 117)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `now()` (line 38)
- `connect(db_path=None)` (line 39)
- `cmd_init(a)` (line 48)
- `cmd_questions(a)` (line 51)
- `cmd_coverage(a)` (line 62)
- `ask(label)` (line 72)
- `cmd_add_story(a)` (line 73)
- `cmd_stories(a)` (line 85)
- `cmd_link(a)` (line 89)
- `cmd_add_question(a)` (line 93)
- `cmd_export(a)` (line 96)
- `build_parser()` (line 106)
- `main(argv=None)` (line 117)

## Data model

- SQL table `answer_log` created or referenced here.
- SQL table `question_story_map` created or referenced here.
- SQL table `questions` created or referenced here.
- SQL table `stories` created or referenced here.

## Imports (first-party)

- [[apps__interview_bank__seed_questions|apps/interview_bank/seed_questions.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `INTERVIEW_BANK_DB`

Config/data paths:
- `data/interview_bank_export.json`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

