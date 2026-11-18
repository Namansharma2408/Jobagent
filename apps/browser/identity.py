"""Verify and cache the Google account attached to the shared profile."""

from __future__ import annotations

import json
import os
import tempfile
import time
from urllib.parse import urlparse

from . import profile_policy


VERIFY_TTL_SECONDS = 6 * 60 * 60


def read_marker() -> dict | None:
    try:
        value = json.loads(profile_policy.marker_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def write_marker() -> dict:
    path = profile_policy.marker_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    marker = {
        "email": profile_policy.REQUIRED_EMAIL,
        "verified_at": time.time(),
        "profile_path": str(profile_policy.profile_dir()),
    }
    fd, temporary_name = tempfile.mkstemp(
        prefix=".jobagent_profile.", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(marker, stream, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
    return marker


def invalidate_marker() -> None:
    try:
        profile_policy.marker_path().unlink()
    except FileNotFoundError:
        pass


def _marker_is_fresh(marker: dict | None) -> bool:
    if not marker:
        return False
    try:
        verified_at = float(marker["verified_at"])
    except (KeyError, TypeError, ValueError):
        return False
    age = time.time() - verified_at
    return (
        marker.get("email") == profile_policy.REQUIRED_EMAIL
        and marker.get("profile_path") == str(profile_policy.profile_dir())
        and 0 <= age < VERIFY_TTL_SECONDS
    )


def verify_account(context, *, force: bool = False) -> None:
    """Require the profile to be signed in as the configured owner account."""
    if not force and _marker_is_fresh(read_marker()):
        return

    page = context.new_page()
    try:
        page.goto(
            "https://myaccount.google.com/",
            wait_until="domcontentloaded",
            timeout=30_000,
        )
        page.wait_for_timeout(750)
        parsed = urlparse(page.url)
        if parsed.hostname == "accounts.google.com" or "signin" in parsed.path.lower():
            raise profile_policy.WrongAccountError(
                "The required Google account is not signed in. Run "
                "python main.py --browser-login and sign in manually as "
                f"{profile_policy.REQUIRED_EMAIL}."
            )
        html = page.content()
        if profile_policy.REQUIRED_EMAIL.casefold() not in html.casefold():
            raise profile_policy.WrongAccountError(
                "Could not verify the required Google account "
                f"{profile_policy.REQUIRED_EMAIL}. Run "
                "python main.py --browser-login and verify the account manually."
            )
        write_marker()
    except profile_policy.WrongAccountError:
        invalidate_marker()
        raise
    except Exception as exc:
        invalidate_marker()
        raise profile_policy.WrongAccountError(
            "Could not verify the required Google account "
            f"{profile_policy.REQUIRED_EMAIL}; browser verification failed "
            f"({type(exc).__name__}). Run python main.py --browser-login."
        ) from exc
    finally:
        try:
            page.close()
        except Exception:
            pass
