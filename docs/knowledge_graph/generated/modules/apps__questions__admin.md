---
kind: source-module
source_path: apps/questions/admin.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: questions
language: python
extraction: exact
sha256: 0c81c782c0fb1c074406be5e62440230062c6602c36e1abf2aeed19acf3abd4a
---

# apps/questions/admin.py

> Admin registration for the question bank.

Generated structural note. Source file is authoritative: `apps/questions/admin.py` (sha256 `0c81c782c0fb1c07…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/questions/admin.py` |
| Subsystem | `questions` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1205 bytes |
| Source sha256 | `0c81c782c0fb1c074406be5e62440230062c6602c36e1abf2aeed19acf3abd4a` |

## Entry points

- `QuestionAliasInline` (public_class, line 10)
- `QuestionKeywordInline` (public_class, line 15)
- `QuestionAliasAdmin` (public_class, line 21) — via `admin.register(QuestionAlias)`
- `QuestionKeywordAdmin` (public_class, line 27) — via `admin.register(QuestionKeyword)`
- `QuestionAdmin` (public_class, line 33) — via `admin.register(Question)`

## Classes

- `QuestionAliasInline` (line 10) — inherits admin.TabularInline
- `QuestionKeywordInline` (line 15) — inherits admin.TabularInline
- `QuestionAliasAdmin` (line 21) — inherits admin.ModelAdmin
- `QuestionKeywordAdmin` (line 27) — inherits admin.ModelAdmin
- `QuestionAdmin` (line 33) — inherits admin.ModelAdmin

## Functions

- None.

## Imports (first-party)

- [[apps__questions__models|apps/questions/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_company_intel_admin_api|tests/test_company_intel_admin_api.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

