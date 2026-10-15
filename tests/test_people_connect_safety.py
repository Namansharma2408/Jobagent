"""Deterministic LinkedIn connection-state detection + safety.

Read-only: the detector inspects visible action labels only and never
clicks Connect, opens dialogs, or sends anything. Only NOT_CONNECTED is
potentially actionable; every other state (including UNKNOWN) is
non-actionable and UNKNOWN is never promoted to NOT_CONNECTED.

Real-world patterns (Vladimir NOT_CONNECTED, Andrew/Carlos UNKNOWN)
are used here only as test evidence, never hard-coded in production.
"""

import pytest

from apps.outreach.connect import (
    ConnectionState,
    ConnectionStateDetail,
    detect_connection_state,
    detect_connection_state_detail,
    is_actionable_state,
    send_connection_request,
)
from apps.pacing.linkedin import LinkedInProtectionError


class _Body:
    def __init__(self, text=""):
        self.text = text

    def inner_text(self, timeout=None):
        return self.text


class _EmptyLocator:
    def all(self):
        return []

    @property
    def first(self):
        return self

    def count(self):
        return 0

    def is_visible(self):
        return False

    def click(self, timeout=None):
        raise AssertionError("no control should be clicked in this path")


class _Page:
    url = "https://www.linkedin.com/in/person/"
    clicks = 0

    def title(self):
        return "Target Person | LinkedIn"

    def __init__(self, text=""):
        self.body = _Body(text)
        self.gotos: list[str] = []

    def goto(self, url, wait_until=None, timeout=None):
        self.gotos.append(url)
        # Shadow the class-level default with the navigated URL.
        self.url = url

    def locator(self, selector):
        if selector == "body":
            return self.body
        # Invite-flow resolution probes href-based anchors; no target link
        # here, so return empty (falls back to canonical-URL vanity).
        return _EmptyLocator()


def _actions(monkeypatch, texts):
    import apps.outreach.connect as connect

    monkeypatch.setattr(
        connect, "_visible_profile_action_texts", lambda page, name: list(texts)
    )


# ---------------------------------------------------------------------------
# Preserved legacy safety behavior (updated to normalized states).
# ---------------------------------------------------------------------------


def test_detects_visible_connection_states(monkeypatch):
    import apps.outreach.connect as connect

    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Connect"])
    assert detect_connection_state(_Page()) is ConnectionState.NOT_CONNECTED
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Pending"])
    assert detect_connection_state(_Page()) is ConnectionState.PENDING
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Connected"])
    assert detect_connection_state(_Page()) is ConnectionState.CONNECTED
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Message"])
    assert detect_connection_state(_Page()) is ConnectionState.MESSAGE_ONLY
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Follow"])
    assert detect_connection_state(_Page()) is ConnectionState.FOLLOW_ONLY
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: ["Following"])
    assert detect_connection_state(_Page()) is ConnectionState.FOLLOW_ONLY
    monkeypatch.setattr(connect, "_visible_profile_action_texts", lambda page, name: [])
    assert detect_connection_state(_Page("This profile is unavailable")) is ConnectionState.UNKNOWN
    assert detect_connection_state(_Page()) is ConnectionState.UNKNOWN


def test_dry_run_never_looks_up_or_clicks_connect(monkeypatch):
    import apps.outreach.connect as connect

    monkeypatch.setattr(
        connect,
        "_resolve_connection_state_for_action",
        lambda page, profile_name: ConnectionState.NOT_CONNECTED,
    )
    monkeypatch.setattr(
        connect,
        "_find_connect_entry",
        lambda page, profile_name: (_ for _ in ()).throw(
            AssertionError("Connect lookup during dry run")
        ),
    )
    monkeypatch.setattr(
        connect,
        "_send_without_note",
        lambda page: (_ for _ in ()).throw(
            AssertionError("Send during dry run")
        ),
    )
    page = _Page()
    outcome = send_connection_request(page, profile_name="Target Person", dry_run=True)
    assert outcome.action == "dry_run"
    assert outcome.state is ConnectionState.NOT_CONNECTED
    # Dry run resolves the target-specific invite URL but never opens it.
    assert "invitation URL resolved" in outcome.detail
    assert "vanityName=person" in outcome.detail
    assert page.gotos == []


