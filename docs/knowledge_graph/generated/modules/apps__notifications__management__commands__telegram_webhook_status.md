---
kind: source-module
source_path: apps/notifications/management/commands/telegram_webhook_status.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: 89b6027b255c7907d5d73a0ca36081cfa783a919b3273212b8018df413d431df
---

# apps/notifications/management/commands/telegram_webhook_status.py

> Management command to check Telegram webhook status. Usage: python manage.py telegram_webhook_status Calls Telegram's getWebhookInfo API and displays: - Webhook URL - Pending update count - Last error information

Generated structural note. Source file is authoritative: `apps/notifications/management/commands/telegram_webhook_status.py` (sha256 `89b6027b255c7907…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/management/commands/telegram_webhook_status.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 1942 bytes |
| Source sha256 | `89b6027b255c7907d5d73a0ca36081cfa783a919b3273212b8018df413d431df` |

## Entry points

- `Command` (public_class, line 16)
- `telegram_webhook_status` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 16) — inherits BaseCommand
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

