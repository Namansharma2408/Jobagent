---
kind: source-module
source_path: scripts/complete_profile_facts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: scripts
language: python
extraction: exact
sha256: 0ba1522d3929e0f39969233020259b07bf6246254e59b1f87d311b3aff6be147
---

# scripts/complete_profile_facts.py

> Interactive questionnaire: answers outstanding profile facts into the canonical DB. Uses the configured Django database (no guessed SQLite paths). Safe to rerun: answered+verified facts disappear from the queue. Usage: python scripts/complete_profile_facts.py --interactive python scripts/complete_profile_facts.py --list python scripts/complete_profile_facts.py --apply-json answers.json

Generated structural note. Source file is authoritative: `scripts/complete_profile_facts.py` (sha256 `0ba1522d3929e0f3…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `scripts/complete_profile_facts.py` |
| Subsystem | `scripts` |
| Language | `python` |
| Extraction | `exact` |
| Role | `script` |
| Source size | 9189 bytes |
| Source sha256 | `0ba1522d3929e0f39969233020259b07bf6246254e59b1f87d311b3aff6be147` |

## Entry points

- `outstanding` (public_function, line 38)
- `parse_answer` (public_function, line 61)
- `run_interactive` (public_function, line 106)
- `main` (public_function, line 186)
- `__main__` (script, line 1) — via `__main__`

## Classes

- None.

## Functions

- `outstanding(applicant_id: str=DEFAULT_APPLICANT)` (line 38)
- `parse_answer(raw: str, value_type: str, question: dict)` (line 61)
- `run_interactive()` (line 106)
- `main()` (line 186)

## Imports (first-party)

- [[apps__profile__fact_questions|apps/profile/fact_questions.py]] — evidence: `static_import`
- [[apps__profile__models|apps/profile/models.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`
- [[apps__profile__validation|apps/profile/validation.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Persistence]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