def test_click_without_observed_pending_is_not_reported_as_sent(monkeypatch):
    import apps.outreach.connect as connect

    monkeypatch.setattr(
        connect,
        "_resolve_connection_state_for_action",
        lambda page, profile_name: ConnectionState.NOT_CONNECTED,
    )
    # Final verification (post-send) observes UNKNOWN -> unknown, not sent.
    monkeypatch.setattr(
        connect, "detect_connection_state", lambda page, **kw: ConnectionState.UNKNOWN
    )

    def _no_connect_lookup(page, profile_name):
        raise AssertionError("generic Connect lookup must not be used (invite URL flow)")

    monkeypatch.setattr(connect, "_find_connect_entry", _no_connect_lookup)
    monkeypatch.setattr(connect, "_send_without_note", lambda page: "clicked")
    page = _Page()
    outcome = send_connection_request(page, profile_name="Target Person", dry_run=False)
    assert outcome.action == "unknown"
    assert outcome.state is ConnectionState.UNKNOWN
    assert "pending_verification_failed" in outcome.detail
    # Invite URL was opened exactly once; it is target-specific, not a click.
    assert len(page.gotos) == 1
    assert "preload/custom-invite" in page.gotos[0]
    assert "vanityName=person" in page.gotos[0]


# ---------------------------------------------------------------------------
# 1-6. Every required normalized state.
# ---------------------------------------------------------------------------


def test_explicit_connect_is_not_connected(monkeypatch):
    _actions(monkeypatch, ["Connect"])
    detail = detect_connection_state_detail(_Page())
    assert detail.state is ConnectionState.NOT_CONNECTED
    assert detail.evidence == "Connect button visible"
    assert detail.source == "profile_action_button"


def test_explicit_pending_variants(monkeypatch):
    for texts in (["Pending"], ["Pending invitation"], ["Withdraw invitation"]):
        _actions(monkeypatch, texts)
        detail = detect_connection_state_detail(_Page())
        assert detail.state is ConnectionState.PENDING, texts
        assert detail.source == "profile_action_button"


def test_explicit_connected_state(monkeypatch):
    _actions(monkeypatch, ["Connected"])
    assert detect_connection_state(_Page()) is ConnectionState.CONNECTED
    # "Connected" must never be misread as a Connect action.
    _actions(monkeypatch, ["Connected"])
    assert detect_connection_state(_Page()) is not ConnectionState.NOT_CONNECTED


def test_message_only_without_connect(monkeypatch):
    _actions(monkeypatch, ["Message"])
    detail = detect_connection_state_detail(_Page())
    assert detail.state is ConnectionState.MESSAGE_ONLY
    assert "Message" in detail.evidence


def test_follow_only_without_connect(monkeypatch):
    for texts in (["Follow"], ["Following"], ["Follow Vladimir Novakovski"]):
        _actions(monkeypatch, texts)
        assert detect_connection_state(_Page()) is ConnectionState.FOLLOW_ONLY, texts


def test_no_recognizable_ui_is_unknown(monkeypatch):
    _actions(monkeypatch, [])
    detail = detect_connection_state_detail(_Page())
    assert detail.state is ConnectionState.UNKNOWN
    assert detail.evidence == "No unambiguous connection state detected"
    assert detail.source == "profile_action_button"


def test_bare_withdraw_alone_is_unknown_not_pending(monkeypatch):
    # "Withdraw" without invitation context is insufficient evidence.
    _actions(monkeypatch, ["Withdraw"])
    assert detect_connection_state(_Page()) is ConnectionState.UNKNOWN


# ---------------------------------------------------------------------------
# 7. Conflicting signals resolve by strict precedence.
# ---------------------------------------------------------------------------


def test_precedence_connected_over_pending_over_connect(monkeypatch):
    _actions(monkeypatch, ["Connected", "Pending", "Connect"])
    assert detect_connection_state(_Page()) is ConnectionState.CONNECTED
    _actions(monkeypatch, ["Pending", "Connect"])
    assert detect_connection_state(_Page()) is ConnectionState.PENDING


def test_precedence_connect_over_message_over_follow(monkeypatch):
    _actions(monkeypatch, ["Connect", "Message"])
    assert detect_connection_state(_Page()) is ConnectionState.NOT_CONNECTED
    _actions(monkeypatch, ["Message", "Follow"])
    assert detect_connection_state(_Page()) is ConnectionState.MESSAGE_ONLY
    _actions(monkeypatch, ["Connected", "Connect"])
    assert detect_connection_state(_Page()) is ConnectionState.CONNECTED


# ---------------------------------------------------------------------------
# 8. Protection / challenge keeps existing behavior + non-actionable.
# ---------------------------------------------------------------------------


