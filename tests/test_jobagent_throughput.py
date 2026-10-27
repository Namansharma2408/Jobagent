from __future__ import annotations

import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from apps.applications.sqlite_logger import AppliedJobsLogger, SQLiteAppliedJobsLogger
from apps.jobboards.boards.base import ApplyResult, BoardContext
from apps.configs.services import ConfigurationError, validate_search_config
from apps.jobboards.rate_limit import SourceRateLimiter, SourceRateLimited
from apps.jobboards.remote_filter import (
    authorized_work_countries,
    extract_remote_region,
    remote_region_is_eligible,
)
from apps.jobboards.search import (
    JobCard,
    KeywordScheduler,
    _goto_search,
    stream_jobs,
)
from fakes import FakePage


def test_location_configuration_normalizes_and_deduplicates():
    config = {
        "keywords": ["Software Engineer"],
        "location": "India",
        "locations": ["Remote", " India ", "Remote"],
        "job_types": [],
        "max_search_combinations_per_run": 3,
    }

    validate_search_config(config)

    assert config["locations"] == ["Remote", "India"]
    assert config["location"] == "India"


def test_location_configuration_rejects_non_string_values():
    with pytest.raises(ConfigurationError, match="locations"):
        validate_search_config(
            {
                "keywords": ["Engineer"],
                "location": "India",
                "locations": ["India", None],
                "job_types": [],
            }
        )


def test_search_stream_visits_role_location_combinations(monkeypatch):
    visited = []

    def failed_navigation(_page, url, **_kwargs):
        visited.append(url)
        return False

    monkeypatch.setattr(
        "apps.jobboards.search._goto_search",
        failed_navigation,
    )
    jobs = list(
        stream_jobs(
            page=FakePage(),
            keywords=["Software Engineer"],
            location="India",
            locations=["India", "Remote"],
            job_types=[],
            min_salary=0,
            max_pages_per_keyword=1,
            max_search_combinations_per_run=2,
            keyword_scheduler=KeywordScheduler(),
        )
    )

    assert jobs == []
    assert {
        parse_qs(urlsplit(url).query)["location"][0]
        for url in visited
    } == {"India", "Remote"}


def test_legacy_board_stream_visits_pairs_within_combination_budget():
    import main as main_module

    class LegacyBoard:
        def __init__(self):
            self.calls = []

        def stream_jobs(self, keywords, location, **_kwargs):
            self.calls.append((keywords[0], location))
            return iter(())

    board = LegacyBoard()
    jobs = list(
        main_module._stream_board_jobs(
            board,
            {
                "keywords": ["Engineer", "Analyst"],
                "locations": ["India", "Remote"],
                "max_search_combinations_per_run": 3,
            },
            "indeed",
        )
    )

    assert jobs == []
    assert board.calls == [
        ("Engineer", "India"),
        ("Engineer", "Remote"),
        ("Analyst", "India"),
    ]


def test_remote_region_is_explicit_and_checked_against_work_authorization():
    profile = {
        "application_preferences": {
            "work_authorization_country": "India",
        },
        "legal": {"work_authorized_in_india": True},
    }
    countries = authorized_work_countries(profile)

    assert countries == {"india"}
    assert extract_remote_region("Remote Engineer", "Remote - India") == (
        True,
        "India",
    )
    assert extract_remote_region("Remote Engineer", "Remote - US") == (
        True,
        "United States",
    )
    assert extract_remote_region("Remote Engineer", "Remote") == (
        True,
        "unspecified",
    )
    assert remote_region_is_eligible("India", countries)
    assert remote_region_is_eligible("APAC", countries)
    assert not remote_region_is_eligible("United States", countries)
    assert not remote_region_is_eligible("unspecified", countries)
    assert remote_region_is_eligible("Worldwide", set())
    revoked = {
        "application_preferences": {
            "work_authorization_country": "India",
        },
        "legal": {"work_authorized_in_india": False},
    }
    assert authorized_work_countries(revoked) == set()


def test_queue_claim_is_persistent_and_deduplicates_url(tmp_path):
    db_path = tmp_path / "jobs.sqlite3"
    logger = SQLiteAppliedJobsLogger(db_path)
    assert logger.claim(
        job_id="board-1",
        title="Software Engineer",
        company="Acme",
        application_type="test",
        application_url="https://jobs.example/role/1?utm_source=board",
        location="Remote - India",
        remote=True,
        remote_region="India",
    )
    logger.mark_processing("board-1")

    reopened = SQLiteAppliedJobsLogger(db_path)
    assert reopened.already_processed("board-1", only_unseen=True)
    assert not reopened.claim(
        job_id="other-board-9",
        title="Different title",
        company="Different company",
        application_type="test",
        application_url="https://jobs.example/role/1",
        location="United States",
    )

    reopened.record(
        job_id="board-1",
        title="Software Engineer",
        company="Acme",
        status="applied",
        application_type="test",
        application_url="https://jobs.example/role/1/apply",
        location="Remote - India",
        remote=True,
        remote_region="India",
    )
    row = reopened.get_all_jobs()[0]
    assert row["status"] == "applied"
    assert row["remote"] == 1
    assert row["remote_region"] == "India"


