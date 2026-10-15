"""Regression: target-specific preload custom-invite URL flow.

Observed LinkedIn pattern (test evidence only, never prod CSS dependency):
    href="/preload/custom-invite/?vanityName=rishabh-rastogi-0211"
    aria-label="Invite Rishabh Rastogi to connect"

The send path must:
- derive vanity from the target's canonical profile URL,
- never depend on LinkedIn's generated CSS classes,
- never use another profile's invite URL,
- never click a generic Connect control,
- open the invite URL via page.goto (opening != success),
- only report sent/PENDING on visible PENDING.
"""

from __future__ import annotations

import sys

sys.path.insert(0, "tests")

import apps.outreach.connect as connect
from apps.outreach.connect import (
    ConnectionState,
    build_custom_invite_url,
    extract_vanity_from_invite_href,
    extract_vanity_name,
    resolve_target_invite_url,
    send_connection_request,
)
from fakes import FakeElement, FakePage


def _no_sleep(monkeypatch):
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    monkeypatch.setattr(connect.random, "uniform", lambda a, b: 0)


# ---------------------------------------------------------------------------
# 13. Vanity extraction from canonical URLs + invite hrefs.
# ---------------------------------------------------------------------------


def test_extract_vanity_name_from_canonical_urls():
    assert extract_vanity_name("https://www.linkedin.com/in/rishabh-rastogi-0211/") == "rishabh-rastogi-0211"
    assert extract_vanity_name("https://www.linkedin.com/in/rishabh-rastogi-0211") == "rishabh-rastogi-0211"
    assert (
        extract_vanity_name("https://www.linkedin.com/in/Rishabh-Rastogi-0211/?trk=public_profile")
        == "Rishabh-Rastogi-0211"
    )
    assert extract_vanity_name("/in/rishabh-rastogi-0211/") == "rishabh-rastogi-0211"
    assert extract_vanity_name("https://www.linkedin.com/in/tim-fournet/") == "tim-fournet"
    assert extract_vanity_name("") == ""
    assert extract_vanity_name("https://www.linkedin.com/company/acme/") == ""
    assert extract_vanity_name("https://example.com/in/not-linkedin/") == ""


def test_extract_vanity_from_observed_invite_href_ignores_css_classes():
    """Observed HTML pattern; generated classes must not matter."""
    href = "/preload/custom-invite/?vanityName=rishabh-rastogi-0211"
    assert extract_vanity_from_invite_href(href) == "rishabh-rastogi-0211"
    assert (
        extract_vanity_from_invite_href(
            "https://www.linkedin.com/preload/custom-invite/?vanityName=rishabh-rastogi-0211&foo=1"
        )
        == "rishabh-rastogi-0211"
    )
    assert extract_vanity_from_invite_href("/preload/custom-invite/") == ""
    assert extract_vanity_from_invite_href("") == ""

    # Element-level: garbage generated classes + correct href/aria still match.
    el = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=rishabh-rastogi-0211",
            "aria-label": "Invite Rishabh Rastogi to connect",
            "class": "dj1234 generated-xyz artdeco-button",
        },
        text="Connect",
    )
    page = FakePage(
        elements={connect.INVITE_LINK_SELECTOR: [el]},
        url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
    )
    found = connect._find_target_invite_vanity(
        page, "Rishabh Rastogi", "rishabh-rastogi-0211"
    )
    assert found == "rishabh-rastogi-0211"


def test_build_custom_invite_url():
    url = build_custom_invite_url("rishabh-rastogi-0211")
    assert url == "https://www.linkedin.com/preload/custom-invite/?vanityName=rishabh-rastogi-0211"
    assert build_custom_invite_url("") == ""


# ---------------------------------------------------------------------------
# 14. Another profile's invite URL must never be used for the target.
# ---------------------------------------------------------------------------


def test_other_profile_invite_url_is_ignored():
    other = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=someone-else-123",
            "aria-label": "Invite Someone Else to connect",
            "class": "dj9999",
        },
        text="Connect",
    )
    page = FakePage(
        elements={connect.INVITE_LINK_SELECTOR: [other]},
        url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
    )
    # Scoped lookup: other's link does not match Rishabh.
    assert connect._find_target_invite_vanity(page, "Rishabh Rastogi", "rishabh-rastogi-0211") == ""
    # Resolver still returns Rishabh's URL (constructed from canonical URL),
    # never someone-else's.
    resolved = resolve_target_invite_url(
        page, "Rishabh Rastogi", "https://www.linkedin.com/in/rishabh-rastogi-0211/"
    )
    assert "vanityName=rishabh-rastogi-0211" in resolved
    assert "someone-else" not in resolved


def test_target_link_wins_over_rec_card_link():
    target = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=rishabh-rastogi-0211",
            "aria-label": "Invite Rishabh Rastogi to connect",
        },
        text="Connect",
    )
    rec = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=someone-else-123",
            "aria-label": "Invite Someone Else to connect",
        },
        text="Connect",
    )
    page = FakePage(
        elements={connect.INVITE_LINK_SELECTOR: [rec, target]},
        url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
    )
    assert connect._find_target_invite_vanity(page, "Rishabh Rastogi", "rishabh-rastogi-0211") == "rishabh-rastogi-0211"
    # Reversed order still resolves to the target.
    page2 = FakePage(
        elements={connect.INVITE_LINK_SELECTOR: [target, rec]},
        url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
    )
    assert connect._find_target_invite_vanity(page2, "Rishabh Rastogi", "rishabh-rastogi-0211") == "rishabh-rastogi-0211"


