"""Regression tests for the Wellfound review fixes.

Covers: contaminated descriptions vs scoped JDs, sponsorship evidence,
genuine work-auth restrictions (never bypassed), ambiguous eligibility,
Mistral-only provider selection, fail-closed dry-run guard, scan-result
parsing, and the eligibility pre-filter for answer generation.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from apps.wellfound_dom.guardrails import (
    evaluate_job_fit,
    experience_evidence,
    sponsorship_evidence,
)


def _job(**overrides):
    job = {
        "title": "Backend Engineer",
        "company": "Acme",
        "description": "",
        "location": "Remote",
        "external_job_id": "t1",
        "canonical_url": "https://wellfound.com/jobs/t1",
    }
    job.update(overrides)
    return job


JD_CLEAN = (
    "Acme builds a payments platform for small merchants. We are looking "
    "for a backend engineer to own billing services in Django and "
    "PostgreSQL, scale APIs for thousands of merchants, and improve "
    "reliability. This is a remote role open worldwide. " * 8
)

# Full listing-container text: JD plus company-sidebar boilerplate.
PAGE_CONTAMINATED = JD_CLEAN + (
    " About the company Acme 11-50 Employees Fintech Visa Sponsorship "
    "Not Available Relocation Allowed Similar Jobs Other roles at Acme"
)


class TestContaminatedDescriptions:
    def test_sidebar_triggers_sponsorship_gate(self):
        """Pins the root cause: sidebar boilerplate false-fires the gate."""
        dec = evaluate_job_fit(_job(), PAGE_CONTAMINATED, allow_partial=True)
        assert not dec.eligible
        assert "sponsorship_us_only_deferred" in dec.reasons
        matches = [h["match"] for h in dec.evidence["sponsorship_matches"]]
        assert any("isa Sponsorship" in m or "sponsorship" in m.lower() for m in matches)

    def test_scoped_jd_has_no_false_positive(self):
        dec = evaluate_job_fit(_job(), JD_CLEAN, allow_partial=True)
        assert dec.eligible
        assert dec.evidence["sponsorship_matches"] == []

    def test_evidence_logs_trigger_spans(self):
        hits = sponsorship_evidence("Visa Sponsorship Not Available")
        assert hits and "Visa Sponsorship" in hits[0]["match"]
        assert "Visa Sponsorship" in hits[0]["context"]

    def test_embedded_json_token_ignored(self):
        """Machine JSON (Next.js page data) is not human sponsorship prose."""
        assert sponsorship_evidence('"visaSponsorship":false') == []
        dec = evaluate_job_fit(
            _job(),
            JD_CLEAN + ' {"slug":"x","visaSponsorship":false,"locationNames":["Bensheim"]}',
            allow_partial=True,
        )
        assert "sponsorship_us_only_deferred" not in dec.reasons


class TestGenuineRestrictionsPreserved:
    def test_us_authorization_demand_still_defers(self):
        jd = JD_CLEAN + " You must be authorized to work in the US."
        dec = evaluate_job_fit(_job(), jd, allow_partial=True)
        assert not dec.eligible
        assert "sponsorship_us_only_deferred" in dec.reasons

    def test_no_sponsor_policy_still_defers(self):
        jd = JD_CLEAN + " We will not sponsor visas for this role."
        dec = evaluate_job_fit(_job(), jd, allow_partial=True)
        assert not dec.eligible

    def test_us_only_onsite_still_filtered(self):
        jd = ("Onsite in San Francisco. Must be based in the US. "
              "US-only role, no remote work. " * 10)
        dec = evaluate_job_fit(
            _job(location="Onsite, San Francisco, CA"), jd, allow_partial=True,
        )
        assert not dec.eligible
        assert any("us_only" in r or "remote_only" in r for r in dec.reasons)

    def test_us_only_beats_bare_remote_mention(self):
        # A stray "remote" word must not overrule an explicit US-only demand.
        jd = ("Onsite in Austin. US only. The team sometimes works remote. " * 10)
        dec = evaluate_job_fit(
            _job(location="Onsite, Austin, TX"), jd, allow_partial=True,
        )
        assert not dec.eligible
        assert any("us_only" in r or "remote_only" in r for r in dec.reasons)

    def test_senior_title_never_passes(self):
        dec = evaluate_job_fit(_job(title="Senior Backend Engineer"), JD_CLEAN, allow_partial=True)
        assert not dec.eligible
        assert any("senior_title" in r for r in dec.reasons)


class TestAmbiguousEligibility:
    def test_partial_snippet_allowed_when_flag_set(self):
        dec = evaluate_job_fit(_job(), "short snippet", allow_partial=True)
        assert dec.eligible
        assert dec.reasons == ["description_partial_allowed"]

    def test_partial_snippet_deferred_by_default(self):
        dec = evaluate_job_fit(_job(), "short snippet", allow_partial=False)
        assert not dec.eligible
        assert dec.stage == "deferred"

    def test_missing_description_deferred(self):
        dec = evaluate_job_fit(_job(), "", allow_partial=False)
        assert not dec.eligible


class TestExperienceEvidence:
    def test_yoe_extraction_logged(self):
        ymax, matches = experience_evidence("Need 5+ years of experience with Python.")
        assert ymax == 5 and matches

    def test_high_yoe_demand_filtered_with_evidence(self):
        jd = JD_CLEAN + " Requires 6 years of experience."
        dec = evaluate_job_fit(_job(), jd, allow_partial=True)
        assert not dec.eligible
        assert dec.evidence["yoe_max"] == 6


def _load_runner():
    path = Path("scripts/wellfound_live_dryrun.py")
    spec = importlib.util.spec_from_file_location("wellfound_live_dryrun_r", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["wellfound_live_dryrun_r"] = mod
    spec.loader.exec_module(mod)
    return mod


class TestMistralOnlySelection:
    def test_mistral_never_falls_back(self, monkeypatch):
        mod = _load_runner()
        calls: list[str] = []

        def fake_mistral(model=None):
            calls.append("mistral")
            return {"ok": False, "model": "m", "kind": "rate_limit", "note": "limited", "latency_ms": 1, "provider": None}

        def fake_or(*a, **k):
            calls.append("openrouter")
            raise AssertionError("must not be called")

        def fake_oc(*a, **k):
            calls.append("opencode")
            raise AssertionError("must not be called")

        monkeypatch.setattr(mod, "check_mistral", fake_mistral)
        monkeypatch.setattr(mod, "check_openrouter", fake_or)
        monkeypatch.setattr(mod, "check_opencode", fake_oc)
        import argparse

        args = argparse.Namespace(llm="mistral", model=None)
        status, name = mod.select_llm(args)
        assert name == "mistral" and calls == ["mistral"]
        assert status["provider"] is None  # unresolved, never faked

    def test_auto_chain_order(self, monkeypatch):
        mod = _load_runner()
        calls: list[str] = []
        monkeypatch.setattr(mod, "check_mistral", lambda model=None: (calls.append("mistral"), {"ok": False, "provider": None})[1])
        monkeypatch.setattr(mod, "check_openrouter", lambda model=None: (calls.append("openrouter"), {"ok": False, "provider": None})[1])
        monkeypatch.setattr(
            mod, "check_opencode",
            lambda model=None: (calls.append("opencode"), {"ok": True, "model": "oc", "kind": "ok", "note": "ok", "latency_ms": 1, "provider": object()})[1],
        )
        import argparse

        args = argparse.Namespace(llm="auto", model=None, openrouter_model=None, opencode_model=None)
        _, name = mod.select_llm(args)
        assert calls == ["mistral", "openrouter", "opencode"] and name == "opencode"


class TestFailClosed:
    def test_install_false_on_error(self):
        mod = _load_runner()

        class BadCtx:
            def route(self, *a, **k):
                raise RuntimeError("nope")

        assert mod.install_submission_guard(BadCtx(), lambda r: None) is False

    def test_install_true_on_success(self):
        mod = _load_runner()

        class GoodCtx:
            def route(self, *a, **k):
                return None

        assert mod.install_submission_guard(GoodCtx(), lambda r: None) is True

    def test_guard_verified_needs_traffic(self):
        mod = _load_runner()
        assert mod.guard_verified({"seen": 0}) is False
        assert mod.guard_verified({"seen": 12}) is True

    def test_no_submit_click_in_runner(self):
        src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
        # The only automation click target is the Apply CTA opener.
        assert "submit.click" not in src.lower()
        assert src.count("cta.click(") == 1
        # Submit controls are only inspected for visibility, never clicked.
        assert "NOT clicked (dry-run enforced)" in src


class TestScanParsing:
    def test_dialog_payload(self):
        mod = _load_runner()
        fields, scoped = mod._parse_scan_result({"scoped": True, "controls": [{"q": 1}, "x"]})
        assert scoped is True and fields == [{"q": 1}]

    def test_bare_list_is_unscoped(self):
        mod = _load_runner()
        fields, scoped = mod._parse_scan_result([{"q": 1}])
        assert scoped is False and fields == [{"q": 1}]

    def test_garbage_yields_empty(self):
        mod = _load_runner()
        assert mod._parse_scan_result(None) == ([], False)
        assert mod._parse_scan_result("nope") == ([], False)


class TestPartitionEligible:
    def test_only_eligible_get_answers(self):
        from apps.wellfound_dom.pipeline import partition_eligible

        jobs = [
            {"title": "Backend Intern", "company": "A", "description": "x" * 2100 + " remote worldwide",
             "location": "Remote", "external_job_id": "e1", "canonical_url": "https://wellfound.com/jobs/e1",
             "source_metadata": {"description_completeness": "complete"}},
            {"title": "Senior Staff Engineer", "company": "B", "description": "y" * 2100,
             "location": "Remote", "external_job_id": "e2", "canonical_url": "https://wellfound.com/jobs/e2",
             "source_metadata": {"description_completeness": "complete"}},
            {"title": "Backend Engineer", "company": "C", "description": "",
             "location": "Remote", "external_job_id": "e3", "canonical_url": "https://wellfound.com/jobs/e3",
             "source_metadata": {"description_completeness": "unavailable"}},
        ]
        eligible, unmatched = partition_eligible(jobs, allow_partial=True)
        assert [j["external_job_id"] for j in eligible] == ["e1"]
        assert unmatched == ["e3"]
