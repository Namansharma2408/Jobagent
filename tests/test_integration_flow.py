"""Integration tests around main.run_board with a temporarily
registered fake board, plus registry-shape checks via main import."""

import pytest

import apps.jobboards.boards.glassdoor  # noqa: F401
import apps.jobboards.boards.indeed  # noqa: F401
import apps.jobboards.boards.linkedin_board  # noqa: F401
import apps.jobboards.boards.wellfound  # noqa: F401

import main

from apps.jobboards.boards.base import (
    BOARD_REGISTRY,
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)

from apps.applications.sqlite_logger import AppliedJobsLogger

from fakes import FakeContext


SEARCH_CONFIG = {
    "keywords": ["python"],
    "location": "Berlin",
    "job_types": ["Full-time"],
    "min_salary": 0,
    "max_pages_per_keyword": 1,
    "remote_only": False,
}


class FakeBoard(JobBoard):
    name = "fake_integration"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.jobs = [
            _job(f"j{i}") for i in range(1, 5)
        ]
        self.applied_ids: list[str] = []
        self.login_calls = 0
        self.stopped = False

    def login(self):
        self.login_calls += 1
        return None

    def stream_jobs(self, keywords=None, location=None, job_types=None,
                    min_salary=0, max_pages_per_keyword=3,
                    experience_levels=None, date_posted=None,
                    workplace_types=None, industries=None,
                    easy_apply_only=False):
        yield from self.jobs

    def apply_to_job(self, job):
        self.applied_ids.append(job.job_id)
        return ApplyResult(
            status="applied",
            note="ok",
            application_url=job.url,
        )

    def stop(self):
        self.stopped = True


def _job(job_id):
    from apps.jobboards.search import JobCard

    return JobCard(
        job_id=job_id,
        title=f"Role {job_id}",
        company="Acme",
        url=f"https://example.com/jobs/{job_id}",
    )


@pytest.fixture()
def fake_board_registered():
    token = register_board(FakeBoard)
    yield token
    BOARD_REGISTRY.pop(FakeBoard.name, None)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    monkeypatch.setattr(main.random, "uniform", lambda a, b: 0)


def make_logger(tmp_path):
    return AppliedJobsLogger(tmp_path / "test_jobagent.db")


def get_logged_jobs(logger):
    """Get all logged jobs from SQLite logger."""
    return logger.sqlite_logger.get_all_jobs()


class TestMainImport:
    def test_main_imports_and_registry_exact(self):
        assert set(BOARD_REGISTRY) == {
            "linkedin",
            "glassdoor",
            "indeed",
            "wellfound",
            "ats",
            "naukri",
        }

    def test_get_board_returns_registered_classes(self):
        for name in ("linkedin", "glassdoor", "indeed", "wellfound"):
            cls = main.get_board(name)
            assert cls.name == name


class TestRunBoard:
    def test_records_application_type_and_respects_limit(
        self, tmp_path, fake_board_registered
    ):
        logger = make_logger(tmp_path)
        ctx = BoardContext(context=FakeContext(), profile={})

        applied = main.run_board(
            board_name="fake_integration",
            ctx=ctx,
            search_config=SEARCH_CONFIG,
            logger=logger,
            max_applications=2,
        )

        assert applied == 2
        rows = get_logged_jobs(logger)
        assert len(rows) == 2
        for row in rows:
            assert row["application_type"] == "fake_integration"
            assert row["status"] == "applied"
            assert row["application_url"].startswith(
                "https://example.com/jobs/"
            )
        assert {r["job_id"] for r in rows} == {"j1", "j2"}

    def test_already_processed_jobs_are_skipped(
        self, tmp_path, fake_board_registered
    ):
        logger = make_logger(tmp_path)
        logger.record("j1", "Role j1", "Acme", "applied",
                      application_type="fake_integration")

        ctx = BoardContext(context=FakeContext(), profile={})

        seen_applies: list[str] = []

        def patched_apply(self, job):
            seen_applies.append(job.job_id)
            return ApplyResult("applied", "ok", job.url)

        original = FakeBoard.apply_to_job
        FakeBoard.apply_to_job = patched_apply
        try:
            applied = main.run_board(
                board_name="fake_integration",
                ctx=ctx,
                search_config=SEARCH_CONFIG,
                logger=logger,
                max_applications=5,
            )
        finally:
            FakeBoard.apply_to_job = original

        assert applied == 3
        # j1 was pre-seeded as already processed -> skipped
        assert seen_applies == ["j2", "j3", "j4"]

    def test_keyboard_interrupt_propagates(
        self, tmp_path, fake_board_registered, monkeypatch
    ):
        logger = make_logger(tmp_path)
        ctx = BoardContext(context=FakeContext(), profile={})

        def exploding_apply(self, job):
            raise KeyboardInterrupt()

        monkeypatch.setattr(FakeBoard, "apply_to_job", exploding_apply)
        try:
            with pytest.raises(KeyboardInterrupt):
                main.run_board(
                    board_name="fake_integration",
                    ctx=ctx,
                    search_config=SEARCH_CONFIG,
                    logger=logger,
                    max_applications=3,
                )
        finally:
            monkeypatch.undo()

        # The in-flight job is persisted as unknown so a restart cannot
        # submit it again without confirming whether submit already happened.
        rows = get_logged_jobs(logger)
        assert len(rows) == 1
        assert rows[0]["status"] == "unknown"
        assert "interrupted" in rows[0]["note"]

    def test_board_stop_called_in_finally(
        self, tmp_path, fake_board_registered, monkeypatch
    ):
        logger = make_logger(tmp_path)
        ctx = BoardContext(context=FakeContext(), profile={})

        instances: list[FakeBoard] = []
        original_init = FakeBoard.__init__

        def tracking_init(self, ctx):
            original_init(self, ctx)
            instances.append(self)

        monkeypatch.setattr(FakeBoard, "__init__", tracking_init)
        try:
            main.run_board(
                board_name="fake_integration",
                ctx=ctx,
                search_config=SEARCH_CONFIG,
                logger=logger,
                max_applications=1,
            )
        finally:
            monkeypatch.undo()

        assert len(instances) == 1
        assert instances[0].stopped is True
        assert instances[0].login_calls == 1

    def test_agent_error_recorded_as_failed(
        self, tmp_path, fake_board_registered, monkeypatch
    ):
        logger = make_logger(tmp_path)
        ctx = BoardContext(context=FakeContext(), profile={})

        def broken_apply(self, job):
            raise ValueError("boom")

        monkeypatch.setattr(FakeBoard, "apply_to_job", broken_apply)
        try:
            applied = main.run_board(
                board_name="fake_integration",
                ctx=ctx,
                search_config=SEARCH_CONFIG,
                logger=logger,
                max_applications=3,
            )
        finally:
            monkeypatch.undo()

        assert applied == 0
        rows = get_logged_jobs(logger)
        assert {row["job_id"] for row in rows} == {"j1", "j2", "j3"}
        assert len(rows) == 3
        for row in rows:
            assert row["status"] == "failed"
            assert "boom" in row["note"]
            assert row["application_type"] == "fake_integration"
