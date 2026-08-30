"""Tests for glassdoor/indeed/wellfound board adapters (no network)."""

import pytest

from apps.jobboards.boards.base import BoardContext
from apps.jobboards.search import JobCard

from fakes import FakeContext, FakeElement, FakePage

import apps.jobboards.boards.glassdoor as glassdoor_mod
import apps.jobboards.boards.indeed as indeed_mod
import apps.jobboards.boards.wellfound as wellfound_mod


def make_ctx(auto_submit=False, profile=None, elements=None, redirects=None):
    context = FakeContext(elements=elements, redirects=redirects)
    return BoardContext(
        context=context,
        profile=profile or {},
        auto_submit=auto_submit,
        max_agent_steps=3,
    )


def job_card(url):
    return JobCard(
        job_id="j1",
        title="Test Job",
        company="Acme",
        url=url,
    )


# ============================================================
# Glassdoor
# ============================================================


class TestGlassdoorSearch:
    def test_search_url_contains_encoded_keyword_and_location(self):
        ctx = make_ctx()
        board = glassdoor_mod.GlassdoorBoard(ctx)
        page = FakePage()
        board.page = page

        jobs = list(
            board.stream_jobs(
                keywords=["python dev"],
                location="New York",
                max_pages_per_keyword=1,
            )
        )

        assert jobs == []
        assert len(page.history) == 1
        url = page.history[0][0]
        assert url.startswith(glassdoor_mod.SEARCH_BASE + "?")
        assert "sc.keyword=python%20dev" in url
        assert "locT=New%20York" in url

    def test_stream_jobs_parses_cards(self):
        card = FakeElement(
            tag="li",
            attrs={"data-id": "gd1"},
            text="Acme $120K - $150K a year",
            children={
                "a[data-test='job-link']": [
                    FakeElement(
                        tag="a",
                        attrs={
                            "href": "/job-listing/gd1?src=1"
                        },
                        text="Senior  Python   Dev ",
                    )
                ],
                "div[data-test='employer-name']": [
                    FakeElement(tag="div", text="Acme")
                ],
            },
        )
        ctx = make_ctx(
            elements={
                "li[data-test='occupationOption']": [card]
            }
        )
        board = glassdoor_mod.GlassdoorBoard(ctx)

        jobs = list(
            board.stream_jobs(
                keywords=["python"],
                location="NYC",
                max_pages_per_keyword=1,
            )
        )

        assert len(jobs) == 1
        job = jobs[0]
        assert job.job_id == "gd1"
        assert job.title == "Senior Python Dev"
        assert job.company == "Acme"
        # relative href must be absolutized
        assert job.url == (
            "https://www.glassdoor.com/job-listing/gd1?src=1"
        )
        assert job.search_keyword == "python"

    def test_stream_jobs_dedupes_duplicates(self):
        def make_card(job_id):
            return FakeElement(
                tag="li",
                attrs={"data-id": job_id},
                children={
                    "a[data-test='job-link']": [
                        FakeElement(
                            tag="a",
                            attrs={"href": f"/job-listing/{job_id}"},
                            text=f"Job {job_id}",
                        )
                    ]
                },
            )

        cards = [make_card("dup1"), make_card("dup1"), make_card("dup2")]
        ctx = make_ctx(
            elements={
                "li[data-test='occupationOption']": cards
            }
        )
        board = glassdoor_mod.GlassdoorBoard(ctx)

        jobs = list(
            board.stream_jobs(
                keywords=["x"],
                location="y",
                max_pages_per_keyword=2,
            )
        )

        ids = [j.job_id for j in jobs]
        assert ids.count("dup1") == 1
        assert ids.count("dup2") == 1


class TestGlassdoorApply:
    def test_dry_run_when_submit_found_and_no_click(self):
        apply_btn = FakeElement(tag="button", text="Apply Now")
        submit_btn = FakeElement(tag="button", text="Submit Application")
        body = FakeElement(
            tag="body", text="Job description with no success markers."
        )
        ctx = make_ctx(
            auto_submit=False,
            elements={
                "button[data-test='applyButton']": [apply_btn],
                "body": [body],
                "button, a[role='button'], input[type='submit']": [
                    submit_btn
                ],
            },
        )
        board = glassdoor_mod.GlassdoorBoard(ctx)

        result = board.apply_to_job(job_card("https://gd/job/1"))

        assert result.status == "dry_run"
        assert result.note == "would submit"
        assert apply_btn.clicks == 1
        # final submit must never be clicked in dry run
        assert submit_btn.clicks == 0

    def test_failed_when_goto_raises(self):
        ctx = make_ctx()
        board = glassdoor_mod.GlassdoorBoard(ctx)
        page = FakePage(fail_goto=True)
        ctx.context.pages.append(page)

        result = board.apply_to_job(job_card("https://gd/job/2"))

        assert result.status == "failed"
        assert "Could not open job" in result.note

    def test_skipped_when_page_empty(self):
        ctx = make_ctx()
        board = glassdoor_mod.GlassdoorBoard(ctx)
        ctx.context.pages.append(FakePage())

        result = board.apply_to_job(job_card("https://gd/job/3"))

        # module reports "skipped" (not "failed") when no apply control exists
        assert result.status == "skipped"
        assert "No apply control" in result.note


