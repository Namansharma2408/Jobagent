---
kind: source-module
source_path: apps/notifications/management/commands/configure_telegram_webhook.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: 7fc8cd22a491f63f792027548094d055b88c177748453634bd8aaa1e824f6a57
---

# apps/notifications/management/commands/configure_telegram_webhook.py

> Management command to configure the Telegram webhook. Usage: python manage.py configure_telegram_webhook --url https://example.com/api/webhooks/telegram/ Validates configuration, constructs the public webhook URL, sets the webhook, sets the secret token, and prints result.

Generated structural note. Source file is authoritative: `apps/notifications/management/commands/configure_telegram_webhook.py` (sha256 `7fc8cd22a491f63f…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/management/commands/configure_telegram_webhook.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 4901 bytes |
| Source sha256 | `7fc8cd22a491f63f792027548094d055b88c177748453634bd8aaa1e824f6a57` |

## Entry points

- `Command` (public_class, line 22)
- `configure_telegram_webhook` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 22) — inherits BaseCommand
  - methods: `add_arguments`, `handle`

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
- `TELEGRAM_BOT_TOKEN`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

