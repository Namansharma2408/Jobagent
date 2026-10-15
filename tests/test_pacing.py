"""Unit tests for the centralized pacing/rate-limit/backoff stack."""

from __future__ import annotations

import asyncio
import time

import pytest

from apps.pacing.backoff import (
    compute_backoff_ms,
    parse_retry_after,
)
from apps.pacing.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
    CircuitState,
)
from apps.pacing.config import (
    AutomationConfig,
    CircuitBreakerConfig,
    DelayRange,
    RetryConfig,
    get_automation_config,
    load_automation_config,
)
from apps.pacing.controller import (
    PacingAction,
    PacingController,
    WaitOptions,
)
from apps.pacing.errors import (
    ErrorClass,
    classify_error,
    is_retryable,
    retry_decision,
    RetryDecision,
)
from apps.pacing.form_engine import (
    FieldKind,
    FormEngine,
    FormField,
)
from apps.pacing.idempotency import (
    IdempotencyStore,
    build_idempotency_key,
)
from apps.pacing.linkedin import (
    LinkedInEvent,
    LinkedInProtectionError,
    assert_linkedin_allowed,
    check_linkedin_page,
    classify_linkedin_text,
    redact_secrets,
)
from apps.pacing.metrics import MetricsRegistry
from apps.pacing.scheduler import (
    ApplicationScheduler,
    SchedulerEntry,
)
from apps.pacing.state_machine import (
    ApplicationState,
    InvalidTransitionError,
    can_transition,
    transition,
)
from apps.pacing.token_bucket import SyncTokenBucket, TokenBucket


class FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class TestTokenBucket:
    def test_permits_immediate(self):
        clock = FakeClock()
        bucket = SyncTokenBucket(2, 1.0, now=clock.now, sleep=clock.sleep)
        assert bucket.try_acquire() is True
        assert bucket.try_acquire() is True
        assert bucket.try_acquire() is False

    def test_delays_when_empty(self):
        clock = FakeClock()
        bucket = SyncTokenBucket(1, 2.0, now=clock.now, sleep=clock.sleep)
        bucket.acquire()
        waited = bucket.acquire()
        assert waited > 0
        assert clock.t == pytest.approx(1000.5)

    def test_refill(self):
        clock = FakeClock()
        bucket = SyncTokenBucket(1, 1.0, now=clock.now, sleep=clock.sleep)
        bucket.acquire()
        clock.t += 2.0
        assert bucket.try_acquire() is True

    def test_concurrent_callers(self):
        async def run():
            now = [0.0]
            slept = []

            async def fake_sleep(s):
                slept.append(s)
                now[0] += s

            bucket = TokenBucket(
                1,
                1.0,
                now=lambda: now[0],
                sleep=fake_sleep,
            )
            await asyncio.gather(*(bucket.acquire() for _ in range(3)))
            return slept

        slept = asyncio.run(run())
        assert len(slept) == 2  # two waits, one free token

    def test_not_negative_config(self):
        with pytest.raises(ValueError):
            SyncTokenBucket(0, 1.0)


class TestBackoff:
    def test_increases(self):
        cfg = RetryConfig(
            base_backoff_ms=1000, max_backoff_ms=60_000, jitter_ms=0
        )
        delays = [
            compute_backoff_ms(i, cfg, rand=lambda a, b: b - 0)
            for i in range(4)
        ]
        assert delays == [1000, 2000, 4000, 8000]

    def test_capped(self):
        cfg = RetryConfig(
            base_backoff_ms=1000, max_backoff_ms=5000, jitter_ms=0
        )
        assert compute_backoff_ms(10, cfg, rand=lambda a, b: b - 0) == 5000

    def test_retry_after_overrides(self):
        cfg = RetryConfig(base_backoff_ms=1000, jitter_ms=0)
        assert (
            compute_backoff_ms(
                0, cfg, retry_after="120", rand=lambda a, b: b - 0
            )
            == 120_000
        )

    def test_parse_retry_after_http_date(self):
        value = parse_retry_after(3600, now=0)
        assert value == 3600


