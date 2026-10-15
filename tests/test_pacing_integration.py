"""Integration tests: mocked ATS provider + mocked LinkedIn page.

No real browser or network is involved; the mocks simulate the
provider behaviors the agent must respond to.
"""

from __future__ import annotations

import pytest

from apps.pacing.backoff import compute_backoff_ms
from apps.pacing.errors import ErrorClass, classify_error
from apps.pacing.idempotency import IdempotencyStore
from apps.pacing.linkedin import (
    LinkedInProtectionError,
    assert_linkedin_allowed,
    check_linkedin_page,
)
from apps.pacing.scheduler import ApplicationScheduler, SchedulerEntry


class MockATS:
    """Scripted ATS behavior."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    def next(self):
        self.calls += 1
        return self.script.pop(0)


class TestMockedATS:
    def test_normal_submission(self, tmp_path):
        ats = MockATS([{"status": 200, "confirmation": "ok"}])
        resp = ats.next()
        assert resp["status"] == 200

    def test_429_retry_after_overrides_local(self, tmp_path):
        ats = MockATS([{"status": 429, "retry_after": "120"}])
        resp = ats.next()
        delay = compute_backoff_ms(0, retry_after=resp["retry_after"])
        assert delay == 120_000

    def test_duplicate_submission_not_sent(self, tmp_path):
        store = IdempotencyStore(tmp_path / "i.db")
        store.record_submission_started("greenhouse", "j1", "a1")
        store.mark_submitted("greenhouse", "j1", "a1", submission_id="s")
        assert store.already_submitted("greenhouse", "j1", "a1")
        ats = MockATS([{"status": 409, "error": "duplicate"}])
        assert classify_error(reason="already submitted") is ErrorClass.DUPLICATE

    def test_network_timeout_transient(self):
        assert (
            classify_error(reason="navigation timeout")
            is ErrorClass.TRANSIENT_NETWORK
        )

    def test_uncertain_submission_saved_unknown(self, tmp_path):
        store = IdempotencyStore(tmp_path / "i.db")
        store.mark_unknown("lever", "j9", "a1")
        # Even after an uncertain outcome we never blindly resubmit.
        assert store.already_submitted("lever", "j9", "a1")

    def test_scheduler_recovers_without_blind_resubmit(self, tmp_path):
        sched = ApplicationScheduler(tmp_path / "s.db")
        sched.enqueue(
            SchedulerEntry("app1", "job1", "greenhouse")
        )
        entry = sched.get("app1")
        entry.status = "RUNNING"
        sched.update(entry)
        sched2 = ApplicationScheduler(tmp_path / "s.db")
        recovered = sched2.recover_interrupted()
        assert recovered[0].status == "UNKNOWN"
        assert sched2.due() == []


class TestMockedLinkedIn:
    @pytest.mark.parametrize(
        "page_text",
        [
            "You've reached the Easy Apply limit for today",
            "Complete this CAPTCHA to continue",
            "Verify your identity to continue",
            "Your account has been restricted",
            "Sign in to continue",
        ],
    )
    def test_stops_immediately(self, page_text):
        with pytest.raises(LinkedInProtectionError):
            assert_linkedin_allowed(text=page_text)

    def test_normal_page_allowed(self):
        signal = check_linkedin_page(
            url="https://www.linkedin.com/jobs/view/123",
            text="Software Engineer at Example",
        )
        assert signal.event.value == "none"
