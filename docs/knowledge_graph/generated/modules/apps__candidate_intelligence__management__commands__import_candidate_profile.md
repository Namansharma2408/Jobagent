---
kind: source-module
source_path: apps/candidate_intelligence/management/commands/import_candidate_profile.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: candidate_intelligence
language: python
extraction: exact
sha256: 4daa80c508350b9d8f0f936ab86c3c7a411116c6872dc0f67e93fcc4b5c894f5
---

# apps/candidate_intelligence/management/commands/import_candidate_profile.py

> Management command to import candidate profile from resume file.

Generated structural note. Source file is authoritative: `apps/candidate_intelligence/management/commands/import_candidate_profile.py` (sha256 `4daa80c508350b9d…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/candidate_intelligence/management/commands/import_candidate_profile.py` |
| Subsystem | `candidate_intelligence` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2525 bytes |
| Source sha256 | `4daa80c508350b9d8f0f936ab86c3c7a411116c6872dc0f67e93fcc4b5c894f5` |

## Entry points

- `Command` (public_class, line 8)
- `import_candidate_profile` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 8) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__candidate_intelligence__profile__loader|apps/candidate_intelligence/profile/loader.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__test_profile_facts|tests/test_profile_facts.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

