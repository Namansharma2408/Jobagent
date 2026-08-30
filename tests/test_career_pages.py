"""Tests for core/career_pages.py CareerPageAgent."""

import pytest

from apps.jobboards.boards.base import ApplyResult, BoardContext
from apps.jobboards.search import JobCard

from apps.jobboards.career_pages import (
    CareerPageAgent,
    _absolute_url,
    _subdomain_company,
)

from fakes import FakeContext, FakeElement, FakePage


def make_agent(tmp_path, elements=None, auto_submit=False, keywords=None,
               location=None, pages_text=None):
    pages_file = tmp_path / "career_pages.txt"
    pages_file.write_text(
        pages_text
        if pages_text is not None
        else "https://boards.greenhouse.io/acme\n",
        encoding="utf-8",
    )
    context = FakeContext(elements=elements or {})
    ctx = BoardContext(
        context=context,
        profile={"first_name": "N", "last_name": "P", "email": "n@x.com"},
        auto_submit=auto_submit,
    )
    agent = CareerPageAgent(
        ctx=ctx,
        career_pages_path=pages_file,
        keywords=keywords,
        location=location,
    )
    return agent, ctx


class TestDetectPlatform:
    def test_greenhouse_boards_subdomain(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform(
                "https://boards.greenhouse.io/acme"
            )
            == "greenhouse"
        )

    def test_greenhouse_job_boards_subdomain(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform(
                "https://job-boards.greenhouse.io/acme/jobs/123"
            )
            == "greenhouse"
        )

    def test_lever(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform("https://jobs.lever.co/acme")
            == "lever"
        )

    def test_lever_eu(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform("https://jobs.eu.lever.co/acme")
            == "lever"
        )

    def test_ashby(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform("https://jobs.ashbyhq.com/acme")
            == "ashby"
        )

    def test_workday_myworkdayjobs(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform(
                "https://acme.wd1.myworkdayjobs.com/en-US/acme"
            )
            == "workday"
        )

    def test_workday_wd_subdomain(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        assert (
            agent.detect_platform("https://wd5.myworkday.com/acme")
            == "workday"
        )

    def test_generic_fallback(self, tmp_path):
        agent, _ = make_agent(tmp_path)
        for url in (
            "https://example.com/careers",
            "https://jobs.acme.com/listing",
            "https://acme.bamboohr.com/careers",
        ):
            assert agent.detect_platform(url) == "generic"


class TestHelpers:
    def test_absolute_url_variants(self):
        base = "https://boards.greenhouse.io/acme"
        assert _absolute_url("", base) == base
        assert (
            _absolute_url("https://other.com/x", base)
            == "https://other.com/x"
        )
        assert (
            _absolute_url("/jobs/1", base)
            == "https://boards.greenhouse.io/jobs/1"
        )
        assert (
            _absolute_url("jobs/2", base)
            == "https://boards.greenhouse.io/acme/jobs/2"
        )

    def test_subdomain_company_extraction(self):
        # Path slug wins over the platform subdomain.
        assert (
            _subdomain_company(
                "https://boards.greenhouse.io/acme", r"greenhouse\.io"
            )
            == "acme"
        )
        # generic path segments are skipped
        assert (
            _subdomain_company(
                "https://acme.wd1.myworkdayjobs.com/en-US/acme",
                r"myworkdayjobs\.com",
            )
            == "acme"
        )
        # fallback: tenant subdomain when no meaningful path segment
        assert (
            _subdomain_company(
                "https://acme.workable.com/", r"workable\.com"
            )
            == "acme"
        )


class TestLoadPages:
    def test_skips_comments_and_blanks(self, tmp_path):
        text = (
            "# a comment\n"
            "\n"
            "   \n"
            "https://boards.greenhouse.io/acme\n"
            "  # indented comment\n"
            "https://jobs.lever.co/beta\n"
        )
        agent, _ = make_agent(tmp_path, pages_text=text)
        assert agent.load_pages() == [
            "https://boards.greenhouse.io/acme",
            "https://jobs.lever.co/beta",
        ]

    def test_missing_file_returns_empty(self, tmp_path):
        context = FakeContext()
        agent = CareerPageAgent(
            ctx=BoardContext(context=context, profile={}),
            career_pages_path=tmp_path / "does_not_exist.txt",
        )
        assert agent.load_pages() == []


class TestStreamJobs:
    def test_greenhouse_links_become_jobcards(self, tmp_path):
        links = [
            FakeElement(
                tag="a",
                attrs={"href": "/jobs/111"},
                text="Software Engineer",
            ),
            FakeElement(
                tag="a",
                attrs={"href": "/jobs/222"},
                text="Data Scientist",
            ),
        ]
        agent, ctx = make_agent(
            tmp_path,
            elements={
                "div.opening a[href*='/jobs/']": links
            },
        )

        jobs = list(agent.stream_jobs())

        assert len(jobs) == 2
        first = jobs[0]
        assert isinstance(first, JobCard)
        assert first.job_id == "greenhouse:acme:/jobs/111"
        assert first.title == "Software Engineer"
        assert first.company == "acme"  # from the URL path slug
        assert first.url == "https://boards.greenhouse.io/jobs/111"
        assert first.search_keyword == "career_pages"
        assert jobs[1].job_id == "greenhouse:acme:/jobs/222"

        # page navigated to the configured career page
        page = ctx.context.pages[0]
        assert page.history[0][0] == "https://boards.greenhouse.io/acme"

    def test_keyword_filter(self, tmp_path):
        links = [
            FakeElement(
                tag="a", attrs={"href": "/jobs/1"}, text="Software Engineer"
            ),
            FakeElement(
                tag="a", attrs={"href": "/jobs/2"}, text="Office Manager"
            ),
        ]
        agent, _ = make_agent(
            tmp_path,
            elements={"div.opening a[href*='/jobs/']": links},
            keywords=["engineer"],
        )

        jobs = list(agent.stream_jobs())

        assert [j.job_id for j in jobs] == ["greenhouse:acme:/jobs/1"]

    def test_dedupes_identical_job_ids(self, tmp_path):
        links = [
            FakeElement(
                tag="a", attrs={"href": "/jobs/7"}, text="Engineer"
            ),
            FakeElement(
                tag="a", attrs={"href": "/jobs/7"}, text="Engineer"
            ),
        ]
        agent, _ = make_agent(
            tmp_path,
            elements={"div.opening a[href*='/jobs/']": links},
        )

        jobs = list(agent.stream_jobs())

        assert len(jobs) == 1


class TestApplyToJob:
    def test_greenhouse_dry_run_never_clicks_submit(self, tmp_path):
        submit_btn = FakeElement(tag="input", attrs={"type": "submit"})
        form = FakeElement(
            tag="form",
            visible=True,
            children={
                "input[type='submit']": [submit_btn],
                "[name='first_name']": [],
                "[name='last_name']": [],
                "[name='email']": [],
                "[name='phone']": [],
                "input[type='text'], input:not([type]), textarea": [],
                "textarea[name='cover_letter_text'], "
                "textarea#cover_letter_text": [],
                "input#resume_or_cv": [],
                "input[type='file']": [],
                "button:has-text('Submit'), button:has-text('Send'), "
                "input[type='submit']": [submit_btn],
            },
        )
        agent, _ = make_agent(
            tmp_path,
            elements={"form#application_form": [form]},
            auto_submit=False,
        )

        job = JobCard(
            job_id="greenhouse:boards:/jobs/1",
            title="Engineer",
            company="acme",
            url="https://boards.greenhouse.io/acme/jobs/1",
        )

        result = agent.apply_to_job(job)

        assert result.status == "dry_run"
        assert result.note == "would submit"
        assert result.application_url == job.url
        assert submit_btn.clicks == 0

    def test_no_form_on_page_fails(self, tmp_path):
        agent, _ = make_agent(tmp_path, elements={}, auto_submit=False)

        job = JobCard(
            job_id="greenhouse:boards:/jobs/2",
            title="Engineer",
            company="acme",
            url="https://boards.greenhouse.io/acme/jobs/2",
        )

        result = agent.apply_to_job(job)

        assert result.status == "failed"
        assert result.note == "no application form"

    def test_auto_submit_clicks_submit_and_reports_no_confirmation(
        self, tmp_path
    ):
        submit_btn = FakeElement(tag="input", attrs={"type": "submit"})
        form = FakeElement(
            tag="form",
            visible=True,
            children={
                "input[type='submit']": [submit_btn],
                "input[type='text'], input:not([type]), textarea": [],
                "input#resume_or_cv": [],
                "input[type='file']": [],
                "button:has-text('Submit'), button:has-text('Send'), "
                "input[type='submit']": [submit_btn],
            },
        )
        agent, ctx = make_agent(
            tmp_path,
            elements={
                "form#application_form": [form],
                "body": [FakeElement(tag="body", text="nothing here")],
            },
            auto_submit=True,
        )

        job = JobCard(
            job_id="greenhouse:boards:/jobs/3",
            title="Engineer",
            company="acme",
            url="https://boards.greenhouse.io/acme/jobs/3",
        )

        result = agent.apply_to_job(job)

        assert submit_btn.clicks == 1
        # fake page has no confirmation markers
        assert result.status == "failed"
        assert result.note == "no confirmation"


class TestRun:
    def test_run_respects_max_applications(self, tmp_path, monkeypatch):
        links = [
            FakeElement(
                tag="a",
                attrs={"href": f"/jobs/{i}"},
                text=f"Role {i}",
            )
            for i in range(1, 4)
        ]
        agent, _ = make_agent(
            tmp_path,
            elements={"div.opening a[href*='/jobs/']": links},
        )

        calls: list[str] = []

        def fake_apply(job):
            calls.append(job.job_id)
            return ApplyResult(
                "applied", note="ok", application_url=job.url
            )

        monkeypatch.setattr(agent, "apply_to_job", fake_apply)

        summary = agent.run(max_applications=2)

        assert summary["applied"] == 2
        assert summary["processed"] == 2
        assert calls == [
            "greenhouse:acme:/jobs/1",
            "greenhouse:acme:/jobs/2",
        ]
        assert len(summary["results"]) == 2
        assert summary["results"][0]["status"] == "applied"

    def test_run_counts_dry_runs_as_not_applied(self, tmp_path):
        links = [
            FakeElement(
                tag="a", attrs={"href": "/jobs/1"}, text="Role 1"
            ),
        ]
        agent, _ = make_agent(
            tmp_path,
            elements={"div.opening a[href*='/jobs/']": links},
            auto_submit=False,
        )

        summary = agent.run(max_applications=5)

        assert summary["processed"] == 1
        assert summary["applied"] == 0
        assert summary["results"][0]["status"] == "dry_run"
