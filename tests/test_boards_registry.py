"""Tests for core/boards/base.py: registry, context, results, stop()."""

import pytest

from apps.jobboards.boards.base import (
    BOARD_REGISTRY,
    ApplyResult,
    BoardContext,
    JobBoard,
    get_board,
    register_board,
)

from fakes import FakePage


def _import_all_boards():
    import apps.jobboards.boards.linkedin_board  # noqa: F401
    import apps.jobboards.boards.glassdoor  # noqa: F401
    import apps.jobboards.boards.indeed  # noqa: F401
    import apps.jobboards.boards.wellfound  # noqa: F401


class TestRegistry:
    def test_all_four_boards_registered(self):
        _import_all_boards()
        assert {
            "linkedin",
            "glassdoor",
            "indeed",
            "wellfound",
        } <= set(BOARD_REGISTRY)

    def test_board_names_map_to_correct_classes(self):
        _import_all_boards()
        from apps.jobboards.boards.glassdoor import GlassdoorBoard
        from apps.jobboards.boards.indeed import IndeedBoard
        from apps.jobboards.boards.linkedin_board import LinkedInBoard
        from apps.jobboards.boards.wellfound import WellfoundBoard

        assert get_board("linkedin") is LinkedInBoard
        assert get_board("glassdoor") is GlassdoorBoard
        assert get_board("indeed") is IndeedBoard
        assert get_board("wellfound") is WellfoundBoard

    def test_get_board_unknown_raises_keyerror(self):
        with pytest.raises(KeyError) as excinfo:
            get_board("monster")
        assert "monster" in str(excinfo.value)
        assert "Available" in str(excinfo.value)

    def test_register_board_returns_class_and_registers(self):
        class DummyBoard(JobBoard):
            name = "dummy_registry_test"

            def login(self):
                return None

            def stream_jobs(self, *a, **kw):
                yield from ()

            def apply_to_job(self, job):
                return ApplyResult("skipped")

        returned = register_board(DummyBoard)
        try:
            assert returned is DummyBoard
            assert BOARD_REGISTRY["dummy_registry_test"] is DummyBoard
        finally:
            BOARD_REGISTRY.pop("dummy_registry_test", None)

        assert "dummy_registry_test" not in BOARD_REGISTRY

    def test_register_board_overwrites_same_name(self):
        class BoardA(JobBoard):
            name = "dup_board_test"

            def login(self):
                return None

            def stream_jobs(self, *a, **kw):
                yield from ()

            def apply_to_job(self, job):
                return ApplyResult("skipped")

        class BoardB(BoardA):
            pass

        try:
            register_board(BoardA)
            register_board(BoardB)
            assert BOARD_REGISTRY["dup_board_test"] is BoardB
        finally:
            BOARD_REGISTRY.pop("dup_board_test", None)


class TestBoardContextDefaults:
    def test_defaults(self):
        ctx = BoardContext(context=object(), profile={})
        assert ctx.headless is False
        assert ctx.auto_submit is False
        assert ctx.max_agent_steps == 15
        assert ctx.profile == {}

    def test_explicit_values_stick(self):
        ctx = BoardContext(
            context=object(),
            profile={"name": "N"},
            headless=True,
            auto_submit=True,
            max_agent_steps=5,
        )
        assert ctx.headless is True
        assert ctx.auto_submit is True
        assert ctx.max_agent_steps == 5
        assert ctx.profile["name"] == "N"


class TestApplyResult:
    def test_defaults(self):
        result = ApplyResult("applied")
        assert result.status == "applied"
        assert result.note == ""
        assert result.application_url == ""

    def test_full_construction(self):
        result = ApplyResult(
            status="dry_run",
            note="would submit",
            application_url="https://x/jobs/1",
        )
        assert result.status == "dry_run"
        assert result.note == "would submit"
        assert result.application_url == "https://x/jobs/1"