def test_protection_raises_and_is_non_actionable(monkeypatch):
    _actions(monkeypatch, ["Connect"])
    with pytest.raises(LinkedInProtectionError):
        detect_connection_state(_Page("captcha challenge: please verify"))
    assert not is_actionable_state(ConnectionState.UNKNOWN)
    assert not is_actionable_state("UNKNOWN")


def test_checkpoint_url_raises(monkeypatch):
    class _Checkpoint(_Page):
        url = "https://www.linkedin.com/checkpoint/challenge/"

    _actions(monkeypatch, ["Connect"])
    with pytest.raises(LinkedInProtectionError):
        detect_connection_state(_Checkpoint())


# ---------------------------------------------------------------------------
# 9. Unexpected DOM -> UNKNOWN, never NOT_CONNECTED.
# ---------------------------------------------------------------------------


def test_unexpected_dom_is_unknown(monkeypatch):
    _actions(monkeypatch, ["Connect", "Message"])
    # Body unreadable -> UNKNOWN (read-only failure, no guess).
    class _Broken(_Page):
        def locator(self, selector):
            raise RuntimeError("unexpected DOM")

    assert detect_connection_state(_Broken()) is ConnectionState.UNKNOWN
    # Unavailable profile copy -> UNKNOWN, never actionable.
    _actions(monkeypatch, [])
    assert detect_connection_state(_Page("member not found")) is ConnectionState.UNKNOWN
    assert not is_actionable_state(detect_connection_state(_Page("member not found")))


def test_target_mismatch_is_unknown(monkeypatch):
    _actions(monkeypatch, ["Connect"])
    detail = detect_connection_state_detail(
        _Page(), expected_url="https://www.linkedin.com/in/someone-else/"
    )
    assert detail.state is ConnectionState.UNKNOWN
    assert "mismatch" in detail.evidence.lower()


# ---------------------------------------------------------------------------
# 10. Detector never clicks.
# ---------------------------------------------------------------------------


def test_detector_never_clicks(monkeypatch):
    import apps.outreach.connect as connect

    clicks: list[str] = []

    class _ClickableBody(_Body):
        def click(self, timeout=None):
            clicks.append("body-click")

    class _ClickablePage(_Page):
        def locator(self, selector):
            if selector == "body":
                return _ClickableBody("")
            raise AssertionError(f"unexpected selector lookup: {selector}")

        def click(self, selector=None, timeout=None):
            clicks.append(str(selector))

    _actions(monkeypatch, ["Connect"])
    assert detect_connection_state(_ClickablePage()) is ConnectionState.NOT_CONNECTED
    _actions(monkeypatch, ["Pending"])
    assert detect_connection_state(_ClickablePage()) is ConnectionState.PENDING
    _actions(monkeypatch, [])
    assert detect_connection_state(_ClickablePage()) is ConnectionState.UNKNOWN
    assert clicks == []


def test_detection_does_not_open_connect_menu(monkeypatch):
    import apps.outreach.connect as connect

    _actions(monkeypatch, ["Connect"])
    monkeypatch.setattr(
        connect,
        "_find_connect_entry",
        lambda page: (_ for _ in ()).throw(AssertionError("must not look up Connect entry")),
    )
    # Pure detection path; the Connect-entry helper is send-only.
    assert detect_connection_state(_Page()) is ConnectionState.NOT_CONNECTED


# ---------------------------------------------------------------------------
# 11. Determinism.
# ---------------------------------------------------------------------------


def test_repeated_identical_dom_is_identical(monkeypatch):
    for texts in (
        ["Connect"],
        ["Pending"],
        ["Connected"],
        ["Message"],
        ["Follow"],
        [],
        ["Connect", "Message"],
    ):
        _actions(monkeypatch, texts)
        first = detect_connection_state_detail(_Page())
        for _ in range(5):
            again = detect_connection_state_detail(_Page())
            assert again == first


def test_state_enum_values_are_exact():
    assert {s.value for s in ConnectionState if "REQUEST" not in s.name and "FOLLOWING" != s.name and "UNAVAILABLE" != s.name} == {
        "NOT_CONNECTED",
        "PENDING",
        "CONNECTED",
        "MESSAGE_ONLY",
        "FOLLOW_ONLY",
        "UNKNOWN",
    }


# ---------------------------------------------------------------------------
# Real-world evidence patterns (test-only, never prod logic).
# ---------------------------------------------------------------------------


