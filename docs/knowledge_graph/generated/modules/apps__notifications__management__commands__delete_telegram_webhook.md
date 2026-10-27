---
kind: source-module
source_path: apps/notifications/management/commands/delete_telegram_webhook.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: 05ecec0066cc159bece6fb7b187744a555e30752ce28440b709e3e72be5a5a5e
---

# apps/notifications/management/commands/delete_telegram_webhook.py

> Management command to delete the Telegram webhook. Usage: python manage.py delete_telegram_webhook Deletes the currently configured webhook, allowing the bot to fall back to long polling getUpdates for development.

Generated structural note. Source file is authoritative: `apps/notifications/management/commands/delete_telegram_webhook.py` (sha256 `05ecec0066cc159b…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/management/commands/delete_telegram_webhook.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1395 bytes |
| Source sha256 | `05ecec0066cc159bece6fb7b187744a555e30752ce28440b709e3e72be5a5a5e` |

## Entry points

- `Command` (public_class, line 14)
- `delete_telegram_webhook` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 14) — inherits BaseCommand
  - methods: `handle`

## Functions

- None.

## Imports (first-party)

- [[apps__notifications__telegram_client|apps/notifications/telegram_client.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

