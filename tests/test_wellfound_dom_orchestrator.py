"""Orchestrator tests: idempotency, resume, review/dry-run, verification."""

from __future__ import annotations

import json

import pytest

from apps.wellfound_dom.orchestrator import (
    WellfoundBulkRun,
    _verify_submission,
)

SEARCH_CONFIG = {
    "remote_only": True,
    "keywords": ["backend"],
    "min_salary": 0,
    "wellfound_dom": {"batch_size": 5, "min_score": 60.0},
}

JD = "Build and maintain billing services in Django and PostgreSQL for merchants. " * 5


def _job(job_id: str, title: str = "Backend Engineer", company: str = "Acme", **meta_extra):
    meta = {
        "wellfound_dom": True,
        "listing_id": job_id,
        "salary_text": "",
        "description_completeness": "complete",
        "detail_questions": [],
        "people": [],
    }
    meta.update(meta_extra)
    return {
        "provider": "wellfound",
        "external_job_id": job_id,
        "canonical_url": f"https://wellfound.com/jobs/{job_id}",
        "job_url": f"https://wellfound.com/jobs/{job_id}",
        "application_url": f"https://wellfound.com/jobs/{job_id}",
        "application_provider": "wellfound",
        "title": title,
        "company": company,
        "description": JD,
        "location": "Remote only",
        "remote": True,
        "employment_type": "full-time",
        "salary_min": 3000000,
        "salary_max": 5000000,
        "currency": "INR",
        "skills": ["python", "django"],
        "source_metadata": meta,
        "parser_version": "wellfound_dom.v1",
    }


@pytest.fixture()
def run_factory(tmp_path):
    """Build runs backed by a throwaway idempotency DB (never the live one)."""

    counter = {"n": 0}

    def _make(**kwargs):
        counter["n"] += 1
        kwargs.setdefault("search_config", SEARCH_CONFIG)
        kwargs.setdefault("allow_partial", True)
        kwargs.setdefault("db_path", tmp_path / f"idem_{counter['n']}.db")
        kwargs.setdefault("output_dir", tmp_path / "runs")
        return WellfoundBulkRun(**kwargs)

    return _make


@pytest.mark.django_db
class TestDryRunAndReview:
    def test_dry_run_marks_review_without_submitting(self, run_factory):
        result = run_factory(mode="dry_run").run([_job("1-a"), _job("2-b", company="Beta")])
        assert result["summary"]["submitted"] == 0
        assert result["summary"]["awaiting_review"] >= 1

    def test_review_mode_no_submissions(self, run_factory):
        result = run_factory(mode="review").run([_job("3-c", company="Gamma")])
        assert result["summary"]["submitted"] == 0

    def test_ineligible_jobs_filtered_with_reasons(self, run_factory):
        result = run_factory(mode="dry_run").run(
            [_job("4-d", title="Senior Backend Engineer", company="Delta")]
        )
        assert result["summary"]["filtered"] == 1
        assert result["summary"]["eligible"] == 0
        report = json.loads(open(result["files_created"][0]).read())
        assert any("senior_title" in r for r in report["jobs"][0]["reasons"])


@pytest.mark.django_db
class TestDuplicateAndResume:
    def test_same_job_persisted_once(self, run_factory):
        from apps.discovery.models import DiscoveredJob

        shared = _job("9-dup", company="Zeta")
        run_factory(mode="dry_run").run([shared, dict(shared)])
        assert DiscoveredJob.objects.filter(canonical_url=shared["canonical_url"]).count() == 1

    def test_prepared_job_skipped_on_resume(self, run_factory):
        first = run_factory(mode="dry_run", run_id="r1").run([_job("7-j", company="Eta")])
        assert first["run_id"] == "r1"
        again = run_factory(mode="dry_run", run_id="r1").run([_job("7-j", company="Eta")])
        assert again["summary"]["resumed_skipped"] == 1

    def test_deferred_job_reevaluated_when_policy_relaxes(self, run_factory):
        """A card-only job deferred in run 1 enters the queue once the
        operator allows partial descriptions in run 2."""
        from apps.discovery.models import DiscoveredJob

        job = _job("11-r", company="Lambda", description="", skills=[])
        strict = run_factory(mode="dry_run", allow_partial=False).run([job])
        assert strict["summary"]["deferred"] == 1
        row = DiscoveredJob.objects.get(external_job_id="11-r")
        assert row.status == "FILTERED"

        relaxed = run_factory(mode="dry_run", allow_partial=True).run([job])
        assert relaxed["summary"]["awaiting_review"] == 1
        row = DiscoveredJob.objects.get(external_job_id="11-r")
        assert row.status == "AWAITING_HUMAN_REVIEW"


