"""Twilio WhatsApp communication client for JobAgent human-in-the-loop workflow.

Handles:
- Credential loading and validation
- WhatsApp message sending
- Number normalization
- Configuration checks
"""

import os
from typing import Optional

from twilio.rest import Client
from twilio.base.exceptions import TwilioException


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    """Read an environment variable, returning None if not set."""
    value = os.environ.get(name, default)
    return value


def twilio_configured() -> bool:
    """Check if all required Twilio configuration is present."""
    required = [
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_WHATSAPP_FROM",
        "JOBAGENT_WHATSAPP_TO",
    ]
    return all(_get_env(name) for name in required)


def validate_twilio_config() -> None:
    """Validate Twilio configuration and raise clear errors.

    Never prints actual credential values.
    """
    missing = [name for name in [
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_WHATSAPP_FROM",
        "JOBAGENT_WHATSAPP_TO",
    ] if not _get_env(name)]

    if missing:
        missing_str = ", ".join(missing)
        raise ValueError(f"Twilio configuration missing: {missing_str}")

    # Validate WhatsApp From format
    from_num = _get_env("TWILIO_WHATSAPP_FROM")
    if not from_num.startswith("whatsapp:"):
        raise ValueError(
            f"TWILIO_WHATSAPP_FROM must start with 'whatsapp:', got: {from_num}"
        )

    # Validate To number format
    to_num = _get_env("JOBAGENT_WHATSAPP_TO")
    if not to_num.startswith("whatsapp:"):
        raise ValueError(
            f"JOBAGENT_WHATSAPP_TO must start with 'whatsapp:', got: {to_num}"
        )


def normalize_whatsapp_number(value: str) -> str:
    """Normalize a WhatsApp number to 'whatsapp:+<country code><number>'.

    Accept:
        whatsapp:+919999999999
        +919999999999

    Returns:
        whatsapp:+919999999999

    Raises:
        ValueError: If the number is invalid.
    """
    v = value.strip()

    # Already in whatsapp: format
    if v.startswith("whatsapp:"):
        normalized = v
    elif v.startswith("+"):
        # Assume international format without the whatsapp: prefix
        if not v[1:].replace(" ", "").isdigit():
            raise ValueError(f"Invalid WhatsApp number format: {value}")
        normalized = f"whatsapp:{v}"
    else:
        # Assume local format, prepend country code assumption
        # This is a best-effort normalization; reject truly local-only numbers
        if not v.isdigit():
            raise ValueError(f"Invalid WhatsApp number format: {value}")
        # If it's just a number without +, we prepend whatsapp:+
        # but only if it looks like a reasonable length
        if len(v) < 8 or len(v) > 15:
            raise ValueError(f"Invalid WhatsApp number format: {value}")
        normalized = f"whatsapp:{v}"

    # Validate the full E.164 format after whatsapp:
    number_part = normalized.replace("whatsapp:", "")
    if not number_part.startswith("+"):
        raise ValueError(f"Normalized number missing '+': {normalized}")

    return normalized


def get_twilio_client() -> Client:
    """Get a Twilio client instance, raising if credentials are missing."""
    account_sid = _get_env("TWILIO_ACCOUNT_SID")
    auth_token = _get_env("TWILIO_AUTH_TOKEN")

    if not account_sid or not auth_token:
        raise ValueError("Twilio Account SID and Auth Token must be configured")

    return Client(account_sid, auth_token)


def send_whatsapp_message(
    to: str,
    body: str,
) -> str:
    """Send a WhatsApp message through Twilio.

    Args:
        to: Recipient number (will be normalized via normalize_whatsapp_number)
        body: Message body text

    Returns:
        Twilio Message SID

    Raises:
        ValueError: If configuration is invalid
        TwilioException: If Twilio API call fails
    """
    normalized_to = normalize_whatsapp_number(to)

    client = get_twilio_client()

    message = client.messages.create(
        from_=_get_env("TWILIO_WHATSAPP_FROM"),
        to=normalized_to,
        body=body,
    )

    return message.sid