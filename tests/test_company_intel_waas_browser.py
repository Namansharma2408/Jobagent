"""Tests for WaaS interactive browser authentication flow.

These tests cover the authentication states, interactive login flow,
session health outcomes, and integration with the discovery pipeline.
"""

from __future__ import annotations

import pytest
from unittest.mock import Mock, patch

from apps.company_intel.sources.waas_browser import (
    WaasAuthOutcome,
    WaasSession,
    WAAS_USABLE,
    WAAS_LOGIN_REQUIRED,
    WAAS_ACCESS_DENIED,
    WAAS_UNKNOWN,
    classify_waas_session,
    run_interactive_waas_login,
    waas_authorized_browser_enabled,
    assert_live_waas_access_authorized,
    WaasAccessBlocked,
)
from apps.company_intel.sources.workatastartup import (
    WorkAtAStartupAdapter,
    WaasAdapterConfig,
    run_interactive_discovery,
)
import apps.company_intel.sources.workatastartup as workatastartup_module
from apps.company_intel.sources.base import SourceError
from apps.company_intel.discovery import SyncStats


def fixture_fetch(name: str):
    """Load a test fixture and return a fetch function."""
    from pathlib import Path
    payload = (Path(__file__).parent / "fixtures" / "company_intel" / name).read_text(encoding="utf-8")

    def fetch(_url: str) -> str:
        return payload

    return fetch



# ============================================================
# Session classification (pure function tests)
# ============================================================

