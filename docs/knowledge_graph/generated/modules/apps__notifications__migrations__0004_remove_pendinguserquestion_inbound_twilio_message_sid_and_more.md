---
kind: source-module
source_path: apps/notifications/migrations/0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: 4925f8e0fff8fda2995e4145d36a7e7b3663455142255b39c626cf377495b632
---

# apps/notifications/migrations/0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more.py

Generated structural note. Source file is authoritative: `apps/notifications/migrations/0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more.py` (sha256 `4925f8e0fff8fda2…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/migrations/0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 940 bytes |
| Source sha256 | `4925f8e0fff8fda2995e4145d36a7e7b3663455142255b39c626cf377495b632` |

## Entry points

- `Migration` (public_class, line 7)

## Classes

- `Migration` (line 7) — inherits migrations.Migration

## Functions

- None.

## Imports (first-party)

- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

