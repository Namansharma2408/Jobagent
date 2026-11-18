"""Manual sign-in using an ordinary Chrome process, never Playwright login."""

from __future__ import annotations

import signal
import subprocess
import time

from apps.core.config import settings

from . import identity, profile_policy
from .manager import shared_browser_context


def manual_sign_in() -> None:
    path = profile_policy.assert_profile_launchable(require_exists=False)
    path.mkdir(parents=True, exist_ok=True)
    executable = (
        getattr(settings, "browser_executable_path", "") or ""
    ).strip() or "/usr/bin/google-chrome-stable"
    process = subprocess.Popen(
        [
            executable,
            f"--user-data-dir={path}",
            "--password-store=basic",
            "https://accounts.google.com",
        ]
    )
    try:
        print(
            "[browser] Sign in manually in the plain Chrome window as "
            f"{profile_policy.REQUIRED_EMAIL}. Resolve any Google challenge "
            "yourself, then return here and press ENTER."
        )
        input("[browser] Press ENTER after sign-in: ")
    finally:
        if process.poll() is None:
            process.send_signal(signal.SIGTERM)
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        deadline = time.monotonic() + 15
        while profile_policy.is_locked(path) and time.monotonic() < deadline:
            time.sleep(0.2)
        if profile_policy.is_locked(path):
            raise profile_policy.ProfileInUseError(
                f"Chrome did not release the profile lock: {path}. Close Chrome and retry."
            )

    with shared_browser_context(headless=False, verify=False) as context:
        identity.verify_account(context, force=True)
    identity.write_marker()
    print(f"[browser] signed in as {profile_policy.REQUIRED_EMAIL}: OK")