# ---------------------------------------------------------------------------
# Send-path behavior with the invite URL flow.
# ---------------------------------------------------------------------------


def _send_page(*, profile_url, body_text, invite_elements=None):
    elements = dict(invite_elements or {})
    elements["body"] = [FakeElement(tag="body", text=body_text)]
    return FakePage(elements=elements, url=profile_url)


def test_dry_run_resolves_url_without_opening_or_sending(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    monkeypatch.setattr(
        connect, "_find_connect_entry", lambda page, name: (_ for _ in ()).throw(AssertionError("no Connect click"))
    )
    monkeypatch.setattr(
        connect, "_send_without_note", lambda page: (_ for _ in ()).throw(AssertionError("no send in dry run"))
    )
    page = _send_page(
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        body_text="Rishabh Rastogi profile body",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=True,
    )
    assert outcome.action == "dry_run"
    assert outcome.state is ConnectionState.NOT_CONNECTED
    assert "vanityName=rishabh-rastogi-0211" in outcome.detail
    assert page.history == []  # never opened
    assert page.url == "https://www.linkedin.com/in/rishabh-rastogi-0211/"


def test_send_opens_target_invite_and_reports_sent_on_pending(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    monkeypatch.setattr(
        connect, "_find_connect_entry", lambda page, name: (_ for _ in ()).throw(AssertionError("no Connect click"))
    )
    monkeypatch.setattr(connect, "_send_without_note", lambda page: "clicked")
    monkeypatch.setattr(connect, "detect_connection_state", lambda page, **kw: ConnectionState.PENDING)
    page = _send_page(
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        body_text="Rishabh Rastogi profile body",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action == "sent"
    assert outcome.state is ConnectionState.PENDING
    assert len(page.history) == 1
    assert page.history[0][0] == "https://www.linkedin.com/preload/custom-invite/?vanityName=rishabh-rastogi-0211"


def test_send_never_uses_other_profile_vanity_end_to_end(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    monkeypatch.setattr(
        connect, "_find_connect_entry", lambda page, name: (_ for _ in ()).throw(AssertionError("no Connect click"))
    )
    monkeypatch.setattr(connect, "_send_without_note", lambda page: "clicked")
    monkeypatch.setattr(connect, "detect_connection_state", lambda page, **kw: ConnectionState.PENDING)
    other = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=someone-else-123",
            "aria-label": "Invite Someone Else to connect",
        },
        text="Connect",
    )
    page = _send_page(
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        body_text="Rishabh Rastogi profile body",
        invite_elements={connect.INVITE_LINK_SELECTOR: [other]},
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action == "sent"
    assert "someone-else" not in page.history[0][0]
    assert "vanityName=rishabh-rastogi-0211" in page.history[0][0]


def test_opening_invite_url_is_not_success(monkeypatch):
    """Goto + no send control -> precise failure, never sent."""
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    monkeypatch.setattr(connect, "_send_without_note", lambda page: "failed")
    page = _send_page(
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        body_text="Rishabh Rastogi profile body",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action == "failed"
    assert outcome.detail == "send_control_not_available"
    assert outcome.state is ConnectionState.NOT_CONNECTED


def test_invite_navigation_failure_is_precise(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )

    class _FailGoto(FakePage):
        def goto(self, url, wait_until=None, timeout=None):
            raise RuntimeError("net down")

    page = _FailGoto(
        elements={"body": [FakeElement(tag="body", text="Rishabh Rastogi profile body")]},
        url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action == "failed"
    assert "invitation_flow_not_available" in outcome.detail


def test_pending_not_confirmed_is_not_sent(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    monkeypatch.setattr(connect, "_send_without_note", lambda page: "clicked")
    monkeypatch.setattr(connect, "detect_connection_state", lambda page, **kw: ConnectionState.UNKNOWN)
    page = _send_page(
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        body_text="Rishabh Rastogi profile body",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action in ("unknown", "failed")
    assert outcome.action != "sent"
    assert "pending_verification_failed" in outcome.detail


def test_target_verification_blocks_wrong_profile(monkeypatch):
    _no_sleep(monkeypatch)
    monkeypatch.setattr(
        connect, "_resolve_connection_state_for_action", lambda page, name: ConnectionState.NOT_CONNECTED
    )
    page = _send_page(
        profile_url="https://www.linkedin.com/in/someone-else-123/",
        body_text="Someone Else profile body",
    )
    outcome = send_connection_request(
        page,
        profile_name="Rishabh Rastogi",
        profile_url="https://www.linkedin.com/in/rishabh-rastogi-0211/",
        dry_run=False,
    )
    assert outcome.action == "unknown"
    assert "target verification failed" in outcome.detail
    assert page.history == []
