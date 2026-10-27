---
kind: source-module
source_path: apps/profile/fact_questions.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: 426fe3c13a6b782daa80d29d2313281559f0ee349961adb3143916e5fef2562c
---

# apps/profile/fact_questions.py

> Question catalog: definitions only. No personal answers in this file. Question state and answered values live in the database (ApplicantFact + ProfileQuestionStatus). Running the questionnaire resumes from outstanding items; verified consistent facts never reappear.

Generated structural note. Source file is authoritative: `apps/profile/fact_questions.py` (sha256 `426fe3c13a6b782d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/fact_questions.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10581 bytes |
| Source sha256 | `426fe3c13a6b782daa80d29d2313281559f0ee349961adb3143916e5fef2562c` |

## Entry points

- No public entry point detected by static analysis.

## Classes

- None.

## Functions

- None.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__profile__management__commands__profile_facts|apps/profile/management/commands/profile_facts.py]] — evidence: `static_import`
- [[scripts__complete_profile_facts|scripts/complete_profile_facts.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_phase10_facts_rules|tests/test_phase10_facts_rules.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

