---
kind: source-module
source_path: apps/notifications/models.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: da546b1e9ed28ad10468436e3a164a6cb605df0d82d768b7739bf523992b559b
---

# apps/notifications/models.py

> Models for JobAgent human-in-the-loop tracking. Telegram-only pending question model (Twilio/WhatsApp removed in Phase 4 of the architecture cleanup). Database table: notifications_pending_user_question

Generated structural note. Source file is authoritative: `apps/notifications/models.py` (sha256 `da546b1e9ed28ad1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/models.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 8569 bytes |
| Source sha256 | `da546b1e9ed28ad10468436e3a164a6cb605df0d82d768b7739bf523992b559b` |

## Entry points

- `get_channel_choices` (public_function, line 15)
- `PendingUserQuestion` (public_class, line 20)
- `TelegramBotIdentity` (public_class, line 193)
- `TelegramUpdate` (public_class, line 233)

## Classes

- `PendingUserQuestion` (line 20) — inherits models.Model — A pending user question that requires human interaction. Telegram-only. Links to the existing ApplicationQuestion model when available, but maintains its own state for the human-in-the-loop workflow.…
  - methods: `__str__`, `is_active`, `time_asked`, `is_telegram`
- `TelegramBotIdentity` (line 193) — inherits models.Model — Stores the linked Telegram bot identity for a JobAgent account. This model tracks which Telegram user/chat is authorized to interact with JobAgent through the bot.
  - methods: `__str__`
- `TelegramUpdate` (line 233) — inherits models.Model — Idempotency record for inbound Telegram updates. One row per Telegram ``update_id``. The webhook/poll writes the row when the update is first seen; a duplicate ``update_id`` is answered with 200 OK a…
  - methods: `__str__`

## Functions

- `get_channel_choices()` (line 15) — Return channel choices for the pending question model.

## Data model

- `PendingUserQuestion` — django model, table `notifications_pending_user_question`
- `TelegramBotIdentity` — django model, table `notifications_telegram_identity`
- `TelegramUpdate` — django model, table `notifications_telegram_update`

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__management__commands__archive_old_applications|apps/applications/management/commands/archive_old_applications.py]] — evidence: `static_import`
- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__configs__admin|apps/configs/admin.py]] — evidence: `static_import`
- [[apps__configs__admin_api|apps/configs/admin_api.py]] — evidence: `static_import`
- [[apps__configs__services|apps/configs/services.py]] — evidence: `static_import`
- [[apps__notifications__admin|apps/notifications/admin.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]] — evidence: `static_import`
- [[apps__notifications__migrations__0002_pendinguserquestion_telegrambotidentity_and_more|apps/notifications/migrations/0002_pendinguserquestion_telegrambotidentity_and_more.py]] — evidence: `static_import`
- [[apps__notifications__migrations__0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more|apps/notifications/migrations/0004_remove_pendinguserquestion_inbound_twilio_message_sid_and_more.py]] — evidence: `static_import`
- [[apps__notifications__webhook|apps/notifications/webhook.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_django_models|tests/test_django_models.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

