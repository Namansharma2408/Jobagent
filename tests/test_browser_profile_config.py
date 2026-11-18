"""Browser profile selection through the shared browser manager.

These tests never launch a real browser. Playwright is replaced with a
recorder so the exact ``launch_persistent_context`` arguments can be
asserted, including Chrome user-data root, profile directory, executable,
channel, and the live/stale lock handling.
"""

from __future__ import annotations

import dataclasses
import os
import socket
from contextlib import contextmanager
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

from apps.browser import manager
from apps.core.config import settings


class FakePage:
    def __init__(self) -> None:
        self.default_timeout = None

    def set_default_timeout(self, value) -> None:
        self.default_timeout = value


class FakeContext:
    def __init__(self) -> None:
        self.pages: list[FakePage] = []
        self.closed = False

    def new_page(self) -> FakePage:
        page = FakePage()
        self.pages.append(page)
        return page

    def close(self) -> None:
        self.closed = True


class FakeChromium:
    def __init__(self, recorder: "Recorder") -> None:
        self._recorder = recorder

    def launch_persistent_context(self, **kwargs) -> FakeContext:
        context = FakeContext()
        self._recorder.calls.append(kwargs)
        self._recorder.contexts.append(context)
        return context


class FakePlaywright:
    def __init__(self, recorder: "Recorder") -> None:
        self._recorder = recorder
        self.chromium = FakeChromium(recorder)
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True


class Recorder:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.contexts: list[FakeContext] = []
        self.playwrights: list[FakePlaywright] = []


@pytest.fixture
def recorder(monkeypatch):
    rec = Recorder()

    class Starter:
        def start(self) -> FakePlaywright:
            pw = FakePlaywright(rec)
            rec.playwrights.append(pw)
            return pw

    monkeypatch.setattr(
        "playwright.sync_api.sync_playwright", lambda: Starter()
    )
    return rec


def _configured(tmp_path, **overrides):
    base = dataclasses.replace(
        settings,
        discovery_profile_dir=str(tmp_path / "shared"),
        application_profile_dir=str(tmp_path / "shared"),
        discovery_headless=True,
        application_headless=True,
        browser_user_data_dir="",
        browser_profile_directory="",
        browser_executable_path="",
        browser_channel="",
        discovery_proxy_server="",
        discovery_proxy_username="",
        discovery_proxy_password="",
        application_proxy_server="",
        application_proxy_username="",
        application_proxy_password="",
    )
    return dataclasses.replace(base, **overrides)


def _chrome_root(tmp_path, profile_directory: str = "Profile 1") -> Path:
    root = tmp_path / "chrome"
    (root / profile_directory).mkdir(parents=True)
    return root


def test_application_context_uses_configured_chrome_profile(
    tmp_path, monkeypatch, recorder
):
    root = _chrome_root(tmp_path, "Profile 2")
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 2",
            browser_executable_path="/usr/bin/google-chrome-stable",
            browser_channel="chrome",
        ),
    )

    with manager.application_context(headless=False):
        pass

    assert len(recorder.calls) == 1
    kwargs = recorder.calls[0]
    assert kwargs["user_data_dir"] == str(root)
    assert kwargs["headless"] is False
    assert kwargs["executable_path"] == "/usr/bin/google-chrome-stable"
    assert kwargs["channel"] == "chrome"
    assert kwargs["args"] == ["--profile-directory=Profile 2"]
    # Context and Playwright are always cleaned up by the manager.
    assert recorder.contexts[0].closed is True
    assert recorder.playwrights[0].stopped is True


def test_discovery_context_uses_configured_chrome_profile(
    tmp_path, monkeypatch, recorder
):
    root = _chrome_root(tmp_path)
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 1",
            browser_executable_path="/usr/bin/google-chrome-stable",
            browser_channel="chrome",
        ),
    )

    with manager.discovery_context():
        pass

    kwargs = recorder.calls[0]
    assert kwargs["user_data_dir"] == str(root)
    assert kwargs["args"] == ["--profile-directory=Profile 1"]
    assert kwargs["executable_path"] == "/usr/bin/google-chrome-stable"
    assert kwargs["channel"] == "chrome"


def test_email_as_user_data_dir_is_rejected(tmp_path, monkeypatch, recorder):
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir="namansharma.techwork@gmail.com",
        ),
    )

    with pytest.raises(ValueError, match="not an email address"):
        with manager.application_context():
            pass

    assert recorder.calls == []


def test_email_as_profile_dir_is_rejected(tmp_path, monkeypatch, recorder):
    monkeypatch.setattr(manager, "settings", _configured(tmp_path))

    with pytest.raises(ValueError, match="not an email address"):
        with manager.application_context(profile_dir="user@example.com"):
            pass

    assert recorder.calls == []


def test_missing_chrome_user_data_dir_is_rejected(
    tmp_path, monkeypatch, recorder
):
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(tmp_path / "does-not-exist"),
        ),
    )

    with pytest.raises(RuntimeError, match="user_data_dir does not exist"):
        with manager.application_context():
            pass

    assert recorder.calls == []


def test_default_chrome_user_data_dir_is_rejected(
    tmp_path, monkeypatch, recorder
):
    root = _chrome_root(tmp_path, "Profile 1")
    monkeypatch.setattr(
        manager, "_default_chrome_user_data_dirs", lambda: {root.resolve()}
    )
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 1",
        ),
    )

    with pytest.raises(RuntimeError, match=r"Chrome 136\+"):
        with manager.application_context():
            pass

    assert recorder.calls == []


