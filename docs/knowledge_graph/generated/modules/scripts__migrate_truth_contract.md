---
kind: source-module
source_path: scripts/migrate_truth_contract.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 9bc3ce40c6afdcddad4aa2c91b85d81178a0c6308fdc0b4061811bcc210c5dc7
---

# scripts/migrate_truth_contract.py

> Migrate DB + JSON stores to the Truth contract (Phases 1-4). - Adds candidate_facts.context / .status - Adds questions.answer_mode / .canonical_fact_keys - Adds application_questions.answer_mode - Adds user_questions.escalation_reason - Classifies all questions into AnswerMode - Seeds canonical facts.json entries - Fixes known contradictions (current_address_full, invented portfolio/pin) Usage: v…

Generated structural note. Source file is authoritative: `scripts/migrate_truth_contract.py` (sha256 `9bc3ce40c6afdcdd…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/migrate_truth_contract.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 7792 bytes |
| Source sha256 | `9bc3ce40c6afdcddad4aa2c91b85d81178a0c6308fdc0b4061811bcc210c5dc7` |

## Entry points

- `migrate_schema` (public_function, line 33)
- `classify_questions` (public_function, line 80)
- `fix_contradictions` (public_function, line 99)
- `main` (public_function, line 172)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `_cols(con: sqlite3.Connection, table: str)` (line 29)
- `migrate_schema(apply: bool)` (line 33)
- `classify_questions(apply: bool)` (line 80)
- `fix_contradictions(apply: bool)` (line 99) — Fix known invented/contradictory answers (contract §10, §25).
- `main()` (line 172)

## Imports (first-party)

- [[apps__knowledge__answering_policy|apps/knowledge/answering_policy.py]] — evidence: `static_import`
- [[apps__knowledge__canonical_seed|apps/knowledge/canonical_seed.py]] — evidence: `static_import`
- [[apps__knowledge__facts__store|apps/knowledge/facts/store.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_enrich_contract|tests/test_enrich_contract.py]] — evidence: `name_heuristic`
- [[tests__test_truth_contract|tests/test_truth_contract.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

