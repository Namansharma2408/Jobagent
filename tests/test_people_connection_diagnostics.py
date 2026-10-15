"""Focused tests for connection diagnostics + failed-retry + vanity.

Covers task requirements:
- diagnostics are read-only (never click/navigate) and deterministic
- vanity extraction for the tomjosephdxb target + invite URL matching
- mismatched invite href rejected; target A never triggers target B
- failed state remains retryable (store transitions + requeue path)
- action resolver reports menu evidence without breaking old callers
"""

from __future__ import annotations

import sys

sys.path.insert(0, "tests")

import apps.outreach.connect as connect
from apps.outreach.connect import (
    ConnectionState,
    build_custom_invite_url,
    collect_profile_action_diagnostics,
    extract_vanity_name,
    resolve_target_invite_url,
)
from fakes import FakeElement, FakePage


def _profile_page(*, url, body_text, elements=None):
    els = dict(elements or {})
    els.setdefault("body", [FakeElement(tag="body", text=body_text)])
    # NOTE: FakePage.locator matches exact selector strings; the diagnostics
    # helper queries VISIBLE_ACTIONS_SELECTOR and INVITE_LINK_SELECTOR.
    return FakePage(elements=els, url=url)


def test_tomjosephdxb_vanity_and_invite_url():
    assert extract_vanity_name("https://www.linkedin.com/in/tomjosephdxb/") == "tomjosephdxb"
    url = build_custom_invite_url("tomjosephdxb")
    assert url == "https://www.linkedin.com/preload/custom-invite/?vanityName=tomjosephdxb"
    page = _profile_page(
        url="https://www.linkedin.com/in/tomjosephdxb/",
        body_text="Tom Joseph profile body",
    )
    resolved = resolve_target_invite_url(
        page, "Tom Joseph", "https://www.linkedin.com/in/tomjosephdxb/"
    )
    assert resolved == url


def test_diagnostics_is_read_only_and_deterministic(monkeypatch):
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    invite = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=tomjosephdxb",
            "aria-label": "Invite Tom Joseph to connect",
        },
        text="Connect",
    )
    clicks_before = [invite.clicks]
    page = _profile_page(
        url="https://www.linkedin.com/in/tomjosephdxb/",
        body_text="Tom Joseph profile body",
        elements={connect.INVITE_LINK_SELECTOR: [invite]},
    )
    page.title = lambda: "Tom Joseph | LinkedIn"
    # Read-only detector input: empty (no stub) -> UNKNOWN, but diagnostics
    # must still resolve vanity/invite URL from the canonical profile URL.
    diag1 = collect_profile_action_diagnostics(
        page, "Tom Joseph", "https://www.linkedin.com/in/tomjosephdxb/"
    )
    diag2 = collect_profile_action_diagnostics(
        page, "Tom Joseph", "https://www.linkedin.com/in/tomjosephdxb/"
    )
    assert diag1 == diag2  # deterministic
    assert diag1["expected_vanity"] == "tomjosephdxb"
    assert diag1["invite_url_matches_target"] is True
    assert "vanityName=tomjosephdxb" in diag1["invite_url"]
    assert diag1["menu_inspected"] is False  # read-only: never opens More
    assert diag1["menu_has_connect"] is None
    assert invite.clicks == clicks_before[0]  # no control clicked
    assert page.history == []  # never navigated


def test_diagnostics_never_uses_other_profile_invite():
    other = FakeElement(
        tag="a",
        attrs={
            "href": "/preload/custom-invite/?vanityName=someone-else-123",
            "aria-label": "Invite Someone Else to connect",
        },
        text="Connect",
    )
    page = _profile_page(
        url="https://www.linkedin.com/in/tomjosephdxb/",
        body_text="Tom Joseph profile body",
        elements={connect.INVITE_LINK_SELECTOR: [other]},
    )
    page.title = lambda: "Tom Joseph | LinkedIn"
    diag = collect_profile_action_diagnostics(
        page, "Tom Joseph", "https://www.linkedin.com/in/tomjosephdxb/"
    )
    assert diag["target_invite_anchor_present"] is False
    # Resolver falls back to the canonical vanity, never someone-else's.
    assert "vanityName=tomjosephdxb" in diag["invite_url"]
    assert "someone-else" not in diag["invite_url"]


