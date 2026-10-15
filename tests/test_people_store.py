from __future__ import annotations

from pathlib import Path

import pytest

from apps.outreach.people_store import (
    InvalidCandidateTransition,
    PeopleCandidateStore,
)


def _seed_unknown(store: PeopleCandidateStore, profile_url: str) -> None:
    store.upsert_discovery(
        [{"profile_url": profile_url, "name": "Unknown Person", "title": ""}],
        company="example",
        company_url="https://www.linkedin.com/company/example/",
    )
    store.upsert_classification(
        profile_url,
        category="UNKNOWN",
        score=0,
        reason="Insufficient current-role evidence",
        confidence=0.5,
        status="unknown",
    )


def test_record_observation_error_preserves_unknown_status(tmp_path: Path) -> None:
    store = PeopleCandidateStore(tmp_path / "people.db")
    profile = "https://www.linkedin.com/in/example-person/"
    _seed_unknown(store, profile)

    store.record_observation_error(
        profile,
        last_error="net::ERR_NAME_NOT_RESOLVED",
    )

    row = store.get(profile)
    assert row is not None
    assert row["status"] == "unknown"
    assert row["connection_state"] == ""
    assert row["last_error"] == "net::ERR_NAME_NOT_RESOLVED"


def test_unknown_cannot_become_failed_via_normal_transition(tmp_path: Path) -> None:
    store = PeopleCandidateStore(tmp_path / "people.db")
    profile = "https://www.linkedin.com/in/example-person/"
    _seed_unknown(store, profile)

    with pytest.raises(InvalidCandidateTransition):
        store.set_status(profile, "failed", last_error="navigation failed")

    row = store.get(profile)
    assert row is not None
    assert row["status"] == "unknown"
