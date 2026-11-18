"""Isolated browser profile manager.

Two physically separate persistent profiles are used:

* discovery   — search/extract only, no application session
* application — the user's authenticated profile, no discovery search

The application profile defaults to the isolated JobAgent directory. When
``JOBAGENT_BROWSER_USER_DATA_DIR`` is set it points at a browser user-data
root instead (for example a dedicated copy of a Chrome profile), because
Chrome 136+ blocks remote debugging against its default directory.

Proxy configuration is optional and comes from ``apps.core.config``.
Never log cookies, storage, or credentials.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from apps.core.config import settings

logger = logging.getLogger(__name__)


@contextmanager
def mandatory_browser_context(*, headless: bool | None = None):
    """Compatibility entry point for application workflows.

    New code should choose ``discovery_context`` or ``application_context``
    explicitly so browser sessions remain isolated.
    """
    with application_context(headless=headless) as context:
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
def application_context(*, headless: bool | None = None, profile_dir=None):
    """Launch the application browser (user's authenticated profile).

    When the ``JOBAGENT_BROWSER_USER_DATA_DIR`` configuration is set, the
    application role runs against that browser user-data root (a normal
    Chrome install) instead of the isolated JobAgent profile. An explicit
    ``profile_dir`` that differs from the configured application profile
    is a deliberate override and keeps the legacy isolated launch.
    """
    override = (
        profile_dir is not None
        and Path(profile_dir).expanduser()
        != Path(settings.application_profile_dir).expanduser()
    )
    with _launch(
        profile_dir=(
            str(profile_dir) if override else settings.application_profile_dir
        ),
        headless=settings.application_headless if headless is None else headless,
        proxy=application_proxy(),
        role="application",
        force_legacy_profile=override,
    ) as context:
        yield context


@contextmanager
def application_page(*, headless: bool | None = None):
    """Convenience: launch the application context and yield its first page."""
    with application_context(headless=headless) as context:
        page = context.pages[0] if context.pages else context.new_page()
        yield page


def _default_chrome_user_data_dirs() -> set[Path]:
    """OS-default Chrome/Chromium user-data roots.

    Chrome 136+ ignores ``--remote-debugging-port``/``--remote-debugging-pipe``
    when the user-data directory is the default one, so Playwright can never
    attach to it. Keep the comparison resolved so a symlink cannot silently
    sidestep the browser's security policy either.
    """
    home = Path.home()
    dirs: list[Path] = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA")
        if local:
            dirs.append(Path(local) / "Google" / "Chrome" / "User Data")
    elif sys.platform == "darwin":
        dirs.append(
            home / "Library" / "Application Support" / "Google" / "Chrome"
        )
    else:
        config_home = os.environ.get("XDG_CONFIG_HOME")
        base = Path(config_home) if config_home else home / ".config"
        dirs.extend([base / "google-chrome", base / "chromium"])
    return {directory.expanduser().resolve() for directory in dirs}


def _is_default_chrome_user_data_dir(path: Path) -> bool:
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        return False
    return resolved in _default_chrome_user_data_dirs()


def _pid_alive(pid: int) -> bool:
    """Best-effort liveness check that does not touch the process."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


def _chrome_profile_in_use(profile_root: Path) -> bool:
    """Whether Chrome's SingletonLock points at a live process.

    Chrome stores the lock as a ``<hostname>-<pid>`` symlink. A dead
    local PID means the lock is stale and Chrome will take it over
    itself; we never delete locks. Anything that cannot be positively
    identified as stale is treated as in use.
    """
    lock = profile_root / "SingletonLock"
    if not (lock.is_symlink() or lock.exists()):
        return False
    try:
        target = os.readlink(lock)
    except OSError:
        return True
    host, sep, pid_text = target.rpartition("-")
    if not sep or host != socket.gethostname():
        return True
    try:
        pid = int(pid_text)
    except ValueError:
        return True
    return _pid_alive(pid)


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

    @property
    def launchable(self) -> bool:
        return not self.blocker


def browser_profile_status() -> BrowserProfileStatus:
    """Describe the currently configured browser profile (read-only)."""
    raw = (getattr(settings, "browser_user_data_dir", "") or "").strip()
    profile_directory = (
        getattr(settings, "browser_profile_directory", "") or ""
    ).strip()
    executable = (
        getattr(settings, "browser_executable_path", "") or ""
    ).strip()
    channel = (getattr(settings, "browser_channel", "") or "").strip()

    if not raw:
        return BrowserProfileStatus(
            configured=False,
            profile_directory=profile_directory,
            executable_path=executable,
            channel=channel,
            blocker=(
                "No dedicated Chrome user-data directory configured "
                "(JOBAGENT_BROWSER_USER_DATA_DIR is empty); the isolated "
                "JobAgent profile would be used instead."
            ),
        )

    path = Path(raw).expanduser()
    profile_path = path / profile_directory if profile_directory else path
    status = BrowserProfileStatus(
        configured=True,
        user_data_dir=str(path),
        profile_directory=profile_directory,
        profile_path=str(profile_path),
        executable_path=executable,
        channel=channel,
        exists=path.is_dir(),
        profile_directory_exists=(
            profile_path.is_dir() if profile_directory else path.is_dir()
        ),
        is_default_chrome_dir=_is_default_chrome_user_data_dir(path),
        in_use=_chrome_profile_in_use(path),
    )

    blocker = ""
    if not status.exists:
        blocker = f"Configured browser user_data_dir does not exist: {path}"
    elif status.is_default_chrome_dir:
        blocker = (
            "Chrome 136+ ignores remote debugging for its default "
            f"user-data directory ({path}); Playwright cannot attach. "
            "Use a dedicated automation profile instead."
        )
    elif profile_directory and not status.profile_directory_exists:
        blocker = (
            "Configured browser profile directory does not exist: "
            f"{profile_path}"
        )
    elif status.in_use:
        blocker = (
            "The selected Chrome profile appears to be in use "
            f"({path / 'SingletonLock'}). Close Chrome before launching "
            "JobAgent with this profile."
        )
    return BrowserProfileStatus(**{**status.__dict__, "blocker": blocker})


@contextmanager
def manual_signin_context(*, headless: bool = False):
    """Open the configured dedicated profile visibly for manual sign-in.

    The operator completes the login in the real browser window; this
    helper never types credentials, never reads cookies and never
    modifies the profile beyond what Chrome itself writes.
    """
    with application_context(headless=headless) as context:
        yield context


# ---------------------------------------------------------------------
# Attaching to a browser the operator opened themselves
# ---------------------------------------------------------------------

CDP_DEFAULT_URL = "http://127.0.0.1:9222"


def _cdp_port(cdp_url: str) -> int | None:
    """The TCP port of a CDP endpoint URL, or None when it has none."""
    text = (cdp_url or "").strip()
    if not text:
        return None
    try:
        from urllib.parse import urlparse

        parsed = urlparse(text if "://" in text else f"http://{text}")
        hostname = parsed.hostname or ""
        if not hostname or " " in hostname:
            return None
        return int(parsed.port or 9222)
    except (TypeError, ValueError):
        return None


def _user_data_dir_from_cmdline(raw: str) -> Path | None:
    """The ``--user-data-dir`` value in one process command line.

    Chrome repacks its own ``argv`` into a single space-separated
    string, so the raw text is inspected as well as the NUL-separated
    parts.
    """
    parts = [part for part in raw.split("\x00") if part]
    marker = "--user-data-dir="
    for part in parts + [raw]:
        index = part.find(marker)
        if index == -1:
            continue
        value = part[index + len(marker):].split(" ")[0].strip()
        if value:
            return Path(value).expanduser()
    return None


def _cdp_target_profile(cdp_port: int) -> Path | None:
    """The ``--user-data-dir`` of the browser listening on ``cdp_port``.

    Read from the process table. The CDP endpoint itself does not
    expose the command line, so this is the only way to prove which
    profile a browser drives.
    """
    proc = Path("/proc")
    if not proc.is_dir():
        return None
    needle_port = f"--remote-debugging-port={cdp_port}"
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / "cmdline").read_bytes().decode("utf-8", "replace")
        except (OSError, PermissionError):
            continue
        parts = [part for part in raw.split("\x00") if part]
        if not any(
            part == needle_port or part.startswith(f"{needle_port}=")
            for part in parts
        ) and needle_port not in raw:
            continue
        profile = _user_data_dir_from_cmdline(raw)
        if profile is not None:
            return profile
    return None