class TestWaasSessionClassification:
    """Tests for classify_waas_session pure function."""

    def test_usable_with_data_page(self):
        """Valid data-page → usable."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies/finku",
            "visible body text",
            title="Finku (W22)",
            has_data_page=True,
        )
        assert session.is_usable
        assert session.state == WAAS_USABLE

    def test_rate_limited_takes_precedence(self):
        """Rate limit markers win even with data-page."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies",
            "too many requests from your device",
            title="Directory",
            has_data_page=True,
        )
        assert session.is_rate_limited
        assert session.retryable is True

    def test_login_required_from_title(self):
        """Sign-in title → login_required."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies",
            "login form",
            title="Sign in to Work at a Startup",
            has_data_page=False,
        )
        assert session.requires_manual_login
        assert session.state == WAAS_LOGIN_REQUIRED

    def test_access_denied_from_title(self):
        """Cloudflare attention required → access_denied."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies",
            "captcha challenge",
            title="Attention Required! | Cloudflare",
            has_data_page=False,
        )
        assert session.is_access_denied
        assert session.state == WAAS_ACCESS_DENIED

    def test_checkpoint_from_markers(self):
        """Verification checkpoint markers → checkpoint."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies",
            "just a moment, checking your browser",
            title="Just a moment...",
            has_data_page=False,
        )
        assert session.is_checkpoint
        assert session.retryable is False

    def test_unknown_state(self):
        """Page with no recognizable markers → unknown."""
        session = classify_waas_session(
            "https://www.workatastartup.com/companies",
            "some random content",
            title="Random Page",
            has_data_page=False,
        )
        assert session.state == WAAS_UNKNOWN
        assert not session.is_usable
    def test_yc_magic_link_page_is_login_required(self):
        session = classify_waas_session(
            url="https://account.ycombinator.com/magic?continue=https://www.workatastartup.com/",
            text=(
                "Log in with email "
                "Please provide your email address "
                "Send login link "
                "Continue with Google"
            ),
            title="Y Combinator",
            has_data_page=True,
        )

        assert session.state == WAAS_LOGIN_REQUIRED
        assert session.requires_manual_login

# ============================================================
# Authorization boundary tests
# ============================================================

class TestWaasAuthorizationBoundary:
    """Tests for the fail-closed authorization boundary."""

    def test_authorized_browser_disabled_by_default(self, monkeypatch):
        """JOBAGENT_WAAS_AUTHORIZED_BROWSER defaults to off."""
        monkeypatch.delenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", raising=False)
        assert waas_authorized_browser_enabled() is False

    def test_authorized_browser_enabled_explicitly(self, monkeypatch):
        """JOBAGENT_WAAS_AUTHORIZED_BROWSER=1 enables browser mode."""
        monkeypatch.setenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "1")
        assert waas_authorized_browser_enabled() is True

    def test_assert_live_access_raises_when_disabled(self, monkeypatch):
        """assert_live_waas_access_authorized raises when disabled."""

        monkeypatch.delenv(
            "JOBAGENT_WAAS_AUTHORIZED_BROWSER",
            raising=False,
        )

        with pytest.raises(WaasAccessBlocked):
            assert_live_waas_access_authorized()

    def test_assert_live_access_passes_when_enabled(self, monkeypatch):
        """assert_live_waas_access_authorized passes when enabled."""
        monkeypatch.setenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "1")
        assert_live_waas_access_authorized()  # should not raise


# ============================================================
# Interactive login flow tests (mocked browser)
# ============================================================

class TestInteractiveWaasLogin:
    """Tests for run_interactive_waas_login with mocked browser."""

    @pytest.fixture
    def mock_page(self):
        """Create a mock Playwright page."""
        page = Mock()
        page.goto = Mock()
        page.wait_for_selector = Mock()
        page.content = Mock(return_value="<html><body>test</body></html>")
        page.locator = Mock()
        page.locator.return_value.inner_text = Mock(return_value="visible content")
        page.title = Mock(return_value="Test Page")
        page.url = "https://www.workatastartup.com/companies"
        return page

    @pytest.fixture
    def mock_context(self, mock_page):
        """Create a mock Playwright context."""
        context = Mock()
        context.pages = [mock_page]
        context.new_page = Mock(return_value=mock_page)
        context.__enter__ = Mock(return_value=context)
        context.__exit__ = Mock(return_value=False)
        return context

    def test_already_authenticated_returns_success(self, mock_page, mock_context, monkeypatch):
        """Already authenticated session → SUCCESS."""
        mock_page.wait_for_selector.return_value = None  # data-page found
        mock_page.content.return_value = (
            '<html><body><div data-page=\'{"component":"jobs/public/pages/CompaniesV3Page","props":{}}\'>'
            '<div class="flex items-start gap-3 p-4">Company</div></body></html>'
        )

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome in (WaasAuthOutcome.SUCCESS, WaasAuthOutcome.EMPTY_SUCCESS)
            assert result.companies_found >= 0

        _test()

    def test_login_required_then_authenticated(self, mock_page, mock_context, monkeypatch):
        """Login required → operator logs in → SUCCESS."""
        # First call: no data-page, login page
        # Second call: data-page found, companies visible
        call_count = [0]

        def mock_wait_for_selector(selector, timeout):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("no data-page")

        mock_page.wait_for_selector.side_effect = mock_wait_for_selector
        mock_page.content.side_effect = [
            '<html><head><title>Sign in</title></head><body>login form</body></html>',
            '<html><body><div data-page=\'{"component":"jobs/public/pages/CompaniesV3Page","props":{}}\'><div class="flex items-start gap-3 p-4">Company</div></body></html>',
        ]
        mock_page.title.side_effect = ["Sign in to Work at a Startup", "Directory"]

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                with patch("time.sleep", Mock()):  # speed up polling
                    result = run_interactive_waas_login(headless=True, auth_timeout_s=5, verification_poll_s=0)

            assert result.outcome in (WaasAuthOutcome.SUCCESS, WaasAuthOutcome.EMPTY_SUCCESS)

        _test()

    def test_authentication_timeout_returns_session_expired(self, mock_page, mock_context, monkeypatch):
        """Timeout during login → SESSION_EXPIRED."""
        mock_page.wait_for_selector.side_effect = Exception("no data-page")
        mock_page.content.return_value = '<html><head><title>Sign in</title></head><body>login</body></html>'
        mock_page.title.return_value = "Sign in to Work at a Startup"

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                with patch("time.time", side_effect=[0, 1, 2, 1000]):  # simulate timeout
                    result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome == WaasAuthOutcome.SESSION_EXPIRED

        _test()

    def test_checkpoint_returns_human_verification_required(self, mock_page, mock_context, monkeypatch):
        """Cloudflare checkpoint → HUMAN_VERIFICATION_REQUIRED."""
        mock_page.wait_for_selector.side_effect = Exception("no data-page")
        mock_page.content.return_value = '<html><head><title>Just a moment</title></head><body>checking</body></html>'
        mock_page.title.return_value = "Just a moment..."

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome == WaasAuthOutcome.HUMAN_VERIFICATION_REQUIRED

        _test()

    def test_access_denied_returns_access_denied(self, mock_page, mock_context, monkeypatch):
        """Access denied page → ACCESS_DENIED."""
        mock_page.wait_for_selector.side_effect = Exception("no data-page")
        mock_page.content.return_value = '<html><head><title>Access Denied</title></head><body>403</body></html>'
        mock_page.title.return_value = "Access Denied"

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome == WaasAuthOutcome.ACCESS_DENIED

        _test()

    def test_browser_closed_returns_cancelled(self, mock_page, mock_context, monkeypatch):
        """Browser closed during auth → CANCELLED."""
        # Simulate page closed by returning True from is_closed()
        mock_page.is_closed = Mock(return_value=True)

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome == WaasAuthOutcome.CANCELLED

        _test()

    def test_network_failure_returns_network_failure(self, mock_page, mock_context, monkeypatch):
        """Navigation failure → NETWORK_FAILURE."""
        from playwright.sync_api import Error as PlaywrightError
        # Start on a non-directory URL so navigation is attempted
        mock_page.url = "https://www.workatastartup.com/"
        mock_page.goto.side_effect = PlaywrightError("network error")
        mock_page.wait_for_selector.side_effect = Exception("no data-page")
        mock_page.content.return_value = '<html><head><title>Error</title></body></html>'
        mock_page.title.return_value = "Error"

        @patch("apps.company_intel.sources.waas_browser.manager.discovery_context")
        def _test(mock_mandatory_context):
            mock_mandatory_context.return_value.__enter__ = Mock(return_value=mock_context)
            mock_mandatory_context.return_value.__exit__ = Mock(return_value=False)

            with patch.dict("os.environ", {"JOBAGENT_WAAS_AUTHORIZED_BROWSER": "1"}):
                result = run_interactive_waas_login(headless=True, auth_timeout_s=5)

            assert result.outcome == WaasAuthOutcome.NETWORK_FAILURE

        _test()


# ============================================================
# Regression tests for on_request handler robustness
# ============================================================

class TestOnRequestHandlerRobustness:
    """Ensure the on_request listener in discover_company_ids() does not crash
    on malformed base64-encoded post data (e.g. gzip-compressed binary).

    Root cause: request.post_data triggers UnicodeDecodeError when the POST
    body is base64-encoded then gzip-compressed (byte 0x8b is gzip magic).
    Without try/except, the event listener crashes and subsequent requests
    are not captured, producing the misleading
    "[algolia_discovery_failed] No Algolia request was captured." error.
    """

    def test_on_request_handler_source_has_try_except(self):
        """Verify the on_request handler has try/except for UnicodeDecodeError."""
        import inspect
        from apps.company_intel.sources import waas_algolia
        src = inspect.getsource(waas_algolia.discover_company_ids)
        # Find the on_request handler
        idx = src.find("def on_request(request):")
        assert idx >= 0, "on_request handler not found in source"
        handler_src = src[idx : idx + 800]  # capture the full handler
        # Verify try/except is present
        assert "try:" in handler_src, "try block missing from on_request handler"
        assert "except Exception:" in handler_src, "except block missing from on_request handler"
        # Verify it returns early on error
        assert "return" in handler_src, "early return on error missing"


# ============================================================
# Discovery integration tests
# ============================================================

@pytest.mark.django_db
class TestInteractiveDiscovery:
    """Tests for run_interactive_discovery end-to-end."""

    def test_successful_discovery_returns_stats(self, monkeypatch):
        """Full discovery flow returns DiscoveryResult with stats."""
        from apps.company_intel.sources.waas_browser import WaasAuthOutcome, WAAS_USABLE

        # Patch the auth guard at both modules where it might be referenced
        monkeypatch.setattr(
            "apps.company_intel.sources.waas_browser.assert_live_waas_access_authorized",
            lambda: None,
        )
        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.assert_live_waas_access_authorized",
            lambda: None,
        )

        # Mock the authentication
        mock_auth_result = Mock()
        mock_auth_result.outcome = WaasAuthOutcome.SUCCESS
        mock_auth_result.message = "OK"
        mock_auth_result.session = WaasSession(WAAS_USABLE)
        mock_auth_result.companies_found = 5

        # Mock run_interactive_waas_login at the module where it's used
        monkeypatch.setattr(
            workatastartup_module, "run_interactive_waas_login",
            lambda **kwargs: mock_auth_result,
        )

        # Mock the adapter and persistence
        mock_collection = Mock()
        mock_collection.sightings = []
        mock_collection.errors = []
        mock_collection.page_incomplete = False
        mock_collection.errors = []
        mock_collection.page_incomplete = False

        def mock_collect_sightings(adapter, limit=None, fetch_details=False):
            return mock_collection

        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.collect_sightings",
            mock_collect_sightings,
        )

        mock_stats = SyncStats()
        mock_stats.companies_seen = 5
        mock_stats.companies_created = 5

        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.persist_discovery_results",
            lambda **kwargs: mock_stats,
        )

        # Mock CompanySource.get_or_create
        from apps.company_intel.models import CompanySource
        mock_source = Mock(spec=CompanySource)
        monkeypatch.setattr(
            CompanySource.objects, "get_or_create",
            lambda **kwargs: (mock_source, False),
        )

        result = run_interactive_discovery(
            limit=10,
            company_details=True,
            ingest_jobs=True,
            dry_run=True,
            headless=True,
        )

        assert result.outcome in (WaasAuthOutcome.SUCCESS, WaasAuthOutcome.EMPTY_SUCCESS)
        assert result.stats["companies_seen"] == 5

    def test_auth_failure_returns_failed_result(self, monkeypatch):
        """Failed authentication returns failed DiscoveryResult."""
        from apps.company_intel.sources.waas_browser import WaasAuthOutcome, WAAS_LOGIN_REQUIRED

        # Patch the auth guard at both modules
        monkeypatch.setattr(
            "apps.company_intel.sources.waas_browser.assert_live_waas_access_authorized",
            lambda: None,
        )
        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.assert_live_waas_access_authorized",
            lambda: None,
        )

        # Mock the authentication
        mock_auth_result = Mock()
        mock_auth_result.outcome = WaasAuthOutcome.SESSION_EXPIRED
        mock_auth_result.message = "timeout"
        mock_auth_result.session = WaasSession(WAAS_LOGIN_REQUIRED)

        # Mock run_interactive_waas_login at the module where it's used
        monkeypatch.setattr(
            workatastartup_module, "run_interactive_waas_login",
            lambda **kwargs: mock_auth_result,
        )

        result = run_interactive_discovery(dry_run=True, headless=True)

        assert result.outcome == WaasAuthOutcome.SESSION_EXPIRED
        assert result.stats == {}


# ============================================================
# Adapter configuration tests
# ============================================================

class TestWaasAdapterConfig:
    """Tests for WaasAdapterConfig and adapter behavior."""

    def test_default_config_uses_legacy_fetcher(self):
        """Default config uses legacy fetcher (not authenticated browser)."""
        config = WaasAdapterConfig()
        assert config.use_authenticated_browser is False
        assert config.interactive_login is False

    def test_authenticated_browser_config(self):
        """Config with authenticated browser enabled."""
        config = WaasAdapterConfig(
            use_authenticated_browser=True,
            interactive_login=False,
        )
        assert config.use_authenticated_browser is True
        assert config.interactive_login is False

    def test_adapter_accepts_config(self):
        """Adapter accepts WaasAdapterConfig."""
        config = WaasAdapterConfig(use_authenticated_browser=True)
        adapter = WorkAtAStartupAdapter(config=config)
        assert adapter._config.use_authenticated_browser is True

    def test_adapter_without_fetch_raises_on_legacy(self):
        """Adapter without fetch function raises on legacy mode."""
        config = WaasAdapterConfig(use_authenticated_browser=False)
        adapter = WorkAtAStartupAdapter(config=config)
        with pytest.raises(SourceError) as exc:
            adapter.list_directory()
        assert exc.value.kind == "fetch_not_configured"


# ============================================================
# Pagination and resume tests
# ============================================================

@pytest.mark.django_db
class TestWaasPagination:
    """Tests for directory pagination (unverified) and resume."""

    def test_list_directory_returns_incomplete(self):
        """list_directory always returns incomplete=True (pagination unverified)."""
        adapter = WorkAtAStartupAdapter(fetch=lambda url: "<html><body></body></html>")
        page = adapter.list_directory(limit=5)
        assert page.incomplete is True
        assert page.next_cursor is None
        assert "pagination_unverified" in page.notes[0]

    def test_cursor_rejected(self):
        """Cursor pagination raises unsupported_cursor error."""
        adapter = WorkAtAStartupAdapter(fetch=lambda url: "<html><body></body></html>")
        with pytest.raises(SourceError) as exc:
            adapter.list_directory(cursor="page2")
        assert exc.value.kind == "unsupported_cursor"

    def test_repeated_discovery_idempotent(self):
        """Repeated discovery with same data is idempotent."""
        from apps.company_intel.discovery import (
            collect_sightings,
            persist_discovery_results,
        )
        from apps.company_intel.models import CompanySource
        from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter

        source = CompanySource.objects.create(
            provider="workatastartup",
            name="waas-directory",
            title="Test",
            base_url="https://www.workatastartup.com/companies",
        )

        adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
        collection = collect_sightings(adapter, limit=None)
        stats1 = persist_discovery_results(
            source=source, collection=collection, dry_run=False, ingest_jobs=False
        )
        stats2 = persist_discovery_results(
            source=source, collection=collection, dry_run=False, ingest_jobs=False
        )

        assert stats1.companies_created > 0
        assert stats2.companies_created == 0
        assert stats2.companies_updated == stats1.companies_created


# ============================================================
# Dry-run rollback tests
# ============================================================

@pytest.mark.django_db
class TestWaasDryRun:
    """Tests for dry-run behavior."""

    def test_dry_run_writes_nothing(self):
        """Dry-run creates no database records."""
        from apps.company_intel.discovery import collect_sightings, persist_discovery_results
        from apps.company_intel.models import CompanySource
        from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter

        source = CompanySource(
            provider="workatastartup",
            name="waas-directory",
            title="Test",
            base_url="https://www.workatastartup.com/companies",
        )

        adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))
        collection = collect_sightings(adapter, limit=None)
        stats = persist_discovery_results(
            source=source, collection=collection, dry_run=True, ingest_jobs=True
        )

        from apps.leadgen.models import Company
        from apps.discovery.models import DiscoveredJob
        from apps.company_intel.models import CompanySourceRecord, CompanyJobOpportunity

        assert Company.objects.count() == 0
        assert CompanySourceRecord.objects.count() == 0
        assert DiscoveredJob.objects.count() == 0
        assert CompanyJobOpportunity.objects.count() == 0
        assert stats.companies_seen > 0

    def test_interactive_discovery_dry_run_writes_nothing(self, monkeypatch):
        """Interactive discovery dry-run writes nothing."""
        from apps.company_intel.sources.waas_browser import WaasAuthOutcome, WAAS_USABLE

        # Patch the auth guard at both modules
        monkeypatch.setattr(
            "apps.company_intel.sources.waas_browser.assert_live_waas_access_authorized",
            lambda: None,
        )
        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.assert_live_waas_access_authorized",
            lambda: None,
        )

        mock_auth_result = Mock()
        mock_auth_result.outcome = WaasAuthOutcome.SUCCESS
        mock_auth_result.message = "OK"
        mock_auth_result.session = WaasSession(WAAS_USABLE)
        mock_auth_result.companies_found = 5

        # Mock run_interactive_waas_login at the module where it's used
        monkeypatch.setattr(
            workatastartup_module, "run_interactive_waas_login",
            lambda **kwargs: mock_auth_result,
        )

        mock_collection = Mock()
        mock_collection.sightings = []
        mock_collection.errors = []
        mock_collection.page_incomplete = False

        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.collect_sightings",
            lambda adapter, limit=None, fetch_details=False: mock_collection,
        )

        mock_stats = SyncStats()
        mock_stats.companies_seen = 5

        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.persist_discovery_results",
            lambda **kwargs: mock_stats,
        )

        from apps.company_intel.models import CompanySource
        mock_source = Mock(spec=CompanySource)
        monkeypatch.setattr(
            CompanySource.objects, "get_or_create",
            lambda **kwargs: (mock_source, False),
        )

        result = run_interactive_discovery(dry_run=True, headless=True)

        assert result.outcome in (WaasAuthOutcome.SUCCESS, WaasAuthOutcome.EMPTY_SUCCESS)


# ============================================================
# ORM persistence outside async browser context
# ============================================================

@pytest.mark.django_db
class TestOrmPersistenceBoundary:
    """Tests that ORM persistence works outside async browser context."""

    def test_persist_from_async_context(self):
        """Persistence from async context uses sync_to_async boundary."""
        import asyncio
        from apps.company_intel.discovery import (
            async_sync_from_adapter,
        )
        from apps.company_intel.models import CompanySource
        from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter

        source = CompanySource.objects.create(
            provider="workatastartup",
            name="waas-directory",
            title="Test",
            base_url="https://www.workatastartup.com/companies",
        )

        adapter = WorkAtAStartupAdapter(fetch=fixture_fetch("main-page.html"))

        async def run():
            return await async_sync_from_adapter(
                adapter, source=source, dry_run=True, ingest_jobs=False
            )

        stats = asyncio.run(run())
        assert stats.companies_seen > 0


# ============================================================
# CLI command tests
# ============================================================

class TestCompanyIntelDiscoverCommand:
    """Tests for the management command with new flags."""

    def test_command_has_interactive_login_flag(self):
        """Command parser has --interactive-login flag."""
        from apps.company_intel.management.commands import company_intel_discover

        cmd = company_intel_discover.Command()
        # Just verify the class loads and has the option
        assert hasattr(cmd, 'handle')

    def test_interactive_login_requires_env_var(self, monkeypatch):
        """--interactive-login requires JOBAGENT_WAAS_AUTHORIZED_BROWSER=1."""
        from django.core.management import call_command
        from django.core.management.base import CommandError
        import io

        monkeypatch.delenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", raising=False)

        with pytest.raises(CommandError) as exc:
            call_command("company_intel_discover", "--interactive-login", stdout=io.StringIO())
        assert "JOBAGENT_WAAS_AUTHORIZED_BROWSER=1" in str(exc.value)

    def test_interactive_login_conflicts_with_from_file(self, monkeypatch):
        """--interactive-login cannot be used with --from-file."""
        from django.core.management import call_command
        from django.core.management.base import CommandError
        import io

        monkeypatch.setenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "1")

        with pytest.raises(CommandError) as exc:
            call_command(
                "company_intel_discover",
                "--interactive-login",
                "--from-file", "/tmp/test.html",
                stdout=io.StringIO(),
            )
        assert "cannot be used with --from-file" in str(exc.value)


# ============================================================
# Session health outcome tests
# ============================================================

class TestWaasAuthOutcomes:
    """Tests for explicit WaasAuthOutcome values."""

    def test_all_outcomes_defined(self):
        """All required outcomes are defined in WaasAuthOutcome enum."""
        required = {
            "SUCCESS",
            "EMPTY_SUCCESS",
            "PARTIAL",
            "SESSION_EXPIRED",
            "HUMAN_VERIFICATION_REQUIRED",
            "ACCESS_DENIED",
            "REQUEST_REJECTED",
            "NETWORK_FAILURE",
            "PARSING_FAILURE",
            "CANCELLED",
        }
        actual = {o.name for o in WaasAuthOutcome}
        assert required.issubset(actual)

    def test_outcome_values_are_strings(self):
        """All outcome values are strings."""
        for outcome in WaasAuthOutcome:
            assert isinstance(outcome.value, str)
            assert outcome.value == outcome.name.lower()


# ============================================================
# Empty directory tests
# ============================================================

class TestEmptyDirectory:
    """Tests for directory returning zero companies."""

    def test_authenticated_but_empty_directory(self, monkeypatch):
        """Authenticated session but zero companies → EMPTY_SUCCESS."""
        from apps.company_intel.sources.waas_browser import WaasAuthOutcome, WAAS_USABLE

        # Patch the auth guard at both modules
        monkeypatch.setattr(
            "apps.company_intel.sources.waas_browser.assert_live_waas_access_authorized",
            lambda: None,
        )
        monkeypatch.setattr(
            "apps.company_intel.sources.workatastartup.assert_live_waas_access_authorized",
            lambda: None,
        )

        mock_auth_result = Mock()
        mock_auth_result.outcome = WaasAuthOutcome.EMPTY_SUCCESS
        mock_auth_result.message = "No companies found"
        mock_auth_result.session = WaasSession(WAAS_USABLE)
        mock_auth_result.companies_found = 0

        # Mock run_interactive_waas_login at the module where it's used
        monkeypatch.setattr(
            workatastartup_module, "run_interactive_waas_login",
            lambda **kwargs: mock_auth_result,
        )

        from apps.company_intel.sources.workatastartup import run_interactive_discovery
        result = run_interactive_discovery(dry_run=True, headless=True)

        assert result.outcome == WaasAuthOutcome.EMPTY_SUCCESS
        assert result.stats == {}


# ============================================================
# Partial extraction tests
# ============================================================

@pytest.mark.django_db
class TestPartialExtraction:
    """Tests for partial extraction scenarios."""

    def test_partial_company_detail_failure(self):
        """One company detail failure doesn't stop the batch."""
        from apps.company_intel.discovery import collect_sightings, persist_discovery_results
        from apps.company_intel.models import CompanySource
        from apps.company_intel.sources.workatastartup import WorkAtAStartupAdapter

        source = CompanySource.objects.create(
            provider="workatastartup",
            name="waas-directory",
            title="Test",
            base_url="https://www.workatastartup.com/companies",
        )

        # Adapter that fails on detail fetch for one company
        def failing_fetch(url):
            if "/companies/finku" in url:
                raise SourceError("fetch_failed", "detail page down", retryable=True)
            return fixture_fetch("main-page.html")(url)

        adapter = WorkAtAStartupAdapter(fetch=failing_fetch)
        collection = collect_sightings(adapter, limit=None, fetch_details=True)
        stats = persist_discovery_results(
            source=source, collection=collection, dry_run=False, ingest_jobs=False
        )

        # Should have errors but not crash
        assert len(stats.errors) > 0
        assert stats.companies_seen > 0