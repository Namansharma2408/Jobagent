from __future__ import annotations

from types import SimpleNamespace

import pytest

import apps.outreach.people_workflow as people_workflow
from apps.outreach.people_workflow import CompanyPeopleWorkflow


class _FakePage:
    def __init__(self, exc: Exception | None = None) -> None:
        self.url = "https://www.linkedin.com/in/example-person/"
        self.exc = exc
        self.goto_calls = 0

    def goto(self, *args, **kwargs):
        self.goto_calls += 1
        if self.exc is not None:
            raise self.exc


class _FakeStore:
    def __init__(self, statuses: dict[str, str]) -> None:
        self.statuses = statuses
        self.observation_errors: list[tuple[str, str]] = []
        self.failed: list[tuple[str, str]] = []

    def get(self, profile_url: str):
        return {"status": self.statuses[profile_url], "connection_state": ""}

    def record_observation_error(self, profile_url: str, *, last_error: str, **kwargs) -> None:
        self.observation_errors.append((profile_url, last_error))

    def set_status(self, profile_url: str, status: str, **kwargs) -> None:
        self.failed.append((profile_url, status))


def _workflow(page, store):
    config = SimpleNamespace()
    workflow = CompanyPeopleWorkflow(
        page=page,
        store=store,
        config=config,
        pacing=SimpleNamespace(),
        outreach_logger=lambda *args, **kwargs: None,
    )
    workflow._wait = lambda action: None
    return workflow


def _target(profile_url: str, name: str = "Example Person"):
    return SimpleNamespace(profile_url=profile_url, name=name)


def test_unknown_candidate_navigation_error_does_not_transition_to_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    profile = "https://www.linkedin.com/in/example-person/"
    page = _FakePage(RuntimeError("net::ERR_NAME_NOT_RESOLVED"))
    store = _FakeStore({profile: "unknown"})
    workflow = _workflow(page, store)

    monkeypatch.setattr(people_workflow, "_body_text", lambda page: "")
    monkeypatch.setattr(people_workflow, "assert_linkedin_allowed", lambda **kwargs: None)

    states, errors, visited = workflow.inspect_connection_states(
        [_target(profile)],
        max_profiles=1,
    )

    assert states == {}
    assert visited == 0
    assert errors == [
        "PROFILE_NAVIGATION_ERROR: RuntimeError: net::ERR_NAME_NOT_RESOLVED"
    ]
    assert store.observation_errors == [(profile, "net::ERR_NAME_NOT_RESOLVED")]
    assert store.failed == []
    assert workflow.halted is False


def test_repeated_dns_failures_halt_before_more_profile_navigation(monkeypatch: pytest.MonkeyPatch) -> None:
    profiles = [
        "https://www.linkedin.com/in/example-one/",
        "https://www.linkedin.com/in/example-two/",
        "https://www.linkedin.com/in/example-three/",
    ]
    page = _FakePage(RuntimeError("net::ERR_NAME_NOT_RESOLVED"))
    store = _FakeStore({profile: "unknown" for profile in profiles})
    workflow = _workflow(page, store)

    events: list[tuple[str, dict]] = []
    workflow._event = lambda event, **kwargs: events.append((event, kwargs))

    monkeypatch.setattr(people_workflow, "_body_text", lambda page: "")
    monkeypatch.setattr(people_workflow, "assert_linkedin_allowed", lambda **kwargs: None)

    states, errors, visited = workflow.inspect_connection_states(
        [_target(profile) for profile in profiles],
        max_profiles=3,
    )

    assert states == {}
    assert visited == 0
    assert page.goto_calls == 2
    assert workflow.halted is True
    assert workflow.halt_reason == "browser_network_unusable"
    assert len(store.observation_errors) == 2
    assert any(event == "BROWSER_NETWORK_ERROR" for event, _ in events)
    assert errors[-1] == "PROFILE_NAVIGATION_ERROR: RuntimeError: net::ERR_NAME_NOT_RESOLVED"
