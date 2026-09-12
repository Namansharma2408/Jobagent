"""Telegram Bot API client for JobAgent human-in-the-loop workflow.

Handles:
- Credential loading and validation
- Telegram Bot API methods
- Webhook configuration
- Message sending
- Number/identifier normalization
- Configuration checks
"""

import os
from typing import Optional, Dict, Any, List

import requests


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Read an environment variable, returning None if not set."""
    value = os.environ.get(name, default)
    return value


def telegram_configured() -> bool:
    """Check if all required Telegram configuration is present."""
    required = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET"]
    return all(_get_env(name) for name in required)


def validate_telegram_config() -> None:
    """Validate Telegram configuration and raise clear errors.

    Never prints actual credential values.
    """
    missing = [name for name in [
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_WEBHOOK_SECRET",
    ] if not _get_env(name)]

    if missing:
        missing_str = ", ".join(missing)
        raise ValueError(f"Telegram configuration missing: {missing_str}")


def get_bot_token() -> str:
    """Get the Telegram bot token."""
    token = _get_env("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN must be configured")
    return token


def normalize_telegram_identifier(value: str) -> str:
    """Normalize a Telegram user identifier.

    Accepts:
        - Numeric user ID string (e.g., "123456789")
        - Chat ID string (e.g., "123456789")

    Returns:
        Normalized string identifier.

    Raises:
        ValueError: If the identifier is invalid.
    """
    v = value.strip()

    # Already a pure numeric ID
    if v.isdigit():
        return v

    raise ValueError(f"Invalid Telegram identifier format: {value}")


def get_bot_info() -> Dict[str, Any]:
    """Get bot information from Telegram API.

    Returns:
        Dict with bot ID, username, and name.

    Raises:
        ValueError: If the bot token is not configured.
        requests.RequestException: If the API call fails.
    """
    token = get_bot_token()
    url = f"https://api.telegram.org/bot{token}/getMe"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        if not response.ok:
            raise requests.RequestException(
                f"Telegram API error {response.status_code}: {response.text}"
            )
        data = response.json()
        if data.get("ok"):
            return data["result"]
        else:
            raise requests.RequestException(
                f"Telegram API error: {data}"
            )
    
    except requests.RequestException as exc:
        raise requests.RequestException(f"Failed to get bot info: {exc}")


def set_webhook(
    url: str,
    secret_token: str | None = None,
) -> Dict[str, Any]:
    """Set the Telegram webhook.

    Args:
        url: The public HTTPS URL to receive webhooks
        secret_token: Optional secret token for webhook validation

    Returns:
        Dict with API response.

    Raises:
        ValueError: If the bot token is not configured.
        requests.RequestException: If the API call fails.
    """
    token = get_bot_token()
    base_url = f"https://api.telegram.org/bot{token}/setWebhook"

    params = {"url": url}
    if secret_token:
        params["secret_token"] = secret_token

    try:
        response = requests.post(base_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            return data["result"]
        else:
            raise requests.RequestException(
                f"Telegram API error: {data}"
            )
    except requests.RequestException as exc:
        raise requests.RequestException(f"Failed to set webhook: {exc}")


def delete_webhook() -> Dict[str, Any]:
    """Delete the current Telegram webhook.

    Returns:
        Dict with API response.

    Raises:
        ValueError: If the bot token is not configured.
        requests.RequestException: If the API call fails.
    """
    token = get_bot_token()
    url = f"https://api.telegram.org/bot{token}/deleteWebhook"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            return data["result"]
        else:
            raise requests.RequestException(
                f"Telegram API error: {data}"
            )
    except requests.RequestException as exc:
        raise requests.RequestException(f"Failed to delete webhook: {exc}")


def get_webhook_info() -> Dict[str, Any]:
    """Get the current webhook information from Telegram.

    Returns:
        Dict with webhook URL, pending update count, and last error.

    Raises:
        ValueError: If the bot token is not configured.
        requests.RequestException: If the API call fails.
    """
    token = get_bot_token()
    url = f"https://api.telegram.org/bot{token}/getWebhookInfo"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get("ok"):
            return data["result"]
        else:
            raise requests.RequestException(
                f"Telegram API error: {data}"
            )
    except requests.RequestException as exc:
        raise requests.RequestException(f"Failed to get webhook info: {exc}")


def send_telegram_message(
    chat_id: int | str,
    body: str,
    parse_mode: str = "Markdown",
) -> Dict[str, Any]:
    """Send a message via Telegram Bot API.

    Args:
        chat_id: Target chat ID (numeric)
        body: Message text body
        parse_mode: Parse mode (Markdown or HTML)

    Returns:
        Dict with API response including message_id.

    Raises:
        ValueError: If the bot token is not configured.
        requests.RequestException: If the API call fails.
    """
    token = get_bot_token()

    # Telegram has a 4096 character limit after entity parsing
    if len(body) > 4000:
        raise ValueError(
            f"Message body too long ({len(body)} chars), "
            "Telegram limit is 4096 after entity parsing. "
            "Keep JobAgent messages comfortably below that limit."
        )

    base_url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(
            base_url,
            json={
                "chat_id": chat_id,
                "text": body,
                # Temporarily disable Markdown while debugging
                # "parse_mode": parse_mode,
            },
            timeout=10,
        )

        if not response.ok:
            raise requests.RequestException(
                f"Telegram API error {response.status_code}: {response.text}"
            )

        data = response.json()

        if data.get("ok"):
            return data["result"]

        raise requests.RequestException(
            f"Telegram API error: {data}"
        )

    except requests.RequestException as exc:
        raise requests.RequestException(
            f"Failed to send message: {exc}"
        ) from exc