def test_failed_state_remains_retryable(tmp_path):
    from apps.outreach.people_store import PeopleCandidateStore

    store = PeopleCandidateStore(tmp_path / "retry.db")
    profile = "https://www.linkedin.com/in/retry-person/"
    store.upsert_discovery(
        [{"profile_url": profile, "name": "Retry Person", "title": "Engineer"}],
        company="acme",
        company_url="https://www.linkedin.com/company/acme/",
    )
    store.upsert_classification(
        profile, category="HIRING_MANAGER", score=5, reason="r", confidence=0.9,
        status="classified",
    )
    store.set_status(profile, "queued")
    store.set_status(profile, "failed", last_error="net down")
    # Retry: failed -> queued is allowed (failed is not terminal).
    store.set_status(profile, "queued")
    row = store.get(profile)
    assert row is not None
    assert row["status"] == "queued"
    # And a retried candidate can still complete the verified-send path.
    store.set_status(profile, "requested", connection_state="PENDING", request_timestamp=1.0)
    assert store.get(profile)["status"] == "requested"


def test_action_resolver_reports_menu_evidence_without_breaking_callers(monkeypatch):
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    monkeypatch.setattr(connect.random, "uniform", lambda a, b: 0)
    # Old 2-arg call style still works.
    monkeypatch.setattr(
        connect, "_visible_profile_action_texts", lambda page, name: ["Message", "Follow", "More"]
    )
    from apps.outreach.people_selectors import CONNECT_MENU_ITEM_SELECTOR

    class _MenuItem:
        def is_visible(self):
            return True

    class _MenuLocator:
        def all(self):
            return [_MenuItem()]

    class _More:
        def click(self, timeout=None):
            pass

    class _Page(FakePage):
        def locator(self, selector):
            if selector == "body":
                return self.elements["body"][0].locator(selector) if False else _BodyLocator()
            if selector == CONNECT_MENU_ITEM_SELECTOR:
                return _MenuLocator()
            return FakePage.locator(self, selector)

    class _BodyLocator:
        def inner_text(self, timeout=None):
            return "Target Person profile body"

    page = _Page(
        elements={"body": [FakeElement(tag="body", text="Target Person profile body")]},
        url="https://www.linkedin.com/in/target/",
    )
    monkeypatch.setattr(connect, "_find_target_more_actions", lambda page, name: _More())
    # New keyword style populates evidence.
    out: dict = {}
    state = connect._resolve_connection_state_for_action(page, "Target Person", diagnostics_out=out)
    assert state is ConnectionState.NOT_CONNECTED
    assert out.get("target_more_found") is True
    assert out.get("menu_inspected") is True
    assert out.get("menu_has_connect") is True
    # Legacy positional style (existing tests) still works.
    state2 = connect._resolve_connection_state_for_action(page, "Target Person")
    assert state2 is ConnectionState.NOT_CONNECTED


def test_more_fallback_finds_header_more_via_labeled_sibling():
    """Live evidence: header More has no aria/name scope, but a sibling
    Follow control is explicitly target-labeled. The fallback must find
    the shared-container More without accepting a generic first-More."""

    from apps.outreach.people_selectors import VISIBLE_ACTIONS_SELECTOR as _VIS

    class _Empty:
        def all(self):
            return []

        def inner_text(self, timeout=None):
            return ""

        def locator(self, selector):
            return self

    class _Marker:
        def get_attribute(self, name, timeout=None):
            if name == "aria-label":
                return "Follow Target Person"
            return None

        def inner_text(self, timeout=None):
            return "Follow"

    class _Container:
        def __init__(self, marker):
            self._marker = marker

        def inner_text(self, timeout=None):
            # No target name in the container text: the strict
            # ancestor-name check must miss, exercising the fallback.
            return "Follow Message More"

        def locator(self, selector):
            if selector == _VIS:
                return _ListLocator([self._marker])
            return _Empty()

    class _MoreButton:
        def __init__(self, container):
            self._container = container

        def is_visible(self):
            return True

        def get_attribute(self, name, timeout=None):
            return None

        def inner_text(self, timeout=None):
            return "More"

        def locator(self, selector):
            return self._container

    class _ListLocator:
        def __init__(self, elements):
            self._elements = list(elements)

        def all(self):
            return list(self._elements)

    marker = _Marker()
    container = _Container(marker)
    more = _MoreButton(container)

    from apps.outreach.people_selectors import MORE_ACTIONS_SELECTOR

    class _Page:
        def locator(self, selector):
            if selector == MORE_ACTIONS_SELECTOR:
                # Header More has no aria-label: the aria-based strict
                # path sees nothing; the fallback scans visible buttons.
                return _ListLocator([])
            return _ListLocator([more, marker])

    found = connect._find_target_more_actions(_Page(), "Target Person")
    assert found is more


