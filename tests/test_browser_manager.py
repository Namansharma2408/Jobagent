import dataclasses
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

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
        discovery_profile_dir=str(tmp_path / "shared"),
        application_profile_dir=str(tmp_path / "shared"),
        discovery_headless=True,
        application_headless=True,
        # Never let a developer's .env point tests at a real Chrome
        # profile; these tests require isolated temporary directories.
        browser_user_data_dir="",
        browser_profile_directory="",
        browser_executable_path="",
        browser_channel="",
    )


class _ProfileTestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"<!doctype html><title>profile test</title>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


@requires_headless_shell
def test_discovery_and_application_share_persistent_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))
    server = ThreadingHTTPServer(("127.0.0.1", 0), _ProfileTestHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"

    try:
        with manager.discovery_context() as dctx:
            dpage = dctx.new_page()
            dpage.goto(url)
            dpage.evaluate("() => localStorage.setItem('role', 'shared')")

        with manager.application_context() as actx:
            apage = actx.new_page()
            apage.goto(url)
            value = apage.evaluate("() => localStorage.getItem('role')")
            assert value == "shared"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_proxy_config_disabled_by_default(monkeypatch, tmp_path):
    monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))
    assert manager.discovery_proxy().as_playwright() is None
    assert manager.application_proxy().as_playwright() is None


# ============================================================
# Attaching to a browser the operator opened
# ============================================================


class TestAttachCdpProfileCheck:
    """The attach must only ever drive the dedicated profile.

    The operator's everyday Chrome profile must never be automated
    (see ``docs/knowledge_graph/SAFETY_AND_POLICIES.md``). The CDP
    endpoint does not expose the command line, so the profile is
    verified from the process table and the attach is refused when it
    does not match.
    """

    def test_cdp_port_is_parsed(self):
        assert manager._cdp_port("http://127.0.0.1:9222") == 9222
        assert manager._cdp_port("127.0.0.1:9333") == 9333
        assert manager._cdp_port("http://127.0.0.1") == 9222
        assert manager._cdp_port("not a url") is None

    def test_user_data_dir_is_read_from_a_normal_argv(self):
        raw = (
            "/opt/google/chrome/chrome\x00--user-data-dir=/data/profile\x00"
            "--remote-debugging-port=9222\x00"
        )
        assert manager._user_data_dir_from_cmdline(raw) == Path("/data/profile")

    def test_user_data_dir_is_read_from_chromes_packed_argv(self):
        """Chrome repacks its argv into one space-separated string."""
        raw = (
            "/opt/google/chrome/chrome --user-data-dir=/data/profile "
            "--profile-directory=Profile 1 --remote-debugging-port=9222 "
            "https://www.indeed.com/"
        )
        assert manager._user_data_dir_from_cmdline(raw) == Path("/data/profile")

    def test_user_data_dir_is_absent_for_a_plain_process(self):
        raw = "/usr/bin/python3\x00--version\x00"
        assert manager._user_data_dir_from_cmdline(raw) is None

    def test_attach_is_refused_without_a_matching_browser(
        self, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))
        monkeypatch.setattr(manager, "_cdp_target_profile", lambda port: None)

        with pytest.raises(RuntimeError) as excinfo:
            manager.assert_cdp_profile_is_dedicated("http://127.0.0.1:9222")
        assert "--remote-debugging-port" in str(excinfo.value)

    def test_attach_is_refused_for_a_foreign_profile(
        self, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(manager, "settings", _settings_with_profiles(tmp_path))
        monkeypatch.setattr(
            manager,
            "_cdp_target_profile",
            lambda port: Path("/home/operator/.config/google-chrome"),
        )

        with pytest.raises(RuntimeError) as excinfo:
            manager.assert_cdp_profile_is_dedicated("http://127.0.0.1:9222")
        assert "Refusing to drive" in str(excinfo.value)

    def test_attach_is_allowed_for_the_dedicated_profile(
        self, monkeypatch, tmp_path
    ):
        configured = _settings_with_profiles(tmp_path)
        monkeypatch.setattr(manager, "settings", configured)
        dedicated = Path(configured.application_profile_dir)
        monkeypatch.setattr(
            manager, "_cdp_target_profile", lambda port: dedicated
        )

        assert (
            manager.assert_cdp_profile_is_dedicated("http://127.0.0.1:9222")
            == dedicated
        )

    def test_the_configured_chrome_user_data_dir_wins(
        self, monkeypatch, tmp_path
    ):
        configured = dataclasses.replace(
            _settings_with_profiles(tmp_path),
            browser_user_data_dir=str(tmp_path / "chrome_root"),
        )
        monkeypatch.setattr(manager, "settings", configured)
        monkeypatch.setattr(
            manager,
            "_cdp_target_profile",
            lambda port: Path(configured.browser_user_data_dir),
        )

        assert (
            manager.assert_cdp_profile_is_dedicated("http://127.0.0.1:9222")
            == Path(configured.browser_user_data_dir)
        )


class TestAgentTabContext:
    """The agent must never close the operator's own tab.

    A board closes its page in ``stop()``. Closing the operator's last
    tab would quit the browser the operator is using, so the agent
    reuses the operator's existing tab and never closes it.
    """

    class _FakePage:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class _FakeContext:
        def __init__(self, with_page=True):
            self.operator_page = (
                TestAgentTabContext._FakePage() if with_page else None
            )
            self.created = []

        def new_page(self):
            page = TestAgentTabContext._FakePage()
            self.created.append(page)
            return page

        @property
        def pages(self):
            return [self.operator_page] if self.operator_page else []

    def test_the_operator_page_is_reused(self):
        context = self._FakeContext()
        view = manager._AgentTabContext(context)

        assert view.pages == [context.operator_page]
        # No new tab was opened for the agent.
        assert context.created == []

    def test_a_tab_is_opened_when_the_operator_has_none(self):
        context = self._FakeContext(with_page=False)
        view = manager._AgentTabContext(context)

        assert len(view.pages) == 1
        assert len(context.created) == 1

    def test_closing_the_view_leaves_the_operator_page_open(self):
        context = self._FakeContext()
        view = manager._AgentTabContext(context)
        view.close()

        assert context.operator_page.closed is False

    def test_a_tab_the_agent_opened_is_closed(self):
        context = self._FakeContext(with_page=False)
        view = manager._AgentTabContext(context)
        view.close()

        assert context.created[0].closed is True