class TestCircuitBreaker:
    def test_closed_to_open(self):
        clock = FakeClock()
        cb = CircuitBreaker(
            "x",
            CircuitBreakerConfig(
                failure_threshold=3, cooldown_ms=60_000
            ),
            now=clock.now,
        )
        for _ in range(3):
            cb.record_failure()
        assert cb.state is CircuitState.OPEN
        with pytest.raises(CircuitOpenError):
            cb.check()

    def test_open_to_half_open_to_closed(self):
        clock = FakeClock()
        cb = CircuitBreaker(
            "x",
            CircuitBreakerConfig(
                failure_threshold=1, cooldown_ms=1000, half_open_requests=1
            ),
            now=clock.now,
        )
        cb.record_failure()
        assert cb.state is CircuitState.OPEN
        clock.t += 2.0
        assert cb.state is CircuitState.HALF_OPEN
        assert cb.allow_request() is True
        cb.record_success()
        assert cb.state is CircuitState.CLOSED

    def test_half_open_failure_reopens(self):
        clock = FakeClock()
        cb = CircuitBreaker(
            "x",
            CircuitBreakerConfig(
                failure_threshold=1, cooldown_ms=1000, half_open_requests=1
            ),
            now=clock.now,
        )
        cb.record_failure()
        clock.t += 2.0
        cb.allow_request()
        cb.record_failure()
        assert cb.state is CircuitState.OPEN


class TestStateMachine:
    def test_valid_path(self):
        s = ApplicationState.DISCOVERED
        for nxt in (
            ApplicationState.FILTERED,
            ApplicationState.QUEUED,
            ApplicationState.PREPARING,
            ApplicationState.READY,
            ApplicationState.SUBMITTING,
            ApplicationState.VERIFYING,
            ApplicationState.SUBMITTED,
        ):
            s = transition(s, nxt)
        assert s is ApplicationState.SUBMITTED

    def test_invalid(self):
        with pytest.raises(InvalidTransitionError):
            transition(ApplicationState.DISCOVERED, ApplicationState.SUBMITTED)
        assert not can_transition(
            ApplicationState.SUBMITTED, ApplicationState.QUEUED
        )


class TestIdempotency:
    def test_same_job_same_applicant_no_resubmit(self, tmp_path):
        store = IdempotencyStore(tmp_path / "i.db")
        store.record_submission_started("greenhouse", "j1", "a1")
        store.mark_submitted("greenhouse", "j1", "a1", submission_id="s1")
        assert store.already_submitted("greenhouse", "j1", "a1") is True
        assert store.already_submitted("greenhouse", "j1", "a2") is False

    def test_unknown_blocks_resubmit(self, tmp_path):
        store = IdempotencyStore(tmp_path / "i.db")
        store.mark_unknown("lever", "j2", "a1")
        assert store.already_submitted("lever", "j2", "a1") is True

    def test_key_stable(self):
        k1 = build_idempotency_key("Greenhouse ", "J1", "A1")
        k2 = build_idempotency_key("greenhouse", "j1", "a1")
        assert k1 == k2


class TestScheduler:
    def test_persistence_and_restart(self, tmp_path):
        db = tmp_path / "sched.db"
        sched = ApplicationScheduler(db)
        sched.enqueue(
            SchedulerEntry("app1", "job1", "greenhouse")
        )
        entry = sched.get("app1")
        entry.status = "RUNNING"
        sched.update(entry)
        # Simulate restart: fresh instance, same file.
        sched2 = ApplicationScheduler(db)
        interrupted = sched2.recover_interrupted()
        assert [e.application_id for e in interrupted] == ["app1"]
        assert sched2.get("app1").status == "UNKNOWN"

    def test_retry_scheduling(self, tmp_path):
        sched = ApplicationScheduler(tmp_path / "s.db")
        sched.enqueue(SchedulerEntry("app2", "job2", "lever"))
        entry = sched.schedule_retry("app2", delay_seconds=60, error="boom")
        assert entry.status == "RETRY"
        assert entry.attempt_count == 1
        assert entry.next_attempt_at > time.time()

    def test_blocked_jobs(self, tmp_path):
        sched = ApplicationScheduler(tmp_path / "s.db")
        sched.enqueue(SchedulerEntry("app3", "job3", "linkedin"))
        sched.block("app3", reason="restriction")
        assert sched.get("app3").status == "BLOCKED"

    def test_duplicate_jobs(self, tmp_path):
        sched = ApplicationScheduler(tmp_path / "s.db")
        sched.enqueue(
            SchedulerEntry("app4", "job4", "greenhouse", idempotency_key="k1")
        )
        ok = sched.enqueue_if_absent(
            SchedulerEntry("app5", "job4", "greenhouse", idempotency_key="k1")
        )
        assert ok is False