def _expected_profile_dir() -> Path:
    """The profile the agent is allowed to drive."""
    configured = (
        getattr(settings, "browser_user_data_dir", "") or ""
    ).strip()
    if configured:
        return Path(configured).expanduser()
    return Path(settings.application_profile_dir).expanduser()


def assert_cdp_profile_is_dedicated(cdp_url: str) -> Path:
    """Refuse to drive a browser that does not use the dedicated profile.

    The operator's everyday Chrome profile must never be automated
    (see ``docs/knowledge_graph/SAFETY_AND_POLICIES.md``). Attaching to
    an arbitrary browser would break that rule silently, so the profile
    is verified first and the attach is refused when it does not match.
    """
    port = _cdp_port(cdp_url)
    if port is None:
        raise RuntimeError(
            f"Cannot determine the debugging port of {cdp_url!r}. "
            "Expected a URL such as http://127.0.0.1:9222"
        )
    actual = _cdp_target_profile(port)
    if actual is None:
        raise RuntimeError(
            f"No browser with --remote-debugging-port={port} was found. "
            "Launch it yourself with the dedicated profile and the port "
            "so the profile can be verified, for example:\n"
            "  chrome --user-data-dir=<dedicated profile> "
            f"--remote-debugging-port={port}"
        )
    expected = _expected_profile_dir()
    try:
        same = actual.resolve() == expected.resolve()
    except OSError:
        same = actual == expected
    if not same:
        raise RuntimeError(
            f"Refusing to drive the browser on port {port}: it uses "
            f"{actual}, but the configured dedicated profile is {expected}. "
            "The operator's everyday profile must never be automated."
        )
    return actual