def test_symlink_to_default_chrome_dir_is_rejected(
    tmp_path, monkeypatch, recorder
):
    default_root = _chrome_root(tmp_path, "Profile 1")
    symlink = tmp_path / "chrome-link"
    symlink.symlink_to(default_root, target_is_directory=True)
    monkeypatch.setattr(
        manager,
        "_default_chrome_user_data_dirs",
        lambda: {default_root.resolve()},
    )
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(symlink),
            browser_profile_directory="Profile 1",
        ),
    )

    with pytest.raises(RuntimeError, match=r"Chrome 136\+"):
        with manager.application_context():
            pass

    assert recorder.calls == []


def test_missing_profile_directory_is_rejected(
    tmp_path, monkeypatch, recorder
):
    root = tmp_path / "chrome"
    root.mkdir()
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 9",
        ),
    )

    with pytest.raises(RuntimeError, match="profile directory does not exist"):
        with manager.application_context():
            pass

    assert recorder.calls == []


def test_live_chrome_lock_prevents_launch(tmp_path, monkeypatch, recorder):
    root = _chrome_root(tmp_path)
    lock = root / "SingletonLock"
    lock.symlink_to(f"{socket.gethostname()}-{os.getpid()}")
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 1",
        ),
    )

    with pytest.raises(RuntimeError, match="appears to be in use"):
        with manager.application_context():
            pass

    assert recorder.calls == []
    # We never delete or rewrite the lock.
    assert lock.is_symlink()


def test_stale_chrome_lock_is_taken_over(tmp_path, monkeypatch, recorder):
    root = _chrome_root(tmp_path)
    lock = root / "SingletonLock"
    lock.symlink_to(f"{socket.gethostname()}-999999")
    monkeypatch.setattr(manager, "_pid_alive", lambda pid: False)
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 1",
        ),
    )

    with manager.application_context():
        pass

    assert recorder.calls[0]["user_data_dir"] == str(root)
    # Chrome resolves stale locks itself; the manager must not delete it.
    assert lock.is_symlink()


def test_legacy_application_profile_when_chrome_not_configured(
    tmp_path, monkeypatch, recorder
):
    monkeypatch.setattr(manager, "settings", _configured(tmp_path))

    with manager.application_context():
        pass

    kwargs = recorder.calls[0]
    assert kwargs["user_data_dir"] == str(tmp_path / "shared")
    assert "args" not in kwargs
    assert "executable_path" not in kwargs
    assert "channel" not in kwargs


def test_explicit_profile_dir_override_cannot_change_shared_profile(
    tmp_path, monkeypatch, recorder
):
    root = _chrome_root(tmp_path)
    custom = tmp_path / "custom-profile"
    monkeypatch.setattr(
        manager,
        "settings",
        _configured(
            tmp_path,
            browser_user_data_dir=str(root),
            browser_profile_directory="Profile 1",
            browser_executable_path="/usr/bin/google-chrome-stable",
            browser_channel="chrome",
        ),
    )

    with manager.application_context(profile_dir=str(custom)):
        pass

    kwargs = recorder.calls[0]
    assert kwargs["user_data_dir"] == str(root)
    assert kwargs["args"] == ["--profile-directory=Profile 1"]
    assert kwargs["channel"] == "chrome"


def test_application_page_yields_first_page(
    tmp_path, monkeypatch, recorder
):
    monkeypatch.setattr(manager, "settings", _configured(tmp_path))

    with manager.application_page() as page:
        assert isinstance(page, FakePage)

    assert recorder.contexts[0].closed is True


def test_linkedin_auth_delegates_to_application_context(monkeypatch):
    from apps.authagent.auth import LinkedInAuth

    recorded = {}
    fake_context = FakeContext()

    @contextmanager
    def fake_application_context(*, headless=None, profile_dir=None):
        recorded["headless"] = headless
        recorded["profile_dir"] = profile_dir
        try:
            yield fake_context
        finally:
            fake_context.close()

    monkeypatch.setattr(
        manager, "application_context", fake_application_context
    )

    auth = LinkedInAuth(headless=True)
    context = auth.start()

    assert context is fake_context
    assert recorded == {"headless": True, "profile_dir": None}
    auth.stop()
    assert fake_context.closed is True


def test_linkedin_auth_profile_override_is_ignored_by_manager(monkeypatch):
    from apps.authagent.auth import LinkedInAuth

    recorded = {}
    fake_context = FakeContext()

    @contextmanager
    def fake_application_context(*, headless=None, profile_dir=None):
        recorded["profile_dir"] = profile_dir
        yield fake_context

    monkeypatch.setattr(
        manager, "application_context", fake_application_context
    )

    auth = LinkedInAuth(
        user_data_dir="/tmp/jobagent-explicit-profile", headless=False
    )
    auth.start()

    # Auth can still pass the compatibility argument; the browser manager
    # ignores it whenever it differs from the configured shared profile.
    assert recorded["profile_dir"] == Path("/tmp/jobagent-explicit-profile")


def test_manual_discovery_signin_uses_shared_profile(monkeypatch):
    fake_context = FakeContext()
    recorded = {}

    @contextmanager
    def fake_discovery_context(*, headless=None):
        recorded["headless"] = headless
        yield fake_context

    monkeypatch.setattr(manager, "manual_signin_context", fake_discovery_context)

    with manager.manual_discovery_signin_context(headless=False) as context:
        assert context is fake_context

    assert recorded == {"headless": False}


def test_manager_has_no_submission_side_effects():
    """Profile selection must not reach application submission paths."""
    source = Path(manager.__file__).read_text(encoding="utf-8")
    for token in ("auto_submit", "apply_to_job", "IndeedApplyFlow"):
        assert token not in source