@pytest.mark.django_db
class TestSubmitVerification:
    def test_unverified_submission_becomes_unknown_state(self, run_factory, monkeypatch):
        from apps.discovery.models import DiscoveredJob
        from apps.pacing.state_machine import ApplicationState

        monkeypatch.setattr(
            "apps.wellfound_dom.orchestrator._submit_gate_allows", lambda flag: True
        )

        def submitter(normalized, job):
            # Site returned no confirmation text: unverifiable outcome.
            return {
                "company_verified": True,
                "role_verified": True,
                "required_answers_complete": True,
                "confirmation_text": "",
            }

        result = run_factory(mode="submit", allow_submit=True, submitter=submitter).run(
            [_job("5-u", company="Theta")]
        )
        assert result["summary"]["submitted"] == 0
        assert result["summary"]["unknown"] == 1
        row = DiscoveredJob.objects.get(external_job_id="5-u")
        assert row.status == ApplicationState.UNKNOWN_SUBMISSION_STATE.value
        assert row.submission_unknown is True

    def test_confirmed_submission_is_marked_submitted(self, run_factory, monkeypatch):
        from apps.discovery.models import DiscoveredJob
        from apps.pacing.state_machine import ApplicationState

        monkeypatch.setattr(
            "apps.wellfound_dom.orchestrator._submit_gate_allows", lambda flag: True
        )

        def submitter(normalized, job):
            return {
                "company_verified": True,
                "role_verified": True,
                "required_answers_complete": True,
                "confirmation_text": "Application sent to Iota",
            }

        result = run_factory(mode="submit", allow_submit=True, submitter=submitter).run(
            [_job("6-s", company="Iota")]
        )
        assert result["summary"]["submitted"] == 1
        row = DiscoveredJob.objects.get(external_job_id="6-s")
        assert row.status == ApplicationState.SUBMITTED.value

    def test_submitter_exception_is_failure_not_submitted(self, run_factory, monkeypatch):
        from apps.discovery.models import DiscoveredJob
        from apps.pacing.state_machine import ApplicationState

        monkeypatch.setattr(
            "apps.wellfound_dom.orchestrator._submit_gate_allows", lambda flag: True
        )

        def submitter(normalized, job):
            raise RuntimeError("captcha challenge")

        result = run_factory(mode="submit", allow_submit=True, submitter=submitter).run(
            [_job("8-f", company="Kappa")]
        )
        assert result["summary"]["failed"] == 1
        assert result["summary"]["submitted"] == 0
        row = DiscoveredJob.objects.get(external_job_id="8-f")
        assert row.status == ApplicationState.FAILED.value

    def test_submit_mode_disabled_by_default(self):
        with pytest.raises(RuntimeError):
            WellfoundBulkRun(mode="submit", allow_submit=False)

    def test_verify_helper_contract(self):
        ok, reason = _verify_submission(_job("1-x"), {"company_verified": False})
        assert ok is False and "company" in reason
        ok, reason = _verify_submission(
            _job("1-x"),
            {
                "company_verified": True,
                "role_verified": True,
                "required_answers_complete": True,
                "confirmation_text": "Application sent",
            },
        )
        assert ok is True and reason == "verified"
