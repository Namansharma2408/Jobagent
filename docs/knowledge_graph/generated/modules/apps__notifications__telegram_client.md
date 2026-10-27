---
kind: source-module
source_path: apps/notifications/telegram_client.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: notifications
language: python
extraction: exact
sha256: a024703383ac84856a00a497ec15e6b729eb98eac874fa6167d88407bf7ff8de
---

# apps/notifications/telegram_client.py

> Telegram Bot API client for JobAgent human-in-the-loop workflow. Handles: - Credential loading and validation - Telegram Bot API methods - Webhook configuration - Message sending - Number/identifier normalization - Configuration checks

Generated structural note. Source file is authoritative: `apps/notifications/telegram_client.py` (sha256 `a024703383ac8485…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/notifications/telegram_client.py` |
| Subsystem | `notifications` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 7236 bytes |
| Source sha256 | `a024703383ac84856a00a497ec15e6b729eb98eac874fa6167d88407bf7ff8de` |

## Entry points

- `telegram_configured` (public_function, line 24)
- `validate_telegram_config` (public_function, line 30)
- `get_bot_token` (public_function, line 45)
- `normalize_telegram_identifier` (public_function, line 53)
- `get_bot_info` (public_function, line 75)
- `set_webhook` (public_function, line 107)
- `delete_webhook` (public_function, line 145)
- `get_webhook_info` (public_function, line 172)
- `send_telegram_message` (public_function, line 199)

## Classes

- None.

## Functions

- `_get_env(name: str, default: Optional[str]=None)` (line 18) — Read an environment variable, returning None if not set.
- `telegram_configured()` (line 24) — Check if all required Telegram configuration is present.
- `validate_telegram_config()` (line 30) — Validate Telegram configuration and raise clear errors. Never prints actual credential values.
- `get_bot_token()` (line 45) — Get the Telegram bot token.
- `normalize_telegram_identifier(value: str)` (line 53) — Normalize a Telegram user identifier. Accepts: - Numeric user ID string (e.g., "123456789") - Chat ID string (e.g., "123456789") Returns: Normalized string identifier. Raises: ValueError: If the iden…
- `get_bot_info()` (line 75) — Get bot information from Telegram API. Returns: Dict with bot ID, username, and name. Raises: ValueError: If the bot token is not configured. requests.RequestException: If the API call fails.
- `set_webhook(url: str, secret_token: str | None=None)` (line 107) — Set the Telegram webhook. Args: url: The public HTTPS URL to receive webhooks secret_token: Optional secret token for webhook validation Returns: Dict with API response. Raises: ValueError: If the bo…
- `delete_webhook()` (line 145) — Delete the current Telegram webhook. Returns: Dict with API response. Raises: ValueError: If the bot token is not configured. requests.RequestException: If the API call fails.
- `get_webhook_info()` (line 172) — Get the current webhook information from Telegram. Returns: Dict with webhook URL, pending update count, and last error. Raises: ValueError: If the bot token is not configured. requests.RequestExcept…
- `send_telegram_message(chat_id: int | str, body: str, parse_mode: str='Markdown')` (line 199) — Send a message via Telegram Bot API. Args: chat_id: Target chat ID (numeric) body: Message text body parse_mode: Parse mode (Markdown or HTML) Returns: Dict with API response including message_id. Ra…

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__applications__application|apps/applications/application.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__check_telegram|apps/notifications/management/commands/check_telegram.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__configure_telegram_webhook|apps/notifications/management/commands/configure_telegram_webhook.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__delete_telegram_webhook|apps/notifications/management/commands/delete_telegram_webhook.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__send_test_telegram|apps/notifications/management/commands/send_test_telegram.py]] — evidence: `static_import`
- [[apps__notifications__management__commands__telegram_webhook_status|apps/notifications/management/commands/telegram_webhook_status.py]] — evidence: `static_import`
- [[apps__notifications__sinks|apps/notifications/sinks.py]] — evidence: `static_import`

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