def test_more_fallback_rejects_unrelated_more():
    """A More sharing no container with any target-labeled control must
    not be returned (rec-card safety)."""

    from apps.outreach.people_selectors import VISIBLE_ACTIONS_SELECTOR as _VIS

    class _Empty:
        def all(self):
            return []

        def inner_text(self, timeout=None):
            return ""

        def locator(self, selector):
            return self

    class _OtherMore:
        def is_visible(self):
            return True

        def get_attribute(self, name, timeout=None):
            return None

        def inner_text(self, timeout=None):
            return "More"

        def locator(self, selector):
            return _Empty()

    class _ListLocator:
        def __init__(self, elements):
            self._elements = list(elements)

        def all(self):
            return list(self._elements)

    from apps.outreach.people_selectors import MORE_ACTIONS_SELECTOR

    class _Page:
        def locator(self, selector):
            if selector == MORE_ACTIONS_SELECTOR:
                return _ListLocator([_OtherMore()])
            if selector == _VIS:
                return _ListLocator([_OtherMore()])
            return _ListLocator([])

    assert connect._find_target_more_actions(_Page(), "Target Person") is None


def _probe_page(*, url, body_text, fail_goto=False):
    return FakePage(
        elements={"body": [FakeElement(tag="body", text=body_text)]},
        url=url,
        fail_goto=fail_goto,
    )


def test_invite_probe_connectable_on_target_named_dialog(monkeypatch):
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    page = _probe_page(
        url="https://www.linkedin.com/in/daniel-louis-8bb00b54/",
        body_text="Dialog content start. Add a note to your invitation? "
        "Personalize your invitation to Daniel Louis by adding a note. "
        "Add a note Send without a note Dialog content end.",
    )
    out: dict = {}
    assert connect._probe_invite_page_for_connect(page, "Daniel Louis", out) == "connectable"
    assert out.get("invite_probed") is True
    # Probe returns to the source profile afterwards.
    assert page.url == "https://www.linkedin.com/in/daniel-louis-8bb00b54/"


def test_invite_probe_not_connectable_on_error_marker():
    page = _probe_page(
        url="https://www.linkedin.com/in/someone-else/",
        body_text="This invitation can't be sent. Please enter their email address to connect.",
    )
    assert connect._probe_invite_page_for_connect(page, "Someone Else", None) == "not_connectable"


def test_invite_probe_unknown_without_dialog_or_vanity():
    page = _probe_page(
        url="https://www.linkedin.com/in/someone-else/",
        body_text="Just a generic page with no invitation dialog.",
    )
    assert connect._probe_invite_page_for_connect(page, "Someone Else", None) == "unknown"
    feed = _probe_page(url="https://www.linkedin.com/feed/", body_text="feed")
    assert connect._probe_invite_page_for_connect(feed, "No One", None) == "unknown"
    assert feed.history == []  # no navigation without a profile vanity


def test_invite_probe_unknown_on_navigation_failure():
    page = _probe_page(url="https://www.linkedin.com/in/target-person/", body_text="x", fail_goto=True)
    assert connect._probe_invite_page_for_connect(page, "Target Person", None) == "unknown"


def test_resolver_uses_probe_when_more_unavailable(monkeypatch):
    """More missing + connectable invite dialog -> NOT_CONNECTED (no send here)."""
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    monkeypatch.setattr(connect.random, "uniform", lambda a, b: 0)
    monkeypatch.setattr(
        connect, "_visible_profile_action_texts", lambda page, name: ["Message", "Follow", "More"]
    )
    monkeypatch.setattr(connect, "_find_target_more_actions", lambda page, name: None)
    dialog = (
        "Personalize your invitation to Daniel Louis by adding a note. "
        "Add a note Send without a note"
    )
    page = FakePage(
        elements={"body": [FakeElement(tag="body", text=dialog)]},
        url="https://www.linkedin.com/in/daniel-louis-8bb00b54/",
    )
    out: dict = {}
    state = connect._resolve_connection_state_for_action(page, "Daniel Louis", diagnostics_out=out)
    assert state is ConnectionState.NOT_CONNECTED
    assert out.get("invite_probe") == "connectable"