def test_real_world_evidence_patterns(monkeypatch):
    # Vladimir pattern: explicit Connect -> NOT_CONNECTED with reason.
    _actions(monkeypatch, ["Connect Vladimir Novakovski"])
    detail = detect_connection_state_detail(_Page())
    assert detail.state is ConnectionState.NOT_CONNECTED
    # Andrew/Carlos pattern: no unambiguous relationship control ->
    # UNKNOWN with an explanation instead of a guess.
    _actions(monkeypatch, [])
    detail = detect_connection_state_detail(_Page())
    assert detail.state is ConnectionState.UNKNOWN
    assert detail.evidence  # explains WHY it stays UNKNOWN


# ---------------------------------------------------------------------------
# 12-13. Actionability: only NOT_CONNECTED is potentially actionable.
# ---------------------------------------------------------------------------


def test_only_not_connected_is_actionable():
    assert is_actionable_state(ConnectionState.NOT_CONNECTED) is True
    assert is_actionable_state("NOT_CONNECTED") is True
    for state in (
        ConnectionState.PENDING,
        ConnectionState.CONNECTED,
        ConnectionState.MESSAGE_ONLY,
        ConnectionState.FOLLOW_ONLY,
        ConnectionState.UNKNOWN,
        None,
        "",
        "PENDING",
    ):
        assert is_actionable_state(state) is False, state


def test_unknown_never_becomes_actionable(monkeypatch):
    import apps.outreach.connect as connect

    for texts in ([], ["Follow"], ["Message"], ["Blah unknown label"]):
        _actions(monkeypatch, texts)
        state = detect_connection_state(_Page())
        if state is ConnectionState.UNKNOWN:
            assert not is_actionable_state(state)
    # Even a legacy UNAVAILABLE alias resolves to non-actionable UNKNOWN.
    assert ConnectionState.UNAVAILABLE is ConnectionState.UNKNOWN
    assert not is_actionable_state(ConnectionState.UNAVAILABLE)


def test_send_path_blocks_every_non_not_connected(monkeypatch):
    import apps.outreach.connect as connect

    expectations = {
        ConnectionState.CONNECTED: "already_connected",
        ConnectionState.PENDING: "pending",
        ConnectionState.FOLLOW_ONLY: "blocked",
        ConnectionState.MESSAGE_ONLY: "blocked",
        ConnectionState.UNKNOWN: "unknown",
    }
    for state, action in expectations.items():
        monkeypatch.setattr(
            connect,
            "_resolve_connection_state_for_action",
            lambda page, profile_name, s=state: s,
        )
        outcome = send_connection_request(_Page(), profile_name="Target Person", dry_run=False)
        assert outcome.action == action, state
        assert not is_actionable_state(outcome.state)


# ---------------------------------------------------------------------------
# 14. Selected-target-only inspection (workflow) + visit limit.
# ---------------------------------------------------------------------------


def _workflow(tmp_path):
    import sys

    sys.path.insert(0, "tests")
    from fakes import FakePage
    from apps.outreach.people_config import PeopleCampaignConfig
    from apps.outreach.people_store import PeopleCandidateStore
    from apps.outreach.people_workflow import CompanyPeopleWorkflow
    from apps.pacing.controller import PacingController

    page = FakePage(url="https://www.linkedin.com/in/target/")
    store = PeopleCandidateStore(tmp_path / "t.db")
    config = PeopleCampaignConfig(
        max_targets_per_company=8,
        max_companies_per_run=5,
        max_profiles_to_visit_per_run=5,
        max_load_attempts=1,
        scrolls_per_load=1,
        dry_run=True,
        log_path=str(tmp_path / "people-log.json"),
    )
    pacing = PacingController(sleep=lambda s: None, rng=lambda a, b: a)
    wf = CompanyPeopleWorkflow(page=page, store=store, config=config, pacing=pacing)
    return wf, store, page


def _queued_target(store, url, name="Target Person"):
    store.upsert_discovery(
        [{"profile_url": url, "name": name, "title": "Software Engineer"}],
        company="Acme",
    )
    store.upsert_classification(
        url, category="ENGINEERING", score=48, reason="x", confidence=0.9
    )
    store.set_status(url, "queued")


