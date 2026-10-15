"""Regression: More-menu Connect resolution is target-scoped.

Read-only `detect_connection_state_detail` never clicks More, so
`Message + Follow + More -> Connect` stays MESSAGE_ONLY there.
`_resolve_connection_state_for_action` (send path only) may click ONLY
the target's More button to discover a hidden Connect.
"""

from __future__ import annotations

import apps.outreach.connect as connect
from apps.outreach.connect import (
    ConnectionState,
    _resolve_connection_state_for_action,
    detect_connection_state_detail,
    send_connection_request,
)
from apps.outreach.people_selectors import CONNECT_MENU_ITEM_SELECTOR


# ---------------------------------------------------------------------------
# Minimal fakes for _resolve tests (mock visible texts + More lookup).
# ---------------------------------------------------------------------------


class _FakeBody:
    def __init__(self, text="profile body"):
        self._text = text

    def inner_text(self, timeout=None):
        return self._text


class _FakeMenuItem:
    def __init__(self, visible=True):
        self._visible = visible

    def is_visible(self):
        return self._visible


class _FakeMenuLocator:
    def __init__(self, items):
        self._items = list(items)

    def all(self):
        return list(self._items)


class _FakeMore:
    def __init__(self):
        self.clicks = 0

    def click(self, timeout=None):
        self.clicks += 1


class _FakeKeyboard:
    def __init__(self):
        self.presses: list[str] = []

    def press(self, key):
        self.presses.append(key)


class _FakePage:
    def __init__(self, body_text="profile body", menu_items=None):
        self.url = "https://www.linkedin.com/in/target/"
        self._body = _FakeBody(body_text)
        self._menu_items = list(menu_items or [])
        self.keyboard = _FakeKeyboard()
        self.gotos: list[str] = []

    def goto(self, url, wait_until=None, timeout=None):
        self.gotos.append(url)
        self.url = url

    def locator(self, selector):
        if selector == "body":
            return self._body
        if selector == CONNECT_MENU_ITEM_SELECTOR:
            return _FakeMenuLocator(self._menu_items)
        return _FakeMenuLocator([])


def _setup_resolve(monkeypatch, *, texts, more, menu_visible: bool):
    """Mock visible texts + target More lookup; no sleeping in tests."""
    monkeypatch.setattr(
        connect, "_visible_profile_action_texts", lambda page, name: list(texts)
    )
    monkeypatch.setattr(connect, "_find_target_more_actions", lambda page, name: more)
    monkeypatch.setattr(connect.time, "sleep", lambda *a, **k: None)
    # random.uniform used for the brief menu wait; keep deterministic.
    monkeypatch.setattr(connect.random, "uniform", lambda a, b: 0)


def test_more_menu_connect_is_not_connected(monkeypatch):
    more = _FakeMore()
    page = _FakePage(menu_items=[_FakeMenuItem(True)])
    _setup_resolve(monkeypatch, texts=["Message", "Follow", "More"], more=more, menu_visible=True)
    state = _resolve_connection_state_for_action(page, "Target Person")
    assert state is ConnectionState.NOT_CONNECTED
    assert more.clicks == 1  # only the target's More was clicked
    assert "Escape" in page.keyboard.presses  # menu returned to closed state


def test_more_menu_without_connect_is_message_only(monkeypatch):
    more = _FakeMore()
    page = _FakePage(menu_items=[])
    _setup_resolve(monkeypatch, texts=["Message", "Follow", "More"], more=more, menu_visible=False)
    state = _resolve_connection_state_for_action(page, "Target Person")
    assert state is ConnectionState.MESSAGE_ONLY
    assert more.clicks == 1


def test_recommendation_card_connect_is_ignored(monkeypatch):
    """Target has no Connect; a rec-card Connect must not promote state."""
    more = _FakeMore()
    # Menu for the TARGET has no Connect (empty). A generic rec-card Connect
    # control elsewhere on the page must not leak into the resolution.
    page = _FakePage(menu_items=[])
    _setup_resolve(monkeypatch, texts=["Message", "Follow"], more=more, menu_visible=False)
    state = _resolve_connection_state_for_action(page, "Target Person")
    assert state is ConnectionState.MESSAGE_ONLY
    assert state is not ConnectionState.NOT_CONNECTED


def test_direct_connect_is_not_connected(monkeypatch):
    page = _FakePage(menu_items=[])
    _setup_resolve(monkeypatch, texts=["Connect"], more=None, menu_visible=False)
    assert _resolve_connection_state_for_action(page, "Target Person") is ConnectionState.NOT_CONNECTED


def test_connected_stays_connected(monkeypatch):
    page = _FakePage(menu_items=[])
    _setup_resolve(monkeypatch, texts=["Connected"], more=None, menu_visible=False)
    assert _resolve_connection_state_for_action(page, "Target Person") is ConnectionState.CONNECTED


def test_pending_stays_pending(monkeypatch):
    page = _FakePage(menu_items=[])
    _setup_resolve(monkeypatch, texts=["Pending"], more=None, menu_visible=False)
    assert _resolve_connection_state_for_action(page, "Target Person") is ConnectionState.PENDING