def test_rate_limiter_persists_retry_after_and_is_source_scoped(tmp_path):
    db_path = tmp_path / "jobs.sqlite3"
    linkedin = SourceRateLimiter("linkedin.com", db_path)
    linkedin.before_request()
    linkedin.record_response(429, "20")

    state = linkedin.stats()
    assert state["requests"] == 1
    assert state["429_count"] == 1
    assert state["backoff_until"] - time.time() >= 19
    with pytest.raises(SourceRateLimited):
        linkedin.ensure_available()

    indeed = SourceRateLimiter("indeed.com", db_path)
    indeed.before_request()
    assert indeed.stats()["requests"] == 1
    assert indeed.stats()["429_count"] == 0


def test_pause_source_backs_off_a_refusal_that_is_not_a_429(tmp_path):
    """A challenge / block page is not a 429, so it needs its own path.

    Without ``pause_source`` the limiter never backs off: the site
    refuses with HTTP 200/403, ``record_response`` treats that as a
    normal response, and the next run repeats the refusal immediately.
    """
    db_path = tmp_path / "jobs.sqlite3"
    limiter = SourceRateLimiter("indeed", db_path)

    limiter.before_request()
    limiter.record_response(200, None)  # a challenge page is served as 200
    assert limiter.stats()["backoff_until"] is None

    limiter.pause_source(1800)

    state = limiter.stats()
    assert state["backoff_until"] - time.time() >= 1799
    assert state["pause_reason"] == SourceRateLimiter.REASON_REFUSED
    with pytest.raises(SourceRateLimited) as excinfo:
        limiter.ensure_available()
    assert "challenge" in str(excinfo.value).lower()


def test_pause_source_survives_into_the_next_run(tmp_path):
    """The cooldown is persisted, so the next invocation refuses to start."""
    db_path = tmp_path / "jobs.sqlite3"
    SourceRateLimiter("indeed", db_path).pause_source(1800)

    next_run = SourceRateLimiter("indeed", db_path)
    with pytest.raises(SourceRateLimited):
        next_run.ensure_available()
    with pytest.raises(SourceRateLimited):
        next_run.before_request()


def test_a_successful_response_does_not_clear_a_running_cooldown(tmp_path):
    """The pause must survive the response that follows it."""
    db_path = tmp_path / "jobs.sqlite3"
    limiter = SourceRateLimiter("indeed", db_path)

    limiter.pause_source(1800)
    limiter.record_response(200, None)

    assert limiter.stats()["backoff_until"] is not None
    with pytest.raises(SourceRateLimited):
        limiter.ensure_available()


def test_pause_source_is_source_scoped(tmp_path):
    db_path = tmp_path / "jobs.sqlite3"
    SourceRateLimiter("indeed", db_path).pause_source(1800)

    other = SourceRateLimiter("linkedin", db_path)
    other.before_request()
    assert other.stats()["backoff_until"] is None


def test_search_429_honors_retry_after_and_does_not_retry(tmp_path):
    class RateLimitedPage(FakePage):
        def goto(self, url, wait_until="load", timeout=None):
            super().goto(url, wait_until=wait_until, timeout=timeout)
            return SimpleNamespace(
                status=429,
                headers={"Retry-After": "30"},
            )

    page = RateLimitedPage()
    limiter = SourceRateLimiter("linkedin.com", tmp_path / "jobs.sqlite3")
    with pytest.raises(SourceRateLimited):
        _goto_search(page, "https://www.linkedin.com/jobs/search/", rate_limiter=limiter)
    with pytest.raises(SourceRateLimited):
        _goto_search(page, "https://www.linkedin.com/jobs/search/", rate_limiter=limiter)

    assert len(page.history) == 1
    assert limiter.stats()["429_count"] == 1
    assert limiter.stats()["backoff_until"] - time.time() >= 29


