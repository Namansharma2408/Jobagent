from __future__ import annotations

import json
import time

import pytest

from apps.browser import identity, profile_policy


class FakePage:
    def __init__(self, url, html):
        self.url = url
        self.html = html
        self.closed = False
        self.visits = []

    def goto(self, url, **kwargs):
        self.visits.append((url, kwargs))

    def wait_for_timeout(self, _milliseconds):
        pass

    def content(self):
        return self.html

    def close(self):
        self.closed = True


class FakeContext:
    def __init__(self, page):
        self.page = page
        self.created = 0

    def new_page(self):
        self.created += 1
        return self.page


@pytest.fixture
def marker_location(monkeypatch, tmp_path):
    profile = tmp_path / "data" / "browser_profile"
    profile.mkdir(parents=True)
    marker = profile / ".jobagent_profile.json"
    monkeypatch.setattr(profile_policy, "profile_dir", lambda: profile)
    monkeypatch.setattr(profile_policy, "marker_path", lambda: marker)
    return marker, profile


def test_live_identity_writes_marker_and_closes_page(marker_location):
    marker, profile = marker_location
    page = FakePage(
        "https://myaccount.google.com/",
        f"account: {profile_policy.REQUIRED_EMAIL}",
    )
    identity.verify_account(FakeContext(page), force=True)
    value = json.loads(marker.read_text())
    assert value["email"] == profile_policy.REQUIRED_EMAIL
    assert value["profile_path"] == str(profile)
    assert page.closed


@pytest.mark.parametrize(
    ("url", "html"),
    [
        ("https://accounts.google.com/signin", ""),
        ("https://myaccount.google.com/", "someone-else@example.com"),
    ],
)
def test_redirect_or_wrong_identity_fails_closed(
    marker_location, url, html
):
    marker, _profile = marker_location
    marker.write_text('{"email":"old@example.com"}')
    page = FakePage(url, html)
    with pytest.raises(profile_policy.WrongAccountError):
        identity.verify_account(FakeContext(page), force=True)
    assert not marker.exists()
    assert page.closed


def test_fresh_marker_skips_network(marker_location):
    marker, profile = marker_location
    marker.write_text(json.dumps({
        "email": profile_policy.REQUIRED_EMAIL,
        "verified_at": time.time(),
        "profile_path": str(profile),
    }))
    context = FakeContext(FakePage("", ""))
    identity.verify_account(context)
    assert context.created == 0


@pytest.mark.parametrize("mismatch", ["stale", "path"])
def test_stale_or_wrong_path_marker_forces_live_check(marker_location, mismatch):
    marker, profile = marker_location
    verified_at = time.time() - identity.VERIFY_TTL_SECONDS - 1
    marker_profile = str(profile) if mismatch == "stale" else "/tmp/old-profile"
    marker.write_text(json.dumps({
        "email": profile_policy.REQUIRED_EMAIL,
        "verified_at": verified_at,
        "profile_path": marker_profile,
    }))
    page = FakePage(
        "https://myaccount.google.com/", profile_policy.REQUIRED_EMAIL
    )
    context = FakeContext(page)
    identity.verify_account(context)
    assert context.created == 1
    assert page.closed
