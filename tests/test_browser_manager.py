import dataclasses
import shutil
from pathlib import Path

import pytest

from apps.browser import manager
from apps.core.config import settings

playwright = pytest.importorskip("playwright")

_HEADLESS_SHELL = Path.home() / ".cache/ms-playwright"


def _headless_shell_available() -> bool:
    return any(_HEADLESS_SHELL.glob("chromium_headless_shell*/**/chrome-headless-shell"))


requires_headless_shell = pytest.mark.skipif(
    not _headless_shell_available(),
    reason="chromium headless shell not installed",
)


def _settings_with_profiles(tmp_path):
    return dataclasses.replace(
        settings,
        discovery_profile_dir=str(tmp_path / "discovery"),
        application_profile_dir=str(tmp_path / "application"),
        discovery_headless=True,
        application_headless=True,
    )


@requires_headless_shell
def test_discovery_and_application_profiles_are_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))

    with manager.discovery_context() as dctx:
        dpage = dctx.new_page()
        dpage.goto("https://example.com")
        dpage.evaluate(
            "() => localStorage.setItem('role', 'discovery')"
        )
        dctx.add_cookies(
            [
                {
                    "name": "role",
                    "value": "discovery",
                    "url": "https://example.com",
                }
            ]
        )

    with manager.application_context() as actx:
        apage = actx.new_page()
        apage.goto("https://example.com")
        value = apage.evaluate("() => localStorage.getItem('role')")
        assert value is None
        cookies = actx.cookies(urls=["https://example.com"])
        assert all(c["name"] != "role" for c in cookies)


def test_proxy_config_disabled_by_default(monkeypatch, tmp_path):
    monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))
    assert manager.discovery_proxy().as_playwright() is None
    assert manager.application_proxy().as_playwright() is None
