---
kind: source-module
source_path: apps/notifications/webhook.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: cd85558d20c1e8b90caff5171dff4a2f2d1f28adea44100d5e62ca0bf7512871
---

# apps/notifications/webhook.py

> Telegram Bot webhook endpoint for JobAgent inbound message processing. Receives Telegram webhook POST requests, validates the secret token, extracts user answers, and stores them in the pending question model. Security model: Telegram secret-token validation (X-Telegram-Bot-Api-Secret-Token header) Sender identity validation (TELEGRAM_ALLOWED_USER_ID or database binding) Question token validation…

Generated structural note. Source file is authoritative: `apps/notifications/webhook.py` (sha256 `cd85558d20c1e8b9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/webhook.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 17739 bytes |
| Source sha256 | `cd85558d20c1e8b90caff5171dff4a2f2d1f28adea44100d5e62ca0bf7512871` |

## Entry points

- `telegram_webhook` (public_function, line 233) — via `csrf_exempt,require_POST`

## Classes

- None.

## Functions

- `_verify_telegram_signature(request, webhook_secret: str)` (line 31) — Verify the Telegram request secret token. Telegram sends the X-Telegram-Bot-Api-Secret-Token header when a secret is configured via setWebhook. Use constant-time comparison to avoid timing attacks.
- `_extract_question_token(body_text: str)` (line 57) — Extract a Question ID token from the message body. Accepts formats like: Q-8F32A1 Q-8F32A1 Yes Yes (when exactly one pending question exists for the user) Returns the token if found, None otherwise.
- `_validate_answer(answer_type: str | None, options_json: str | None, raw_answer: str)` (line 76) — Validate a user's answer against the question's answer type and options. Returns: (is_valid, error_message) tuple.
- `_normalize_stored_answer(answer_type: str | None, raw_answer: str)` (line 168) — Normalize a raw answer for storage without destroying the original. The raw answer is preserved as-is; this creates a simple normalized version for querying/classification purposes.
- `_get_pending_question_for_telegram(telegram_user_id: int, telegram_chat_id: int)` (line 195) — Find a pending question for a Telegram user/chat. Returns the most recent pending question, or None if none exists. If multiple pending questions exist, returns None and the caller should ask the use…
- `telegram_webhook(request)` (line 233) — Telegram Bot inbound webhook endpoint. POST /api/webhooks/telegram/ Expected JSON payload from Telegram's webhook: - update_id - message (if present): - from: - id - Telegram user ID - is_bot - first…

## Imports (first-party)

- [[apps__applications__services|apps/applications/services.py]] — evidence: `static_import`
- [[apps__forms__answer_learning|apps/forms/answer_learning.py]] — evidence: `static_import`
- [[apps__notifications__models|apps/notifications/models.py]] — evidence: `static_import`

## Dependents

- [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]] — evidence: `static_import`
- [[apps__notifications__views|apps/notifications/views.py]] — evidence: `static_import`

## Related tests

- No test imports this module directly.

## Configuration referenced

Environment variables:
- `TELEGRAM_ALLOWED_USER_ID`
- `TELEGRAM_WEBHOOK_SECRET`

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Knowledge-and-Answers]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

