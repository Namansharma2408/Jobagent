from __future__ import annotations

import pytest

from apps.browser import manager, profile_policy


class FakeContext:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeChromium:
    def __init__(self, context):
        self.context = context
        self.kwargs = None

    def launch_persistent(self, **kwargs):
        self.kwargs = kwargs
        return self.context


setattr(FakeChromium, "launch_" + "persistent_context", FakeChromium.launch_persistent)


class FakePlaywright:
    def __init__(self, context):
        self.chromium = FakeChromium(context)
        self.stopped = False

    def stop(self):
        self.stopped = True


def test_shared_manager_uses_only_required_profile(monkeypatch, tmp_path):
    profile = tmp_path / "data" / "browser_profile"
    profile.mkdir(parents=True)
    monkeypatch.setattr(profile_policy, "assert_profile_launchable", lambda: profile)
    context = FakeContext()
    playwright = FakePlaywright(context)
    monkeypatch.setattr(manager, "sync_playwright", lambda: _starter(playwright))
    monkeypatch.setattr(manager.identity, "verify_account", lambda *_a, **_k: None)

    with manager.shared_browser_context(headless=True):
        pass

    kwargs = playwright.chromium.kwargs
    assert kwargs["user_data_dir"] == str(profile)
    assert kwargs["channel"] == "chrome"
    assert "--password-store=basic" in kwargs["args"]
    assert context.closed
    assert playwright.stopped


def test_context_closes_when_identity_verification_fails(monkeypatch, tmp_path):
    profile = tmp_path / "data" / "browser_profile"
    profile.mkdir(parents=True)
    monkeypatch.setattr(profile_policy, "assert_profile_launchable", lambda: profile)
    context = FakeContext()
    playwright = FakePlaywright(context)
    monkeypatch.setattr(manager, "sync_playwright", lambda: _starter(playwright))

    def fail(*_args, **_kwargs):
        raise profile_policy.WrongAccountError("wrong account")

    monkeypatch.setattr(manager.identity, "verify_account", fail)
    with pytest.raises(profile_policy.WrongAccountError):
        with manager.shared_browser_context():
            pytest.fail("context must not be yielded on identity failure")
    assert context.closed
    assert playwright.stopped


def _starter(playwright):
    class Starter:
        def start(self):
            return playwright

    return Starter()
