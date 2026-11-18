---
kind: source-module
source_path: apps/profile/management/commands/profile_facts.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: profile
language: python
extraction: exact
sha256: d85cc1518089d4ccb5cf7e9fe31097a669747354dc666ce39d003b8aa01279ca
---

# apps/profile/management/commands/profile_facts.py

> Operational commands: python manage.py profile_facts <audit|reconcile|questions|validate|health>.

Generated structural note. Source file is authoritative: `apps/profile/management/commands/profile_facts.py` (sha256 `d85cc1518089d4cc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/profile/management/commands/profile_facts.py` |
| Subsystem | `profile` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 5691 bytes |
| Source sha256 | `d85cc1518089d4ccb5cf7e9fe31097a669747354dc666ce39d003b8aa01279ca` |

## Entry points

- `Command` (public_class, line 30)
- `profile_facts` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 30) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_audit`, `_questions`, `_validate`, `_health`

## Functions

- `_db_label()` (line 18)
- `_input_paths(explicit: dict[str, str | None])` (line 22)

## Imports (first-party)

- [[apps__profile__fact_questions|apps/profile/fact_questions.py]] — evidence: `static_import`
- [[apps__profile__importer|apps/profile/importer.py]] — evidence: `static_import`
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

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

