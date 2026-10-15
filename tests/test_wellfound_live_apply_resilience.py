"""Resilience regression suite for the Wellfound live-apply batch.

Covers the latest live-apply batch failure modes (mocked Playwright I/O
only — no network, no real browser, no real submissions):

- disabled Apply buttons are recorded, never force-clicked;
- navigation/form Playwright errors skip the candidate with an explicit
  retry/abort policy instead of terminating the batch;
- job-identity mismatches (stale record / wrong URL / wrong role) are
  rejected before eligibility, form fill, or submission;
- thin JD extractions fail clearly and never bypass the quality gate;
- valid JDs containing boundary-like phrases ("interview process") are not
  false-rejected, while genuine page chrome still is.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from playwright.sync_api import Error as PWError
from playwright.sync_api import TimeoutError as PWTimeout

from apps.wellfound_dom.job_context import (
    build_job_context,
    check_context_quality,
    split_jd_and_company,
)


def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, Path(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


DR = _load("wellfound_live_dryrun_res", "scripts/wellfound_live_dryrun.py")
APPLY = _load("wellfound_live_apply_res", "scripts/wellfound_live_apply.py")


# ---------------------------------------------------------------------------
# Fakes (mocked Playwright surface only)
# ---------------------------------------------------------------------------


class FakeLocator:
    def __init__(
        self,
        *,
        count: int = 1,
        visible: bool = True,
        enabled: bool = True,
        text: str = "",
        value: str = "",
    ):
        self._count = count
        self._visible = visible
        self._enabled = enabled
        self._text = text
        self._value = value
        self.click_calls = 0

    @property
    def first(self):
        return self

    def count(self):
        return self._count

    def is_visible(self):
        return self._visible

    def is_enabled(self):
        return self._enabled

    def is_disabled(self):
        return not self._enabled

    def click(self, timeout: int = 8000):
        self.click_calls += 1
        if not self._enabled:
            raise PWTimeout(f"element is not enabled (timeout={timeout})")

    def inner_text(self, timeout: int = 3000):
        return self._text

    def input_value(self, timeout: int = 2000):
        return self._value

    def screenshot(self, path: str = ""):
        Path(path).write_text("fake", encoding="utf-8")


class FakePage:
    """Minimal page double for form-discovery / extraction tests."""

    def __init__(
        self,
        *,
        url: str = "https://wellfound.com/jobs/1-backend-engineer",
        apply_enabled: bool = True,
        evaluate_result: dict | None = None,
        evaluate_raises: bool = False,
        goto_raises: Exception | None = None,
        selector_raises: bool = False,
    ):
        self.url = url
        self._apply_enabled = apply_enabled
        self._evaluate_result = evaluate_result
        self._evaluate_raises = evaluate_raises
        self._goto_raises = goto_raises
        self._selector_raises = selector_raises
        self.screenshots: list[str] = []
        self.clicks = 0

    def goto(self, *a, **k):
        if self._goto_raises is not None:
            raise self._goto_raises

    def wait_for_timeout(self, ms: int):
        return None

    def wait_for_selector(self, sel: str, timeout: int = 0):
        if self._selector_raises:
            raise PWTimeout(f"waiting for {sel}")
        return True

    def evaluate(self, js: str):
        if self._evaluate_raises:
            raise PWError("evaluate failed")
        return dict(self._evaluate_result or {})

    def screenshot(self, path: str = "", **k):
        self.screenshots.append(str(path))
        parent = Path(str(path)).parent
        parent.mkdir(parents=True, exist_ok=True)
        Path(str(path)).write_text("fake-png", encoding="utf-8")

    def locator(self, sel: str):
        if "Apply" in sel or "apply" in sel or "interested" in sel:
            loc = FakeLocator(count=1, visible=True, enabled=self._apply_enabled)
            orig_click = loc.click

            def _click(timeout: int = 8000):
                self.clicks += 1
                return orig_click(timeout=timeout)

            loc.click = _click  # type: ignore[method-assign]
            return loc
        if "[role='dialog']" in sel:
            return FakeLocator(count=0, visible=False)
        if sel.strip() == "body":
            return FakeLocator(count=1, visible=True, text="")
        if sel == "main":
            return FakeLocator(count=0, visible=False)
        return FakeLocator(count=0, visible=False)


# ---------------------------------------------------------------------------
# 1. Disabled Apply buttons
# ---------------------------------------------------------------------------


class TestDisabledApplyButton:
    def test_disabled_cta_returns_disabled_without_click(self, tmp_path):
        page = FakePage(apply_enabled=False)
        form = DR.open_application_form(page, tmp_path)
        assert form["kind"] == "disabled"
        assert form["fields"] == []
        assert "disabled" in form["note"].lower()
        assert "no click attempted" in form["note"].lower()
        assert page.clicks == 0
        assert page.screenshots, "disabled-button diagnostics must be saved"

    def test_no_forced_clicks_anywhere(self):
        src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
        assert "force=True" not in src
        assert "dispatch_event" not in src
        apply_src = Path("scripts/wellfound_live_apply.py").read_text(encoding="utf-8")
        assert "force=True" not in apply_src

    def test_disabled_maps_to_batch_skip_reason(self):
        # live-apply records a disabled CTA as apply_button_disabled (skip).
        assert "apply_button_disabled" in Path(
            "scripts/wellfound_live_apply.py"
        ).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. Timeout / Playwright error handling + retry/abort policy
# ---------------------------------------------------------------------------


class TestCandidateErrorPolicy:
    def test_timeout_is_expected_and_retryable(self):
        reason, retryable, unexpected = APPLY.classify_candidate_error(
            PWTimeout("Locator.click: Timeout 8000ms exceeded")
        )
        assert reason == "navigation_timeout"
        assert retryable is True
        assert unexpected is False

    def test_generic_playwright_error_skips_without_retry(self):
        reason, retryable, unexpected = APPLY.classify_candidate_error(
            PWError("strict mode violation")
        )
        assert reason == "playwright_error"
        assert retryable is False
        assert unexpected is False

    def test_unexpected_errors_are_traceback_logged_and_counted(self):
        reason, retryable, unexpected = APPLY.classify_candidate_error(
            ValueError("bad db row")
        )
        assert reason == "unexpected_ValueError"
        assert retryable is False
        assert unexpected is True

    def test_abort_policy_boundary(self):
        assert APPLY.should_abort_batch(0) is False
        assert APPLY.should_abort_batch(2) is False
        assert APPLY.should_abort_batch(3) is True
        assert APPLY.should_abort_batch(9) is True

    def test_navigation_timeout_propagates_from_visit(self):
        # visit_and_verify must NOT swallow Playwright errors: the batch
        # loop owns the retry/abort policy.
        page = FakePage(
            url="https://wellfound.com/jobs/4729424-data-engineer",
            goto_raises=PWTimeout("net::ERR_NAME_NOT_RESOLVED"),
            selector_raises=True,
        )
        cand = {
            "title": "Data Engineer",
            "company": "Fidelity & Guaranty Life",
            "canonical_url": "https://wellfound.com/jobs/4729424-data-engineer",
            "external_job_id": "4729424-data-engineer",
            "description": "",
        }
        with pytest.raises(PWTimeout):
            DR.visit_and_verify(page, dict(cand))

    def test_diagnostics_saver_never_raises(self, tmp_path):
        class BadPage:
            url = "https://wellfound.com/jobs/1-x"

            def screenshot(self, path: str = ""):
                raise PWError("closed")

        out = APPLY.save_candidate_diagnostics(
            BadPage(), tmp_path, "nav_0", {"reason": "navigation_timeout"}
        )
        assert out["screenshot"] == ""
        assert out["url"] == "https://wellfound.com/jobs/1-x"

    def test_diagnostics_saver_writes_files(self, tmp_path):
        page = FakePage(url="https://wellfound.com/jobs/1-x")
        out = APPLY.save_candidate_diagnostics(
            page, tmp_path, "disabled_3", {"reason": "apply_button_disabled"}
        )
        assert Path(out["screenshot"]).exists()
        assert Path(out["snapshot"]).exists()


# ---------------------------------------------------------------------------
# 3. Job-identity integrity (stale-record / incorrect-URL regression)
# ---------------------------------------------------------------------------


FALSCHPARKER_RECORD = {
    "title": "Backend Engineer (Go + Postgres)",
    "company": "FalschParker",
    "canonical_url": "https://wellfound.com/jobs/4546053-senior-infrastructure-engineer",
    "external_job_id": "4546053-senior-infrastructure-engineer",
}


class TestJobIdentity:
    def test_matching_record_passes(self):
        ok, reason, _ = DR.validate_job_identity(
            {
                "title": "Web Developer (Full Stack, Java)",
                "company": "Swept Gaming",
                "canonical_url": "https://wellfound.com/jobs/4821611-web-developer-full-stack-java",
                "external_job_id": "4821611-web-developer-full-stack-java",
            },
            "https://wellfound.com/jobs/4821611-web-developer-full-stack-java",
            "Web Developer (Full Stack, Java)",
            "Swept Gaming",
        )
        assert ok is True
        assert reason == "identity_ok"

    def test_stale_senior_slug_rejected(self):
        # Exact regression class: the FalschParker Backend Engineer record
        # points at a senior-infrastructure-engineer URL slug.
        ok, reason, diag = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "https://wellfound.com/jobs/4546053-senior-infrastructure-engineer",
            "Backend Engineer (Go + Postgres)",
            "FalschParker",
        )
        assert ok is False
        assert reason == "identity_stale_slug_role_mismatch"
        assert diag["live_job_id"] == "4546053"

    def test_wrong_numeric_id_rejected(self):
        ok, reason, _ = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "https://wellfound.com/jobs/9999999-senior-infrastructure-engineer",
            "Backend Engineer (Go + Postgres)",
            "FalschParker",
        )
        assert ok is False
        assert reason == "identity_url_id_mismatch"

    def test_wrong_live_title_rejected(self):
        ok, reason, diag = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "https://wellfound.com/jobs/4546053-senior-infrastructure-engineer",
            "Senior Infrastructure Engineer",
            "FalschParker",
        )
        assert ok is False
        # slug and title agree here (both senior), but the record title does not.
        assert reason == "identity_title_mismatch"
        assert diag["title_overlap"] < 0.5

    def test_wrong_live_company_rejected(self):
        ok, reason, _ = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "https://wellfound.com/jobs/4546053-senior-infrastructure-engineer",
            "Backend Engineer (Go + Postgres)",
            "OtherCorp",
        )
        assert ok is False
        assert reason in (
            "identity_company_mismatch",
            "identity_stale_slug_role_mismatch",
        )

    def test_error_page_url_rejected(self):
        ok, reason, _ = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "chrome-error://chromewebdata/",
            "",
            "",
        )
        assert ok is False
        assert reason == "identity_navigation_failed"

    def test_unverifiable_identity_rejected(self):
        ok, reason, _ = DR.validate_job_identity(
            FALSCHPARKER_RECORD,
            "https://wellfound.com/jobs/4546053-senior-infrastructure-engineer",
            "",
            "",
        )
        assert ok is False
        assert reason in ("identity_stale_slug_role_mismatch", "identity_unverifiable")

    def test_visit_attaches_identity(self):
        page = FakePage(
            url="https://wellfound.com/jobs/4821611-web-developer-full-stack-java",
            evaluate_result={
                "jd": "About the job. " + "Build backend services in Java. " * 20,
                "scoped": "jd-section:About the job",
                "diag": {"root": "main", "heads": 4, "bodyLen": 900},
            },
        )
        # FakePage.locator("body") returns empty text; title/company come
        # from the h1/company probes below via monkeypatched extract path:
        # here we exercise validate wiring through visit_and_verify with a
        # stubbed extractor instead.
        orig = DR.extract_job_details
        try:
            DR.extract_job_details = lambda p: {  # noqa: ARG005
                "title": "Web Developer (Full Stack, Java)",
                "company": "Swept Gaming",
                "body": "About the job. " + "Build backend services in Java. " * 20,
                "location": "Remote",
                "jd_scope": "jd-section:About the job",
                "extraction_diag": {"root": "main"},
            }
            job, _ = DR.visit_and_verify(
                page,
                {
                    "title": "Web Developer (Full Stack, Java)",
                    "company": "Swept Gaming",
                    "canonical_url": "https://wellfound.com/jobs/4821611-web-developer-full-stack-java",
                    "external_job_id": "4821611-web-developer-full-stack-java",
                    "description": "",
                },
            )
        finally:
            DR.extract_job_details = orig
        assert job["_identity"]["ok"] is True
        assert job["_identity"]["reason"] == "identity_ok"


# ---------------------------------------------------------------------------
# 4. Thin JD extraction fails clearly, never bypasses the quality gate
# ---------------------------------------------------------------------------


class TestThinExtraction:
    def test_thin_fallback_scope_rejected_by_gate(self):
        page = FakePage(
            evaluate_result={
                "jd": "",
                "scoped": "extraction-failed:thin",
                "diag": {"root": "body", "heads": 3, "bodyLen": 227},
            }
        )
        live = DR.extract_job_details(page)
        assert live["body"] == ""
        assert live["jd_scope"] == "extraction-failed:thin"
        assert live["extraction_diag"]["root"] == "body"
        ctx = build_job_context(
            canonical_url="https://wellfound.com/jobs/4723408-junior-frontend-developer-react-js",
            job_id="4723408-junior-frontend-developer-react-js",
            title="Junior Frontend Developer (React.js)",
            company="MasterBorn",
            jd_text=live["body"],
            extraction_scope=f"live:{live['jd_scope']}",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "jd_missing_or_thin" for d in diags)

    def test_evaluate_error_scope_rejected_by_gate(self):
        page = FakePage(evaluate_raises=True)
        live = DR.extract_job_details(page)
        assert live["jd_scope"] == "extraction-failed:evaluate_error"
        ctx = build_job_context(
            title="Backend Engineer", company="Acme", jd_text=live["body"]
        )
        verdict, _ = check_context_quality(ctx)
        assert verdict == "REJECT"

    def test_fallback_selector_covers_listing_templates(self):
        src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
        assert "extraction-failed:thin" in src
        assert "extraction-failed:evaluate_error" in src
        # container selection is diagnosed, not silent
        assert '"article"' in src or "'article'" in src
        assert "extraction_diag" in src or '"diag"' in src or "diag:" in src


# ---------------------------------------------------------------------------
# 5. Section boundaries: "interview process" evidence + chrome negatives
# ---------------------------------------------------------------------------


SWEPT_JD = (
    "About the job. Swept Gaming is building a gaming platform for the "
    "gaming community. We are seeking a Web Developer to join our team of "
    "developers working on backend development and platform architecture "
    "in Java. Responsibilities include contributing to backend development "
    "and platform architecture, developing APIs and integrations, and "
    "troubleshooting platform functionality. This is a remote developer "
    "position open worldwide. Compensation and location: this is currently "
    "an equity compensated position. Equity terms will be discussed during "
    "the interview process based on experience, contribution, and expected "
    "commitment. Join our developer team and build the gaming platform."
)


class TestSectionBoundaries:
    def test_interview_process_prose_not_rejected(self):
        """Negative control: the Swept Gaming JD contains 'interview process'
        as ordinary prose — it must not read as recommendation chrome."""
        ctx = build_job_context(
            canonical_url="https://wellfound.com/jobs/4821611-web-developer-full-stack-java",
            job_id="4821611-web-developer-full-stack-java",
            title="Web Developer",
            company="Swept Gaming",
            jd_text=SWEPT_JD,
            extraction_scope="jd-block:RESPONSIBILITIES",
        )
        verdict, diags = check_context_quality(ctx)
        assert all(d["code"] != "recommendation_text_in_jd" for d in diags), diags
        assert verdict == "PASS", diags

    def test_genuine_chrome_still_rejected(self):
        """Positive control: real recommendation/company chrome still fails."""
        chrome = (
            " Similar Jobs. Jobs at Swept Gaming. More jobs you may like. "
            "Recommended for you. Other opportunities at Swept Gaming."
        )
        ctx = build_job_context(
            title="Web Developer",
            company="Swept Gaming",
            jd_text=SWEPT_JD + chrome,
            extraction_scope="listing-fallback",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "recommendation_text_in_jd" for d in diags)

    def test_about_company_chrome_still_rejected(self):
        ctx = build_job_context(
            title="Web Developer",
            company="Swept Gaming",
            jd_text=SWEPT_JD + " About the company Swept Gaming is hiring fast.",
            extraction_scope="listing-fallback",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "recommendation_text_in_jd" for d in diags)

    def test_split_keeps_interview_section_out_of_chrome(self):
        jd, company = split_jd_and_company(
            [
                {"heading": "About the job", "body": "Build backend services in Java."},
                {
                    "heading": "Interview process",
                    "body": "CV review, technical task, final chat.",
                },
                {"heading": "Requirements", "body": "Java experience required."},
            ]
        )
        # "Interview process" is no longer a stop boundary: later JD
        # sections still join the JD instead of being cut into chrome.
        assert "Build backend services" in jd
        assert "Java experience required" in jd
        assert "CV review" not in jd  # unknown section stays out of the JD
        assert "CV review" in company

    def test_split_still_stops_at_similar_jobs(self):
        jd, company = split_jd_and_company(
            [
                {"heading": "About the job", "body": "Build backend services in Java."},
                {"heading": "Similar jobs", "body": "Other roles you may like."},
            ]
        )
        assert "Build backend services" in jd
        assert "Other roles" not in jd
        assert "Other roles" in company