class TestGlassdoorLogin:
    def test_login_failure_raises_runtime_error(self, monkeypatch):
        monkeypatch.delenv("GLASSDOOR_EMAIL", raising=False)
        monkeypatch.delenv("GLASSDOOR_PASSWORD", raising=False)
        monkeypatch.setattr("builtins.input", lambda *a: "user@x.com")
        monkeypatch.setattr("getpass.getpass", lambda *a: "pw")

        redirects = {
            glassdoor_mod.HOME_URL: (
                "https://www.glassdoor.com/profile/login_interstitial.htm",
                False,
            )
        }
        ctx = make_ctx(redirects=redirects)
        board = glassdoor_mod.GlassdoorBoard(ctx)

        # No username field available -> login cannot proceed.
        with pytest.raises(RuntimeError, match="Glassdoor login failed"):
            board.login()

    def test_login_failure_when_stuck_on_login_page(self, monkeypatch):
        # Credentials come from the environment (resolve_credentials);
        # pinning them keeps the test hermetic.
        monkeypatch.setenv("GLASSDOOR_EMAIL", "user@x.com")
        monkeypatch.setenv("GLASSDOOR_PASSWORD", "pw")

        email_field = FakeElement(tag="input")
        pw_field = FakeElement(tag="input")
        submit_btn = FakeElement(tag="button")
        redirects = {
            glassdoor_mod.HOME_URL: (
                "https://www.glassdoor.com/user-login/never-logs-in.htm",
                False,
            )
        }
        ctx = make_ctx(
            redirects=redirects,
            elements={
                "input[name='username']": [email_field],
                "input[type='password']": [pw_field],
                "button[data-test='submit-btn']": [submit_btn],
            },
        )
        board = glassdoor_mod.GlassdoorBoard(ctx)

        with pytest.raises(RuntimeError, match="Glassdoor login failed"):
            board.login()

        # credentials were filled and the button clicked before failing
        assert email_field.fills == ["user@x.com"]
        assert pw_field.fills == ["pw"]
        assert submit_btn.clicks == 1

    def test_login_success_after_redirect_clears(self, monkeypatch):
        monkeypatch.setenv("GLASSDOOR_EMAIL", "user@x.com")
        monkeypatch.setenv("GLASSDOOR_PASSWORD", "pw")

        redirects = {
            # redirect only on the first visit; after submit-click the fake
            # navigates back to the member home (see on_click above)
            glassdoor_mod.HOME_URL: (
                "https://www.glassdoor.com/profile/login_interstitial.htm",
                True,
            )
        }
        email_field = FakeElement(tag="input")
        pw_field = FakeElement(tag="input")
        # simulate successful post-submit navigation away from the login page
        page = FakePage(redirects=redirects)
        submit_btn = FakeElement(
            tag="button",
            on_click=lambda: setattr(page, "url", glassdoor_mod.HOME_URL),
        )
        page.elements.update(
            {
                "input[name='username']": [email_field],
                "input[type='password']": [pw_field],
                "button[data-test='submit-btn']": [submit_btn],
            }
        )
        ctx = make_ctx(redirects=redirects)
        # Inject the prepared page so _ensure_page() adopts it
        # (see GlassdoorBoard._ensure_page reuse contract).
        ctx.context.pages.append(page)
        board = glassdoor_mod.GlassdoorBoard(ctx)

        returned = board.login()

        assert returned is board.page
        assert board.page.url.startswith(glassdoor_mod.HOME_URL)
        assert email_field.fills == ["user@x.com"]
        assert pw_field.fills == ["pw"]
        assert submit_btn.clicks == 1


# ============================================================
# Indeed
# ============================================================


