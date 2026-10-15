"""Portable type validation for canonical facts. No silent coercion."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from urllib.parse import urlparse

VALID_TYPES = {
    "string", "text", "integer", "float", "boolean",
    "date", "datetime", "url", "email", "phone", "list", "dict", "json",
}

EMPTY_SENTINEL_TYPES = {"string", "text", "url", "email", "phone", "date", "datetime"}


class FactValidationError(ValueError):
    pass


def validate_value(value: Any, value_type: str) -> tuple[Any, Any]:
    """Return (value_text, value_json) or raise FactValidationError.

    Empty string/None is NOT a valid verified value for scalar types;
    callers must keep facts unresolved instead. Boolean False and numeric 0
    are real values and pass.
    """
    if value_type not in VALID_TYPES:
        raise FactValidationError(f"unknown value_type: {value_type}")
    if value is None:
        raise FactValidationError("missing value (None); keep unresolved")
    if isinstance(value, str) and value.strip() == "" and value_type in EMPTY_SENTINEL_TYPES:
        raise FactValidationError("empty string is not a valid answer; keep unresolved")

    if value_type in {"string", "text", "phone", "email", "url", "date", "datetime"}:
        if not isinstance(value, str):
            raise FactValidationError(f"expected string for {value_type}, got {type(value).__name__}")
        text = value.strip()
        if value_type == "boolean":
            pass
        if value_type == "url":
            parsed = urlparse(text)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise FactValidationError(f"invalid url: {text!r}")
        elif value_type == "email":
            if "@" not in text or "." not in text.split("@")[-1]:
                raise FactValidationError(f"invalid email: {text!r}")
        elif value_type == "date":
            try:
                date.fromisoformat(text)
            except ValueError:
                try:
                    datetime.strptime(text, "%d %B %Y")
                except ValueError:
                    raise FactValidationError(f"invalid date: {text!r}")
        elif value_type == "datetime":
            try:
                datetime.fromisoformat(text.replace("Z", "+00:00"))
            except ValueError:
                raise FactValidationError(f"invalid datetime: {text!r}")
        return text, None
    if value_type == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            raise FactValidationError(f"expected integer, got {type(value).__name__}")
        return str(value), value
    if value_type == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise FactValidationError(f"expected float, got {type(value).__name__}")
        return str(value), float(value)
    if value_type == "boolean":
        if not isinstance(value, bool):
            raise FactValidationError(f"expected boolean, got {type(value).__name__!r}; no string coercion")
        return str(value).lower(), value
    # list / dict / json
    if value_type in {"list", "dict", "json"}:
        if value_type == "list" and not isinstance(value, list):
            raise FactValidationError(f"expected list, got {type(value).__name__}")
        if value_type == "dict" and not isinstance(value, dict):
            raise FactValidationError(f"expected dict, got {type(value).__name__}")
        return None, value
    raise FactValidationError(f"unhandled value_type: {value_type}")