class _AgentTabContext:
    """A view of the operator's browser that exposes only one page.

    A board closes its own page in ``stop()``. When the agent drives the
    operator's browser, the board must not close the operator's tab —
    closing the last tab would quit the browser the operator is using.
    The operator's **existing** tab is therefore reused (it carries the
    session, the clearance cookie and a natural navigation history, which
    a freshly opened tab does not), and it is never closed by the agent.
    """

    def __init__(self, context) -> None:
        self._context = context
        pages = list(getattr(context, "pages", None) or [])
        if pages:
            self._page = pages[0]
            self._owned = False
        else:
            self._page = context.new_page()
            self._owned = True

    @property
    def pages(self):
        return [self._page]

    def new_page(self):
        return self._context.new_page()

    def close(self) -> None:
        # Only a tab the agent opened itself may be closed.
        if not self._owned:
            return
        try:
            self._page.close()
        except Exception:
            pass

    def __getattr__(self, name):
        return getattr(self._context, name)


@contextmanager
def attach_cdp_context(cdp_url: str = CDP_DEFAULT_URL):
    """Drive a browser the operator already opened.

    The operator signs in and resolves challenges by hand in that
    window; the agent drives the *same* browser instead of launching a
    second one. Nothing about the site's protection is bypassed — the
    site sees exactly the client the operator warmed, and a human
    resolves anything that still asks for one.

    The agent works in its own tab: the operator's tab is never
    navigated and never closed, and the browser is left running when
    the context exits.
    """
    from playwright.sync_api import sync_playwright

    profile = assert_cdp_profile_is_dedicated(cdp_url)
    logger.info(
        "Attaching to the operator's browser at %s (profile %s)",
        cdp_url,
        profile,
    )
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.connect_over_cdp(cdp_url, timeout=30_000)
        contexts = getattr(browser, "contexts", None) or []
        if not contexts:
            raise RuntimeError(
                f"The browser at {cdp_url} exposes no page context."
            )
        view = _AgentTabContext(contexts[0])
        try:
            yield view
        finally:
            view.close()
    finally:
        # Disconnect only. The operator's browser stays open.
        try:
            pw.stop()
        except Exception:
            pass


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
def _launch(*, profile_dir, headless, proxy, role, force_legacy_profile=False):
    from playwright.sync_api import sync_playwright

    use_chrome_profile = (
        role == "application"
        and not force_legacy_profile
        and bool(getattr(settings, "browser_user_data_dir", ""))
    )

    args_list: list[str] = []
    executable_path = None
    channel = None

    if not use_chrome_profile:
        if "@" in str(profile_dir):
            raise ValueError(
                "browser profile directory must be a filesystem path, "
                "not an email address"
            )

    if use_chrome_profile:
        raw = settings.browser_user_data_dir
        if "@" in raw:
            raise ValueError(
                "browser_user_data_dir must be a filesystem path, "
                "not an email address"
            )
        path = Path(raw).expanduser()
        if not path.is_dir():
            raise RuntimeError(
                f"Configured browser user_data_dir does not exist: {path}"
            )
        if _is_default_chrome_user_data_dir(path):
            raise RuntimeError(
                "Chrome 136+ ignores remote debugging for its default "
                f"user-data directory ({path}); Playwright cannot attach. "
                "Configure a dedicated browser user-data directory (for "
                "example data/browser_profile) and sign in there once. "
                "See https://developer.chrome.com/blog/remote-debugging-port"
            )
        profile_directory = (
            getattr(settings, "browser_profile_directory", "") or ""
        ).strip()
        if profile_directory:
            # Validate the profile directory exists before launching, so we
            # never silently create a new profile.
            profile_path = path / profile_directory
            if not profile_path.is_dir():
                raise RuntimeError(
                    f"Configured browser profile directory does not exist: "
                    f"{profile_path}"
                )
            args_list.append(f"--profile-directory={profile_directory}")
        executable_path = (
            getattr(settings, "browser_executable_path", "") or ""
        ).strip() or None
        channel = (getattr(settings, "browser_channel", "") or "").strip() or None

        if _chrome_profile_in_use(path):
            raise RuntimeError(
                "The selected Chrome profile appears to be in use "
                f"({path / 'SingletonLock'}). Close Chrome before "
                "launching JobAgent with this profile, or use an "
                "isolated JobAgent profile."
            )
        lock = path / "SingletonLock"
        if lock.is_symlink() or lock.exists():
            logger.info(
                "Chrome profile lock at %s is stale; Chrome will take "
                "it over.",
                lock,
            )
    else:
        path = Path(profile_dir).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        _clear_stale_lock(path)

    logger.info("Starting %s browser profile: %s", role, path)
    pw = sync_playwright().start()
    try:
        launch_kwargs = {
            "user_data_dir": str(path),
            "headless": headless,
            "viewport": {"width": 1440, "height": 1000},
            "proxy": proxy.as_playwright(),
        }
        if executable_path:
            launch_kwargs["executable_path"] = executable_path
        if channel:
            launch_kwargs["channel"] = channel
        if args_list:
            launch_kwargs["args"] = args_list
        context = pw.chromium.launch_persistent_context(**launch_kwargs)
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