class TestIndeedSearch:
    def test_search_url_contains_encoded_keyword_and_location(self):
        ctx = make_ctx()
        board = indeed_mod.IndeedBoard(ctx)
        page = FakePage()
        board.page = page

        list(
            board.stream_jobs(
                keywords=["data engineer"],
                location="San Francisco",
                max_pages_per_keyword=1,
            )
        )

        url = page.history[0][0]
        assert url.startswith(indeed_mod.SEARCH_BASE + "?")
        assert "q=data%20engineer" in url
        assert "l=San%20Francisco" in url

    def test_second_page_url_has_start_offset(self):
        board = indeed_mod.IndeedBoard(make_ctx())
        url = board._build_search_url("qa", "Berlin", 3)
        assert "start=20" in url
        assert "q=qa" in url
        assert "l=Berlin" in url

    def test_stream_jobs_parses_cards(self):
        link = FakeElement(
            tag="a",
            attrs={"href": "/viewjob?jk=abc123"},
            text="new Senior Data Engineer",
        )
        company = FakeElement(tag="span", text="DataCo")
        card = FakeElement(
            tag="div",
            text="$100K - $130K a year",
            children={
                indeed_mod.LINK_SELECTOR: [link],
                "span[data-testid='company-name']": [company],
            },
        )
        ctx = make_ctx(
            elements={"div.job_seen_beacon": [card]}
        )
        board = indeed_mod.IndeedBoard(ctx)

        jobs = list(
            board.stream_jobs(
                keywords=["data"],
                location="SF",
                max_pages_per_keyword=1,
            )
        )

        assert len(jobs) == 1
        job = jobs[0]
        assert job.job_id == "abc123"
        # "new" badge prefix stripped, whitespace normalized
        assert job.title == "Senior Data Engineer"
        assert job.company == "DataCo"
        assert job.url == "https://www.indeed.com/viewjob?jk=abc123"

    def test_stream_jobs_dedupes_duplicate_jk_ids(self):
        def make_card(jk):
            return FakeElement(
                tag="div",
                children={
                    indeed_mod.LINK_SELECTOR: [
                        FakeElement(
                            tag="a",
                            attrs={"href": f"/viewjob?jk={jk}"},
                            text=f"Role {jk}",
                        )
                    ]
                },
            )

        ctx = make_ctx(
            elements={
                "div.job_seen_beacon": [
                    make_card("same-jk"),
                    make_card("same-jk"),
                ]
            }
        )
        board = indeed_mod.IndeedBoard(ctx)

        jobs = list(
            board.stream_jobs(
                keywords=["x"],
                location="y",
                max_pages_per_keyword=1,
            )
        )

        assert [j.job_id for j in jobs] == ["same-jk"]


class TestIndeedApply:
    def test_dry_run_when_submit_found_and_no_click(self):
        apply_btn = FakeElement(tag="button", text="Apply Now")
        submit_btn = FakeElement(tag="button", text="Submit Application")
        body = FakeElement(tag="body", text="ordinary posting body")
        ctx = make_ctx(
            auto_submit=False,
            elements={
                "#indeedApplyButton": [apply_btn],
                "body": [body],
                "button, a[role='button'], input[type='submit']": [
                    submit_btn
                ],
            },
        )
        board = indeed_mod.IndeedBoard(ctx)

        result = board.apply_to_job(job_card("https://indeed/viewjob?jk=9"))

        assert result.status == "dry_run"
        assert result.note == "would submit"
        assert apply_btn.clicks == 1
        assert submit_btn.clicks == 0

    def test_failed_when_goto_raises(self):
        ctx = make_ctx()
        board = indeed_mod.IndeedBoard(ctx)
        board.page = FakePage(fail_goto=True)

        result = board.apply_to_job(job_card("https://indeed/x"))

        assert result.status == "failed"
        assert "Could not open job" in result.note

    def test_skipped_when_page_empty(self):
        ctx = make_ctx()
        board = indeed_mod.IndeedBoard(ctx)
        ctx.context.pages.append(FakePage())

        result = board.apply_to_job(job_card("https://indeed/y"))

        assert result.status == "skipped"
        assert "No apply control" in result.note


# ============================================================
# Wellfound
# ============================================================


