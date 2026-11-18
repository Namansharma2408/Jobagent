"""Shared persistent browser profile manager.

Every browser workflow uses the fixed, identity-verified profile under
``data/browser_profile``. Chrome's default profile is never used.

Proxy configuration is optional and comes from ``apps.core.config``.
Never log cookies, storage, or credentials.
"""

from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from playwright.sync_api import sync_playwright

from apps.core.config import settings

from . import identity, profile_policy

logger = logging.getLogger(__name__)


@contextmanager
def mandatory_browser_context(*, headless: bool | None = None):
    """Compatibility entry point for application workflows.

    New code should choose ``discovery_context`` or ``application_context``
    explicitly to make workflow intent clear; both use the same profile.
    """
    visible = settings.application_headless if headless is None else headless
    with shared_browser_context(headless=visible, role="application") as context:
        yield context


@dataclass(frozen=True)
class ProxyConfig:
    enabled: bool = False
    server: str | None = None
    username: str | None = None
    password: str | None = None

    def as_playwright(self) -> dict | None:
        if not self.enabled or not self.server:
            return None
        proxy: dict = {"server": self.server}
        if self.username:
            proxy["username"] = self.username
        if self.password:
            proxy["password"] = self.password
        return proxy


def discovery_proxy() -> ProxyConfig:
    return ProxyConfig(
        enabled=bool(settings.discovery_proxy_server),
        server=settings.discovery_proxy_server or None,
        username=settings.discovery_proxy_username or None,
        password=settings.discovery_proxy_password or None,
    )


def application_proxy() -> ProxyConfig:
    return ProxyConfig(
        enabled=bool(settings.application_proxy_server),
        server=settings.application_proxy_server or None,
        username=settings.application_proxy_username or None,
        password=settings.application_proxy_password or None,
    )


@contextmanager
def discovery_context(*, headless: bool | None = None):
    """Launch discovery in the shared configured browser profile."""
    with shared_browser_context(
        headless=settings.discovery_headless if headless is None else headless,
        role="discovery",
    ) as context:
        yield context


@contextmanager
def application_context(*, headless: bool | None = None, profile_dir=None):
    """Launch the application browser in the shared configured profile.

    ``profile_dir`` remains accepted for compatibility, but cannot redirect
    a workflow to another browser profile.
    """
    if profile_dir is not None and Path(profile_dir).expanduser().resolve() != profile_policy.profile_dir():
        raise profile_policy.ForbiddenProfileError(
            "Per-call profile overrides are forbidden; the browser profile is fixed."
        )
    with shared_browser_context(
        headless=settings.application_headless if headless is None else headless,
        role="application",
    ) as context:
        yield context


@contextmanager
def shared_browser_context(
    *, headless: bool = False, verify: bool = True, role: str = "application"
):
    """The sole sanctioned way to acquire a JobAgent browser context."""
    if role not in {"application", "discovery"}:
        raise ValueError(f"Unsupported browser role: {role}")
    with _launch_shared(headless=headless, role=role, verify=verify) as context:
        yield context


@contextmanager
def application_page(*, headless: bool | None = None):
    """Convenience: launch the application context and yield its first page."""
    with application_context(headless=headless) as context:
        page = context.pages[0] if context.pages else context.new_page()
        yield page


@dataclass(frozen=True)
class BrowserProfileStatus:
    """Read-only description of the configured browser profile.

    Never contains secrets: no cookies, tokens, passwords or account
    material are read. It answers three operator questions: which
    user-data root/profile directory will be used, is that path
    launchable, and is another process currently holding it.
    """

    configured: bool = False
    user_data_dir: str = ""
    profile_directory: str = ""
    profile_path: str = ""
    executable_path: str = ""
    channel: str = ""
    exists: bool = False
    profile_directory_exists: bool = False
    is_default_chrome_dir: bool = False
    in_use: bool = False
    blocker: str = ""
    launchable: bool = False
    marker_email: str = ""
    marker_age_seconds: float | None = None
    required_email: str = profile_policy.REQUIRED_EMAIL

def browser_profile_status() -> BrowserProfileStatus:
    """Describe the fixed browser profile and its cached identity (read-only)."""
    path = profile_policy.profile_dir()
    marker = identity.read_marker()
    marker_email = str(marker.get("email", "")) if marker else ""
    marker_age = None
    if marker:
        try:
            marker_age = max(0.0, time.time() - float(marker["verified_at"]))
        except (KeyError, TypeError, ValueError):
            pass
    status = BrowserProfileStatus(
        configured=True,
        user_data_dir=str(path),
        profile_directory="Default",
        profile_path=str(path),
        executable_path=(getattr(settings, "browser_executable_path", "") or "/usr/bin/google-chrome-stable"),
        channel="chrome",
        exists=path.is_dir(),
        profile_directory_exists=(path / "Default").is_dir(),
        is_default_chrome_dir=path in profile_policy.default_chrome_dirs(),
        in_use=profile_policy.is_locked(path),
        marker_email=marker_email,
        marker_age_seconds=marker_age,
    )
    blocker = ""
    if not status.exists:
        blocker = f"Required browser profile does not exist: {path}"
    elif status.is_default_chrome_dir:
        blocker = f"Refusing default Chrome directory: {path}"
    elif status.in_use:
        blocker = f"Required Chrome profile is in use: {path}"
    else:
        try:
            profile_policy.assert_no_env_override()
        except profile_policy.ForbiddenProfileError as exc:
            blocker = str(exc)
    return BrowserProfileStatus(
        **{**status.__dict__, "blocker": blocker, "launchable": not blocker}
    )


def install_dialog_guard(page) -> None:
    """Dismiss blocking JavaScript dialogs without submitting forms."""
    if getattr(page, "_jobagent_dialog_guard", False):
        return

    def _handle_dialog(dialog) -> None:
        try:
            dialog.dismiss()
        except Exception as exc:
            logger.debug("Could not dismiss JavaScript dialog: %s", type(exc).__name__)

    try:
        page.on("dialog", _handle_dialog)
        setattr(page, "_jobagent_dialog_guard", True)
    except Exception as exc:
        logger.debug("Could not install JavaScript dialog guard: %s", type(exc).__name__)


@contextmanager
def _launch_shared(*, headless: bool, role: str, verify: bool):
    path = profile_policy.assert_profile_launchable()
    executable = (getattr(settings, "browser_executable_path", "") or "").strip()
    proxy = discovery_proxy() if role == "discovery" else application_proxy()
    logger.info("Starting %s browser profile: %s", role, path)
    pw = sync_playwright().start()
    try:
        launch_kwargs = {
            "user_data_dir": str(path),
            "headless": headless,
            "viewport": {"width": 1440, "height": 1000},
            "proxy": proxy.as_playwright(),
            "channel": "chrome",
            "args": ["--password-store=basic"],
        }
        if executable:
            launch_kwargs["executable_path"] = executable
        context = pw.chromium.launch_persistent_context(**launch_kwargs)
        try:
            if verify:
                try:
                    identity.verify_account(context)
                except profile_policy.WrongAccountError:
                    identity.invalidate_marker()
                    raise
            yield context
        finally:
            try:
                context.close()
            except Exception:
                pass
    finally:
        try:
            pw.stop()
        except Exception:
            pass