def test_workflow_inspects_only_selected_targets(tmp_path, monkeypatch):
    import apps.outreach.people_workflow as wf_mod
    from apps.outreach.ranking import RankedCandidate
    from apps.outreach.classification import RoleCategory

    wf, store, page = _workflow(tmp_path)
    selected_url = "https://www.linkedin.com/in/selected-target/"
    unselected_url = "https://www.linkedin.com/in/unselected-target/"
    _queued_target(store, selected_url)
    _queued_target(store, unselected_url)

    def _fake_detail(pg):
        return ConnectionStateDetail(
            ConnectionState.NOT_CONNECTED, "Connect button visible", "profile_action_button"
        )

    monkeypatch.setattr(wf_mod, "detect_connection_state_detail", lambda pg: _fake_detail(pg))
    monkeypatch.setattr(wf_mod, "verify_profile_target", lambda page, **kw: (True, "ok"))
    monkeypatch.setattr(wf_mod, "_body_text", lambda pg: "profile body")

    targets = [
        RankedCandidate(
            name="Target Person",
            profile_url=selected_url,
            title="Software Engineer",
            category=RoleCategory.ENGINEERING,
            score=48,
            reason="Engineering role",
            confidence=0.9,
        )
    ]
    states, errors, visited = wf.inspect_connection_states(targets, max_profiles=5)
    assert visited == 1  # unselected target never visited
    assert set(states) == {selected_url}
    assert errors == []
    assert store.get(unselected_url)["connection_state"] == ""


def test_workflow_respects_visit_limit_and_skips_processed(tmp_path, monkeypatch):
    import apps.outreach.people_workflow as wf_mod
    from apps.outreach.ranking import RankedCandidate
    from apps.outreach.classification import RoleCategory

    wf, store, page = _workflow(tmp_path)
    urls = [f"https://www.linkedin.com/in/target-{i}/" for i in range(3)]
    for url in urls:
        _queued_target(store, url)
    # Pre-process one target: inspection must reuse stored state, no visit.
    store.set_status(urls[2], "processed", connection_state="FOLLOW_ONLY")

    monkeypatch.setattr(
        wf_mod,
        "detect_connection_state_detail",
        lambda pg: ConnectionStateDetail(
            ConnectionState.NOT_CONNECTED, "Connect button visible", "profile_action_button"
        ),
    )
    monkeypatch.setattr(wf_mod, "verify_profile_target", lambda page, **kw: (True, "ok"))
    monkeypatch.setattr(wf_mod, "_body_text", lambda pg: "profile body")

    from apps.outreach.people_store import PeopleCandidateStore  # noqa: F401

    targets = [
        RankedCandidate(
            name="Target Person",
            profile_url=url,
            title="Software Engineer",
            category=RoleCategory.ENGINEERING,
            score=48,
            reason="Engineering role",
            confidence=0.9,
        )
        for url in urls
    ]
    states, _, visited = wf.inspect_connection_states(targets, max_profiles=1)
    assert visited == 1  # configured limit respected (loop stops at limit)
    assert len(states) == 1
    # Within budget, already-processed targets reuse stored state with no visit.
    states, _, visited = wf.inspect_connection_states(targets, max_profiles=5)
    assert visited == 2  # third target reused without a visit
    assert states[urls[2]] == "FOLLOW_ONLY"


def test_workflow_state_to_status_mapping(tmp_path, monkeypatch):
    import apps.outreach.people_workflow as wf_mod
    from apps.outreach.ranking import RankedCandidate
    from apps.outreach.classification import RoleCategory

    cases = {
        ConnectionState.NOT_CONNECTED: "queued",
        ConnectionState.PENDING: "pending",
        ConnectionState.CONNECTED: "connected",
        ConnectionState.MESSAGE_ONLY: "processed",
        ConnectionState.FOLLOW_ONLY: "processed",
        ConnectionState.UNKNOWN: "unknown",
    }
    for state, expected_status in cases.items():
        wf, store, page = _workflow(tmp_path / f"db-{state.value}")
        url = "https://www.linkedin.com/in/mapped-target/"
        _queued_target(store, url)
        monkeypatch.setattr(
            wf_mod,
            "detect_connection_state_detail",
            lambda pg, s=state: ConnectionStateDetail(s, "evidence", "profile_action_button"),
        )
        monkeypatch.setattr(wf_mod, "verify_profile_target", lambda page, **kw: (True, "ok"))
        monkeypatch.setattr(wf_mod, "_body_text", lambda pg: "profile body")
        targets = [
            RankedCandidate(
                name="Target Person",
                profile_url=url,
                title="Software Engineer",
                category=RoleCategory.ENGINEERING,
                score=48,
                reason="Engineering role",
                confidence=0.9,
            )
        ]
        states, _, _ = wf.inspect_connection_states(targets, max_profiles=5)
        assert states[url] == state.value
        assert store.get(url)["status"] == expected_status
        # Only NOT_CONNECTED (queued) is potentially actionable.
        assert (expected_status == "queued") == is_actionable_state(state)