class TestWellfoundSearch:
    def test_search_url_uses_slugified_role_and_encoded_location(self):
        ctx = make_ctx()
        board = wellfound_mod.WellfoundBoard(ctx)
        page = FakePage()
        board.page = page

        list(
            board.stream_jobs(
                keywords=["Backend Engineer"],
                location="New York",
                max_pages_per_keyword=1,
            )
        )

        first_url = page.history[0][0]
        assert first_url == (
            "https://wellfound.com/role/r/backend-engineer"
            "?location=New%20York"
        )

    def test_stream_jobs_parses_cards(self):
        card = FakeElement(
            tag="div",
            attrs={"href": "/jobs/wf1"},
            text="Senior Backend Engineer $150K",
            children={
                "h2": [FakeElement(tag="h2", text="Senior Backend Engineer")],
                "[data-test='StartupName']": [
                    FakeElement(tag="span", text="StartupCo")
                ],
            },
        )
        ctx = make_ctx(
            elements={
                wellfound_mod.CARD_SELECTOR: [card]
            }
        )
        board = wellfound_mod.WellfoundBoard(ctx)
        board.page = FakePage(
            elements=ctx.context.elements,
            redirects=ctx.context.redirects,
        )

        jobs = list(
            board.stream_jobs(
                keywords=["backend"],
                location="NYC",
                max_pages_per_keyword=1,
            )
        )

        assert len(jobs) == 1
        job = jobs[0]
        assert job.job_id == "wf1"
        assert job.title == "Senior Backend Engineer"
        assert job.company == "StartupCo"
        # relative href absolutized against BASE_URL
        assert job.url == "https://wellfound.com/jobs/wf1"

    def test_stream_jobs_dedupes_by_href(self):
        def make_card(href):
            return FakeElement(
                tag="a",
                attrs={"href": href},
                children={
                    "h2": [FakeElement(tag="h2", text="Same Role")]
                },
            )

        ctx = make_ctx(
            elements={
                wellfound_mod.CARD_SELECTOR: [
                    make_card("/jobs/dup"),
                    make_card("/jobs/dup?ref=2"),
                ]
            }
        )
        board = wellfound_mod.WellfoundBoard(ctx)
        board.page = FakePage(
            elements=ctx.context.elements,
            redirects=ctx.context.redirects,
        )

        jobs = list(
            board.stream_jobs(
                keywords=["x"],
                location="",
                max_pages_per_keyword=1,
            )
        )

        assert [j.job_id for j in jobs] == ["dup"]


class TestWellfoundApply:
    def test_dry_run_when_submit_visible_and_no_click(self):
        cta = FakeElement(tag="button", text="Apply")
        submit_btn = FakeElement(
            tag="button", text="Submit Application", visible=True
        )
        body = FakeElement(tag="body", text="step one of the form")
        ctx = make_ctx(
            auto_submit=False,
            elements={
                wellfound_mod.APPLY_BUTTON_SELECTOR: [cta],
                "body": [body],
                "button:has-text('Submit Application')": [submit_btn],
            },
        )
        board = wellfound_mod.WellfoundBoard(ctx)
        board.page = FakePage(
            elements=ctx.context.elements,
            redirects=ctx.context.redirects,
        )

        result = board.apply_to_job(job_card("https://wellfound.com/jobs/w1"))

        assert result.status == "dry_run"
        assert result.note == "would submit"
        assert cta.clicks == 1
        assert submit_btn.clicks == 0

    def test_failed_when_no_apply_button(self):
        ctx = make_ctx()
        board = wellfound_mod.WellfoundBoard(ctx)
        board.page = FakePage()

        result = board.apply_to_job(job_card("https://wellfound.com/jobs/w2"))

        assert result.status == "failed"
        assert result.note == "no apply button"

    def test_failed_when_no_page(self):
        board = wellfound_mod.WellfoundBoard(make_ctx())
        board.page = None

        result = board.apply_to_job(job_card("https://wellfound.com/jobs/w3"))

        assert result.status == "failed"
        assert result.note == "no page"


class TestWellfoundLogin:
    def test_login_wall_without_credentials_warns_but_does_not_raise(
        self, monkeypatch
    ):
        monkeypatch.delenv("WELLFOUND_EMAIL", raising=False)
        monkeypatch.delenv("WELLFOUND_PASSWORD", raising=False)

        modal = FakeElement(tag="div", text="Log in to continue")
        ctx = make_ctx(
            elements={
                "[data-test='login-modal'], div[role='dialog']": [modal]
            }
        )
        board = wellfound_mod.WellfoundBoard(ctx)

        page = board.login()  # must not raise

        assert page is board.page
        assert page.history[0][0] == wellfound_mod.JOBS_URL

    def test_login_wall_with_bad_form_warns_but_does_not_raise(
        self, monkeypatch
    ):
        monkeypatch.setenv("WELLFOUND_EMAIL", "a@b.com")
        monkeypatch.setenv("WELLFOUND_PASSWORD", "secret")

        modal = FakeElement(tag="div")
        ctx = make_ctx(
            elements={
                "[data-test='login-modal'], div[role='dialog']": [modal],
                # deliberately NO input fields -> fill raises internally
            }
        )
        board = wellfound_mod.WellfoundBoard(ctx)

        page = board.login()  # must not raise

        assert page is board.page

    def test_logged_out_browsing_returns_page(self):
        ctx = make_ctx()
        board = wellfound_mod.WellfoundBoard(ctx)

        page = board.login()

        assert page.history[0][0] == wellfound_mod.JOBS_URL