def test_tim_fournet_observed_case(monkeypatch):
    """Exact observed case: Message, Follow, More; More menu has Connect."""
    more = _FakeMore()
    page = _FakePage(
        body_text="Tim Fournet profile body",
        menu_items=[_FakeMenuItem(True)],
    )
    _setup_resolve(
        monkeypatch,
        texts=["Message", "Follow", "More"],
        more=more,
        menu_visible=True,
    )
    state = _resolve_connection_state_for_action(page, "Tim Fournet")
    assert state is ConnectionState.NOT_CONNECTED
    assert state is not ConnectionState.MESSAGE_ONLY


def test_detector_remains_read_only_for_more_menu_case(monkeypatch):
    """detect_connection_state_detail must NOT open More; stays MESSAGE_ONLY."""
    monkeypatch.setattr(
        connect, "_visible_profile_action_texts", lambda page, name: ["Message", "Follow"]
    )

    class _NoClickPage(_FakePage):
        def locator(self, selector):
            if selector == "body":
                return self._body
            raise AssertionError(f"detector must not query selector: {selector}")

    page = _NoClickPage()
    page.title = lambda: "Tim Fournet | LinkedIn"
    detail = detect_connection_state_detail(page)
    assert detail.state is ConnectionState.MESSAGE_ONLY


def test_send_request_uses_target_scoped_connect_entry(monkeypatch):
    """send uses the target-specific invite URL; never a Connect control."""
    more = _FakeMore()
    page = _FakePage(
        body_text="Tim Fournet profile body",
        menu_items=[_FakeMenuItem(True)],
    )
    page.url = "https://www.linkedin.com/in/tim-fournet/"
    _setup_resolve(monkeypatch, texts=["Message", "Follow", "More"], more=more, menu_visible=True)

    def _no_connect_lookup(page_arg, profile_name):
        raise AssertionError("generic Connect lookup must not be used (invite URL flow)")

    monkeypatch.setattr(connect, "_find_connect_entry", _no_connect_lookup)
    monkeypatch.setattr(connect, "_send_without_note", lambda pg: "clicked")
    # Final verification observes PENDING -> sent.
    monkeypatch.setattr(
        connect, "detect_connection_state", lambda pg, **kw: ConnectionState.PENDING
    )
    outcome = send_connection_request(
        page,
        profile_name="Tim Fournet",
        profile_url="https://www.linkedin.com/in/tim-fournet/",
        dry_run=False,
        send_without_note=True,
    )
    assert outcome.action == "sent"
    assert outcome.state is ConnectionState.PENDING
    # Exactly one navigation to the target-specific invite URL.
    assert len(page.gotos) == 1
    assert page.gotos[0].startswith("https://www.linkedin.com/preload/custom-invite/")
    assert "vanityName=tim-fournet" in page.gotos[0]


def test_target_scoping_helpers_ignore_recommendation_cards():
    """_find_target_more_actions / matchers pick target, not rec card."""
    import sys

    sys.path.insert(0, "tests")
    from fakes import FakeElement, FakePage as FullFakePage
    from apps.outreach.connect import (
        _connect_control_matches_target,
        _find_target_more_actions,
    )
    from apps.outreach.people_selectors import (
        DIRECT_CONNECT_SELECTOR,
        MORE_ACTIONS_SELECTOR,
    )

    target_more = FakeElement(tag="button", attrs={}, text="Tim Fournet More actions")
    rec_more = FakeElement(tag="button", attrs={}, text="Someone Else More")
    page = FullFakePage(
        elements={MORE_ACTIONS_SELECTOR: [rec_more, target_more]},
        url="https://www.linkedin.com/in/tim-fournet/",
    )
    found = _find_target_more_actions(page, "Tim Fournet")
    assert found is target_more

    target_connect = FakeElement(
        tag="button", attrs={"aria-label": "Invite Tim Fournet to connect"}, text="Connect"
    )
    rec_connect = FakeElement(
        tag="button", attrs={"aria-label": "Invite Someone Else to connect"}, text="Connect"
    )
    assert _connect_control_matches_target(target_connect, "Tim Fournet") is True
    assert _connect_control_matches_target(rec_connect, "Tim Fournet") is False

    # End-to-end entry lookup with only a rec-card direct Connect finds nothing
    # without opening the target More menu (which here has no Connect menu).
    from apps.outreach.people_selectors import CONNECT_MENU_ITEM_SELECTOR as MENU_SEL

    page2 = FullFakePage(
        elements={
            DIRECT_CONNECT_SELECTOR: [rec_connect],
            MORE_ACTIONS_SELECTOR: [target_more],
            MENU_SEL: [],
        },
        url="https://www.linkedin.com/in/tim-fournet/",
    )
    import apps.outreach.connect as cmod

    orig_sleep = cmod.time.sleep
    orig_uniform = cmod.random.uniform
    cmod.time.sleep = lambda *a, **k: None
    cmod.random.uniform = lambda a, b: 0
    try:
        assert cmod._find_connect_entry(page2, "Tim Fournet") is None
    finally:
        cmod.time.sleep = orig_sleep
        cmod.random.uniform = orig_uniform
