---
kind: source-module
source_path: apps/notifications/management/commands/check_telegram.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: e407d226b308da98b8c1c399c4a9a9ecbb2cdc6f9e1a698c2fa43f11508d71ea
---

# apps/notifications/management/commands/check_telegram.py

> Management command to check Telegram configuration status. Usage: python manage.py check_telegram Reports: - Whether Telegram credentials are configured - Bot token and username status - Webhook secret validation - Allowed user ID configuration - Overall readiness status

Generated structural note. Source file is authoritative: `apps/notifications/management/commands/check_telegram.py` (sha256 `e407d226b308da98…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/management/commands/check_telegram.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 3751 bytes |
| Source sha256 | `e407d226b308da98b8c1c399c4a9a9ecbb2cdc6f9e1a698c2fa43f11508d71ea` |

## Entry points

- `Command` (public_class, line 24)
- `check_telegram` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 24) — inherits BaseCommand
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

Environment variables:
- `TELEGRAM_ALLOWED_USER_ID`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_WEBHOOK_SECRET`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