class TestJobBoardStop:
    def test_stop_closes_page_and_clears_it(self):
        class Dummy(JobBoard):
            name = "dummy"

            def login(self):
                return None

            def stream_jobs(self, *a, **kw):
                yield from ()

            def apply_to_job(self, job):
                return ApplyResult("skipped")

        board = Dummy(BoardContext(context=object(), profile={}))
        page = FakePage()
        board.page = page

        board.stop()

        assert page.closed is True
        assert board.page is None

    def test_stop_swallows_close_exception(self):
        class ExplodingPage(FakePage):
            def close(self):
                raise RuntimeError("browser gone")

        class Dummy(JobBoard):
            name = "dummy"

            def login(self):
                return None

            def stream_jobs(self, *a, **kw):
                yield from ()

            def apply_to_job(self, job):
                return ApplyResult("skipped")

        board = Dummy(BoardContext(context=object(), profile={}))
        board.page = ExplodingPage()

        # Must not raise.
        board.stop()
        assert board.page is None

    def test_stop_with_no_page_is_noop(self):
        class Dummy(JobBoard):
            name = "dummy"

            def login(self):
                return None

            def stream_jobs(self, *a, **kw):
                yield from ()

            def apply_to_job(self, job):
                return ApplyResult("skipped")

        board = Dummy(BoardContext(context=object(), profile={}))
        board.stop()
        assert board.page is None


class TestLinkedInBoardUnit:
    def _make_board(self, page, auto_submit=False):
        from apps.jobboards.boards.base import BoardContext as Ctx

        import apps.jobboards.boards.linkedin_board as mod

        ctx = Ctx(
            context=None,
            profile={"name": "Test User"},
            auto_submit=auto_submit,
        )
        board = mod.LinkedInBoard(ctx)
        board.page = page
        return board, mod

    def test_stream_jobs_delegates_to_core_search(self, monkeypatch):
        from apps.jobboards.search import JobCard

        page = FakePage()
        board, mod = self._make_board(page)

        captured = {}
        sentinel = JobCard(
            job_id="li1",
            title="Py Dev",
            company="Acme",
            url="https://linkedin.com/jobs/view/li1",
        )

        def fake_stream_jobs(**kwargs):
            captured.update(kwargs)
            yield sentinel

        monkeypatch.setattr(mod, "stream_jobs", fake_stream_jobs)

        jobs = list(
            board.stream_jobs(
                keywords=["python"],
                location="Berlin",
                job_types=["Full-time"],
                min_salary=100,
                max_pages_per_keyword=2,
            )
        )

        assert jobs == [sentinel]
        assert captured["page"] is page
        assert captured["keywords"] == ["python"]
        assert captured["location"] == "Berlin"
        assert captured["job_types"] == ["Full-time"]
        assert captured["min_salary"] == 100
        assert captured["easy_apply_only"] is False
        assert captured["max_pages_per_keyword"] == 2

    def test_apply_to_job_uses_agent_and_maps_result(self, monkeypatch):
        from types import SimpleNamespace

        page = FakePage(url="https://linkedin.com/jobs/view/42")
        board, mod = self._make_board(page, auto_submit=True)

        captured_kwargs = {}

        class FakeAgent:
            def __init__(self, **kwargs):
                captured_kwargs.update(kwargs)

            def run(self, job):
                assert job.job_id == "li42"
                return SimpleNamespace(
                    status="applied",
                    note="done",
                    application_url="https://linkedin.com/jobs/view/42",
                )

        monkeypatch.setattr(mod, "DeterministicApplicationAgent", FakeAgent)

        from apps.jobboards.search import JobCard

        job = JobCard(
            job_id="li42",
            title="Backend Dev",
            company="Acme",
            url="https://linkedin.com/jobs/view/42",
        )

        application = SimpleNamespace(
            id=42,
            company="Acme",
            role="Backend Dev",
            status="",
            save=lambda **_kwargs: None,
        )
        monkeypatch.setattr(
            board,
            "_get_or_create_application",
            lambda _job: application,
        )

        result = board.apply_to_job(job)

        assert result.status == "applied"
        assert result.note == "done"
        assert result.application_url == "https://linkedin.com/jobs/view/42"
        assert captured_kwargs["page"] is page
        assert captured_kwargs["profile"] == {"name": "Test User"}
        assert captured_kwargs["auto_submit"] is True
        assert captured_kwargs["external_applications"] is False
        assert captured_kwargs["max_steps"] == 15

    def test_external_applications_flag_from_profile(self):
        import apps.jobboards.boards.linkedin_board as mod

        ctx = mod.BoardContext(
            context=None,
            profile={"allow_external_applications": True},
        )
        board = mod.LinkedInBoard(ctx)
        assert board.external_applications is True
