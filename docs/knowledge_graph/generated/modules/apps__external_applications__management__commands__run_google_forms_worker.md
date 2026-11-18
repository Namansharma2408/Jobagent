---
kind: source-module
source_path: apps/external_applications/management/commands/run_google_forms_worker.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: external_applications
language: python
extraction: exact
sha256: 8095862b4516fca62dab9c6ec56745f9bfcd0dd60f42f7411031882b850fdeb1
---

# apps/external_applications/management/commands/run_google_forms_worker.py

> Run the background Google Forms application worker. Usage: python manage.py run_google_forms_worker python manage.py run_google_forms_worker --once python manage.py run_google_forms_worker --workers 2

Generated structural note. Source file is authoritative: `apps/external_applications/management/commands/run_google_forms_worker.py` (sha256 `8095862b4516fca6…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/external_applications/management/commands/run_google_forms_worker.py` |
| Subsystem | `external_applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1525 bytes |
| Source sha256 | `8095862b4516fca62dab9c6ec56745f9bfcd0dd60f42f7411031882b850fdeb1` |

## Entry points

- `Command` (public_class, line 17)
- `run_google_forms_worker` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 17) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__external_applications__google_forms__worker|apps/external_applications/google_forms/worker.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_application_worker|tests/test_application_worker.py]] — evidence: `name_heuristic`
- [[tests__test_ats_worker|tests/test_ats_worker.py]] — evidence: `name_heuristic`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

