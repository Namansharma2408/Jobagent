---
kind: source-module
source_path: apps/applications/management/commands/archive_old_applications.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: applications
language: python
extraction: exact
sha256: cf947a5fa6c6a90b2e19a21155ac1305875a325d821c648d6b9888803499bb72
---

# apps/applications/management/commands/archive_old_applications.py

> Learn from old unfinished applications, then archive them. python manage.py archive_old_applications # report only python manage.py archive_old_applications --apply # report + archive Report (``data/learning/archive-<stamp>.json``): * why each held job stopped (``CODE=`` reason, grouped); * every distinct held HITL question, and whether today's rules answer it (``apps.forms.intents``), so the rem…

Generated structural note. Source file is authoritative: `apps/applications/management/commands/archive_old_applications.py` (sha256 `cf947a5fa6c6a90b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/applications/management/commands/archive_old_applications.py` |
| Subsystem | `applications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 6672 bytes |
| Source sha256 | `cf947a5fa6c6a90b2e19a21155ac1305875a325d821c648d6b9888803499bb72` |

## Entry points

- `Command` (public_class, line 51)
- `archive_old_applications` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 51) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

## Functions

- `_reason(note: str)` (line 42)

## Imports (first-party)

- [[apps__forms__intents|apps/forms/intents.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`
- [[apps__profile__services|apps/profile/services.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_archive_old_applications|tests/test_archive_old_applications.py]] — evidence: `name_heuristic`
- [[tests__test_external_applications|tests/test_external_applications.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `data/jobagent.db`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