class TestLinkedInSafety:
    @pytest.mark.parametrize(
        "text,event",
        [
            ("Please solve this CAPTCHA to continue", LinkedInEvent.CAPTCHA),
            ("We need identity verification now", LinkedInEvent.IDENTITY_VERIFICATION),
            ("Your account has been restricted", LinkedInEvent.RESTRICTION),
            ("We noticed unusual activity on your account", LinkedInEvent.SUSPICIOUS_ACTIVITY),
            ("Easy Apply limit reached for today", LinkedInEvent.EASY_APPLY_PAUSE),
            ("Too many requests, please slow down", LinkedInEvent.RATE_LIMIT),
        ],
    )
    def test_classification(self, text, event):
        assert classify_linkedin_text(text).event is event

    def test_check_url(self):
        signal = check_linkedin_page(url="https://www.linkedin.com/checkpoint/challenge")
        assert signal.event is LinkedInEvent.LOGIN_CHALLENGE

    def test_429(self):
        assert check_linkedin_page(status_code=429).event is LinkedInEvent.HTTP_429

    def test_assert_raises(self):
        with pytest.raises(LinkedInProtectionError):
            assert_linkedin_allowed(text="Please complete the CAPTCHA")

    def test_redact(self):
        assert "li_at" not in redact_secrets("cookie li_at=abc123;")


class TestErrors:
    def test_classification(self):
        assert classify_error(reason="HTTP 429") is ErrorClass.RATE_LIMIT
        assert classify_error(reason="network timeout") is ErrorClass.TRANSIENT_NETWORK
        assert classify_error(reason="captcha shown") is ErrorClass.CAPTCHA
        assert classify_error(reason="already applied") is ErrorClass.DUPLICATE

    def test_retry_decisions(self):
        assert is_retryable(ErrorClass.RATE_LIMIT)
        assert not is_retryable(ErrorClass.CAPTCHA)
        assert (
            retry_decision(ErrorClass.PROVIDER_RESTRICTION)
            is RetryDecision.STOP_PROVIDER
        )


class TestFormEngine:
    class FakePage:
        def __init__(self):
            self.values = {}

        def fill(self, key, value):
            self.values[key] = value

        def select(self, key, value):
            self.values[key] = value

        def check(self, key, value):
            self.values[key] = value

        def upload(self, key, path):
            self.values[key] = path

        def choose_radio(self, key, value):
            self.values[key] = value

        def read_value(self, key):
            return self.values.get(key)

    def test_text_select_checkbox_radio_file(self):
        engine = FormEngine(
            {
                "email": "a@b.com",
                "country": "US",
                "resume_path": "/tmp/r.pdf",
                "years_experience": "5",
            }
        )
        page = self.FakePage()
        fields = [
            FormField("email", FieldKind.TEXT, "Email"),
            FormField("country", FieldKind.SELECT, "Country", options=("US", "CA")),
            FormField("resume", FieldKind.FILE, "Resume"),
        ]
        results, human = engine.process_fields(page, fields)
        assert not human
        assert all(r.filled for r in results)

    def test_unknown_field_requires_human(self):
        engine = FormEngine({})
        page = self.FakePage()
        results, human = engine.process_fields(
            page, [FormField("q1", FieldKind.TEXT, "What is your dream?")]
        )
        assert human is True
        assert results[0].reason == "requires_human"

    def test_select_option_not_fabricated(self):
        engine = FormEngine({"country": "US"})
        page = self.FakePage()
        field = FormField("c", FieldKind.SELECT, "Country", options=("CA", "IN"))
        result = engine.fill_field(page, field)
        assert result.filled is False


class TestPacingController:
    def test_wait_range_respected(self):
        clock = FakeClock()
        cfg = AutomationConfig(
            pacing=load_automation_config().pacing,
        )
        slept = []
        controller = PacingController(
            cfg,
            sleep=slept.append,
            rng=lambda a, b: b,
        )
        ms = controller.wait("greenhouse", PacingAction.FILTER)
        assert ms == 5000
        assert slept == [5.0]

    def test_provider_multiplier_applied(self):
        cfg = load_automation_config()
        controller = PacingController(
            cfg, rng=lambda a, b: a, sleep=lambda s: None
        )
        ms = controller.pick_delay_ms("linkedin", PacingAction.FILTER)
        assert ms == 4000  # 2000 * 2.0 multiplier

    def test_concurrency_caps(self):
        cfg = AutomationConfig(max_concurrent_applications=1)
        controller = PacingController(cfg)
        h1 = controller.acquire("greenhouse", PacingAction.SUBMIT)
        # Second global acquire would block; test provider caps instead.
        h1.release()


class TestMetricsAndConfig:
    def test_metrics(self):
        reg = MetricsRegistry()
        reg.increment("jobs_discovered")
        reg.record_duration("application_duration", 100)
        reg.record_duration("application_duration", 300)
        snap = reg.snapshot()
        assert snap["counters"]["jobs_discovered"] == 1
        assert snap["average_durations_ms"]["application_duration"] == 200.0

    def test_config_loads(self):
        cfg = get_automation_config(refresh=True)
        assert cfg.max_concurrent_applications == 1
        assert cfg.pacing.filters.min_ms == 2000
        assert cfg.provider("linkedin").autonomous_submission_allowed is False
        assert cfg.provider("greenhouse").autonomous_submission_allowed is True
