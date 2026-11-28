---
kind: source-module
source_path: apps/applications/management/commands/application_worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: 66a07c42e45dd6dcbdffa54d15af60dace8bddf52987817bdd1a9b608ffb163a
---

# apps/applications/management/commands/application_worker.py

Generated structural note. Source file is authoritative: `apps/applications/management/commands/application_worker.py` (sha256 `66a07c42e45dd6dc…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/application_worker.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 755 bytes |
| Source sha256 | `66a07c42e45dd6dcbdffa54d15af60dace8bddf52987817bdd1a9b608ffb163a` |

## Entry points

- `Command` (public_class, line 7)
- `application_worker` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 7) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__applications__providers__fake|apps/applications/providers/fake.py]] — evidence: `static_import`
- [[apps__applications__worker|apps/applications/worker.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_dry_run|tests/test_application_dry_run.py]] — evidence: `name_heuristic`
- [[tests__test_application_exploration|tests/test_application_exploration.py]] — evidence: `name_heuristic`
- [[tests__test_application_hardening|tests/test_application_hardening.py]] — evidence: `name_heuristic`
- [[tests__test_application_llm_disabled|tests/test_application_llm_disabled.py]] — evidence: `name_heuristic`
- [[tests__test_application_matrix|tests/test_application_matrix.py]] — evidence: `name_heuristic`
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

