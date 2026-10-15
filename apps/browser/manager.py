"""Isolated browser profile manager.

Two physically separate persistent profiles are used:

* discovery   — search/extract only, no application session
* application — the user's authenticated profile, no discovery search

Proxy configuration is optional and comes from ``apps.core.config``.
Never log cookies, storage, or credentials.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from apps.core.config import settings

logger = logging.getLogger(__name__)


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


def _clear_stale_lock(profile_dir: Path) -> None:
    """Remove a stale SingletonLock left by a crashed browser."""
    lock = profile_dir / "SingletonLock"
    if lock.is_symlink() or lock.exists():
        try:
            lock.unlink()
            logger.info("Removed stale browser lock %s", lock)
        except OSError:
            pass


@contextmanager
def discovery_context(*, headless: bool | None = None):
    """Launch the discovery browser (separate profile)."""
    with _launch(
        profile_dir=settings.discovery_profile_dir,
        headless=settings.discovery_headless if headless is None else headless,
        proxy=discovery_proxy(),
        role="discovery",
    ) as context:
        yield context


@contextmanager
def application_context(*, headless: bool | None = None):
    """Launch the application browser (user's authenticated profile)."""
    with _launch(
        profile_dir=settings.application_profile_dir,
        headless=settings.application_headless if headless is None else headless,
        proxy=application_proxy(),
        role="application",
    ) as context:
        yield context


@contextmanager
def _launch(*, profile_dir, headless, proxy, role):
    from playwright.sync_api import sync_playwright

    path = Path(profile_dir).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    _clear_stale_lock(path)

    logger.info("Starting %s browser profile: %s", role, path)
    pw = sync_playwright().start()
    try:
        context = pw.chromium.launch_persistent_context(
            user_data_dir=str(path),
            headless=headless,
            viewport={"width": 1440, "height": 1000},
            proxy=proxy.as_playwright(),
        )
        try:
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