def test_realistic_local_batch_records_results_and_prevents_replay(
    tmp_path,
    monkeypatch,
    capsys,
):
    import main as main_module

    statuses = (
        ["applied"] * 5
        + ["skipped"] * 4
        + ["failed"] * 3
        + ["confirmation_wait"] * 2
        + ["unknown"]
    )
    jobs = [
        JobCard(
            job_id=f"job-{index}",
            title=f"Software Engineer {index}",
            company=f"Company {index}",
            url=f"https://jobs.example/role/{index}",
            location="India",
        )
        for index in range(len(statuses))
    ]

    class FakeBoard:
        def __init__(self, _ctx):
            self.page = None
            self._result_index = 0

        def login(self):
            return None

        def stream_jobs(self, **_kwargs):
            yield from jobs

        def apply_to_job(self, _job):
            status = statuses[self._result_index]
            self._result_index += 1
            return ApplyResult(status, "mocked local batch")

        def stop(self):
            pass

    class NoOpQueue:
        def mark_queued(self):
            pass

        def mark_started(self):
            pass

        def record_result(self, _status):
            pass

    from apps.jobboards.search import KeywordScheduler

    scheduler = KeywordScheduler()
    monkeypatch.setattr(KeywordScheduler, "load", classmethod(lambda cls: scheduler))
    monkeypatch.setattr(scheduler, "save", lambda: None)
    monkeypatch.setattr(main_module, "get_board", lambda _name: FakeBoard)
    monkeypatch.setattr(main_module, "get_queue_health_tracker", NoOpQueue)
    monkeypatch.setattr(main_module, "record_keyword_result", lambda *_a, **_kw: None)

    search_config = {
        "keywords": ["Software Engineer"],
        "location": "India",
        "locations": ["India"],
        "job_types": [],
        "remote_only": False,
        "skip_processed_jobs": True,
        "only_unseen_jobs": True,
        "inter_job_delay_s": [0, 0],
        "max_search_combinations_per_run": 1,
    }
    logger = AppliedJobsLogger(tmp_path / "batch.sqlite3")
    ctx = BoardContext(context=object(), profile={}, search_config=search_config)

    attempted, confirmed, discovered, result_counts = main_module.run_board(
        board_name="mock",
        ctx=ctx,
        search_config=search_config,
        logger=logger,
        target_confirmed=0,
        max_attempts=15,
    )

    assert (attempted, confirmed, discovered) == (15, 5, 15)
    assert result_counts == {
        "applied": 5,
        "skipped": 4,
        "failed": 3,
        "confirmation_wait": 2,
        "unknown": 1,
    }
    assert logger.stats() == result_counts
    run_log = capsys.readouterr().out
    assert "avg_application_time=" in run_log
    assert "verified_submissions_per_hour=" in run_log
    assert "429=0" in run_log

    attempted_again, confirmed_again, discovered_again, replay_counts = (
        main_module.run_board(
            board_name="mock",
            ctx=ctx,
            search_config=search_config,
            logger=logger,
            target_confirmed=0,
            max_attempts=15,
        )
    )
    assert (attempted_again, confirmed_again, discovered_again) == (0, 0, 15)
    assert replay_counts == {}


def test_application_exception_consumes_attempt_budget(tmp_path, monkeypatch):
    import main as main_module

    class FakeBoard:
        def __init__(self, _ctx):
            self.page = None
            self.attempted_ids = []

        def login(self):
            return None

        def stream_jobs(self, **_kwargs):
            for index in range(2):
                yield JobCard(
                    job_id=f"broken-{index}",
                    title=f"Software Engineer {index}",
                    company=f"Company {index}",
                    url=f"https://jobs.example/broken/{index}",
                    location="India",
                )

        def apply_to_job(self, job):
            self.attempted_ids.append(job.job_id)
            raise RuntimeError("mock form failure")

        def stop(self):
            pass

    class NoOpQueue:
        def mark_queued(self):
            pass

        def mark_started(self):
            pass

        def record_result(self, _status):
            pass

    scheduler = KeywordScheduler()
    monkeypatch.setattr(KeywordScheduler, "load", classmethod(lambda cls: scheduler))
    monkeypatch.setattr(scheduler, "save", lambda: None)
    monkeypatch.setattr(main_module, "get_board", lambda _name: FakeBoard)
    monkeypatch.setattr(main_module, "get_queue_health_tracker", NoOpQueue)
    monkeypatch.setattr(main_module, "record_keyword_result", lambda *_a, **_kw: None)

    search_config = {
        "keywords": ["Software Engineer"],
        "location": "India",
        "locations": ["India"],
        "remote_only": False,
        "only_unseen_jobs": True,
        "inter_job_delay_s": [0, 0],
        "max_search_combinations_per_run": 1,
    }
    logger = AppliedJobsLogger(tmp_path / "attempt-budget.sqlite3")
    ctx = BoardContext(context=object(), profile={}, search_config=search_config)

    attempted, confirmed, discovered, result_counts = main_module.run_board(
        board_name="mock",
        ctx=ctx,
        search_config=search_config,
        logger=logger,
        target_confirmed=0,
        max_attempts=1,
    )

    assert (attempted, confirmed, discovered) == (1, 0, 2)
    assert result_counts == {"failed": 1}
    assert logger.stats() == {"failed": 1}
