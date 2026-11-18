"""Fail-closed policy for JobAgent's sole persistent Chrome profile."""

from __future__ import annotations

import os
from pathlib import Path


REQUIRED_EMAIL = "namansharma.techwork@gmail.com"
_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
_FORBIDDEN_OVERRIDE_ENV = (
    "BROWSER_PROFILE_DIR",
    "BROWSER_USER_DATA_DIR",
    "BROWSER_PROFILE_DIRECTORY",
    "CHROME_USER_DATA_DIR",
    "PLAYWRIGHT_USER_DATA_DIR",
    "JOBAGENT_BROWSER_USER_DATA_DIR",
    "JOBAGENT_APPLICATION_PROFILE",
    "JOBAGENT_DISCOVERY_PROFILE",
)
_PROFILE_DIRECTORY_ENV = "JOBAGENT_BROWSER_PROFILE_DIRECTORY"


class BrowserProfileError(RuntimeError):
    """Base error for a browser profile that must not be used."""


class ProfileMissingError(BrowserProfileError):
    """The required profile directory does not exist."""


class ProfileInUseError(BrowserProfileError):
    """Chrome already holds the required profile lock."""


class ForbiddenProfileError(BrowserProfileError):
    """A default or redirected browser profile was requested."""


class WrongAccountError(BrowserProfileError):
    """The required Google account could not be verified."""


def profile_dir() -> Path:
    """Return the one allowed profile directory as an absolute path."""
    return (_REPOSITORY_ROOT / "data" / "browser_profile").resolve()


def marker_path() -> Path:
    return profile_dir() / ".jobagent_profile.json"


def default_chrome_dirs() -> list[Path]:
    home = Path.home()
    return [
        (home / ".config" / "google-chrome").resolve(),
        (home / ".config" / "chromium").resolve(),
        (home / "snap" / "chromium" / "common" / "chromium").resolve(),
    ]


def is_locked(path: Path) -> bool:
    """Check Chrome's lock paths without following dangling symlinks."""
    return any(
        os.path.lexists(path / name)
        for name in ("SingletonLock", "SingletonSocket")
    )


def assert_no_env_override() -> None:
    expected = profile_dir()
    for name in _FORBIDDEN_OVERRIDE_ENV:
        value = os.environ.get(name)
        if value and Path(value).expanduser().resolve() != expected:
            raise ForbiddenProfileError(
                f"{name}={value!r} conflicts with the required profile "
                f"{expected}. Unset it; the profile is fixed."
            )
    directory = os.environ.get(_PROFILE_DIRECTORY_ENV, "").strip()
    if directory and directory != "Default":
        raise ForbiddenProfileError(
            f"{_PROFILE_DIRECTORY_ENV} must be unset or 'Default'; "
            "the Chrome profile directory is fixed."
        )


def assert_profile_launchable(*, require_exists: bool = True) -> Path:
    """Validate every invariant before starting Chrome."""
    assert_no_env_override()
    path = profile_dir()
    if path in default_chrome_dirs():
        raise ForbiddenProfileError(f"Refusing default browser directory: {path}")
    if require_exists and not path.is_dir():
        raise ProfileMissingError(
            f"Profile dir missing: {path}. Run: python main.py --browser-login"
        )
    if is_locked(path):
        raise ProfileInUseError(
            f"Profile {path} is in use by another Chrome. Close it first."
        )
    return path
