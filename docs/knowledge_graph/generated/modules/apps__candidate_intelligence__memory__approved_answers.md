---
kind: source-module
source_path: apps/candidate_intelligence/memory/approved_answers.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 227850a9bcd5291daa101726f46d28a7781c505d15803116bb80a6575660654c
---

# apps/candidate_intelligence/memory/approved_answers.py

> Candidate Intelligence — Approved Answer Memory. Stores and retrieves previously approved answers with versioning and context matching.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/memory/approved_answers.py` (sha256 `227850a9bcd5291d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/memory/approved_answers.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8647 bytes |
| Source sha256 | `227850a9bcd5291daa101726f46d28a7781c505d15803116bb80a6575660654c` |

## Entry points

- `ApprovedAnswerMemory` (public_class, line 17)
- `AnswerLearner` (public_class, line 174)
- `create_approved_answer_memory` (public_function, line 240)

## Classes

- `ApprovedAnswerMemory` (line 17) — Manages the approved answer database with persistence.
  - methods: `__init__`, `_load`, `_save`, `add_answer`, `get_answer`, `find_applicable`, `get_all_for_category`, `update_approval`, `search`, `export_for_review`
- `AnswerLearner` (line 174) — Learns approved answers from completed applications.
  - methods: `__init__`, `learn_from_application`, `suggest_answers_for_review`

## Functions

- `create_approved_answer_memory()` (line 240)

## Imports (first-party)

- [[apps__candidate_intelligence__answering__schemas|apps/candidate_intelligence/answering/schemas.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__evidence__schemas|apps/candidate_intelligence/evidence/schemas.py]] — evidence: `static_import`

## Dependents

- [[apps__candidate_intelligence__init|apps/candidate_intelligence/__init__.py]] — evidence: `static_import`
- [[apps__candidate_intelligence__orchestrator|apps/candidate_intelligence/orchestrator.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_wellfound_dom_answers|tests/test_wellfound_dom_answers.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

