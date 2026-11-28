---
kind: source-module
source_path: apps/notifications/management/commands/telegram_poll.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: a67edce74cb79ba970b465f56ac5c16300d41ae655f0474bf093539dd3abdd22
---

# apps/notifications/management/commands/telegram_poll.py

> Management command to run Telegram long polling (getUpdates). Usage: python manage.py telegram_poll Calls Telegram's getUpdates method in a loop, processing updates through the same inbound processing service as the webhook. Note: - Do not use this and the webhook simultaneously. - Telegram explicitly treats webhook and polling as mutually exclusive update-delivery modes. - Use this for developme…

Generated structural note. Source file is authoritative: `apps/notifications/management/commands/telegram_poll.py` (sha256 `a67edce74cb79ba9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/management/commands/telegram_poll.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10331 bytes |
| Source sha256 | `a67edce74cb79ba970b465f56ac5c16300d41ae655f0474bf093539dd3abdd22` |

## Entry points

- `get_updates` (public_function, line 35)
- `Command` (public_class, line 56)
- `telegram_poll` (management_command, line 1) — via `django.management`

## Classes

- `Command` (line 56) — inherits BaseCommand
  - methods: `add_arguments`, `handle`, `_process_telegram_update`

## Functions

- `get_updates(offset=None, timeout=30)` (line 35) — Get updates from Telegram getUpdates API.

## Imports (first-party)

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`
- [[apps__notifications__webhook|apps/notifications/webhook.py]] — evidence: `static_import`

## Dependents

- No first-party module imports this file directly (it may still be reached dynamically).

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `TELEGRAM_ALLOWED_USER_ID`
- `TELEGRAM_BOT_TOKEN`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

