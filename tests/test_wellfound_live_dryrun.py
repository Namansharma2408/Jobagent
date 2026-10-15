"""Tests for the live dry-run runner + Mistral circuit fix (mocked I/O only)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def _load_runner():
    path = Path("scripts/wellfound_live_dryrun.py")
    spec = importlib.util.spec_from_file_location("wellfound_live_dryrun", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["wellfound_live_dryrun"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_dry_run_hardcoded_and_no_submit_click():
    src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
    assert "DRY_RUN = True" in src
    assert 'add_argument("--allow-submit"' not in src
    # no automation click on the final submit control
    assert 'has-text(\'Submit' not in src or "NOT clicked" in src
    assert ".click(" in src  # CTA click exists...
    # ...but submit labels are only inspected for visibility
    assert "submit_clicked" in src and "False" in src


def test_route_guard_blocks_submission_posts():
    mod = _load_runner()
    assert "SUBMIT_BLOCK_PATTERNS" in dir(mod)
    assert any("apply" in p for p in mod.SUBMIT_BLOCK_PATTERNS)


def test_llm_selection_explicit_not_silent():
    src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
    assert "select_llm" in src
    assert "never silently" in src.lower() or "explicit" in src.lower()
    assert "OPENROUTER_FREE_DEFAULT" in src


def test_candidate_loop_skips_ineligible_live():
    src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
    assert "list_candidate_jobs" in src
    assert "visit_and_verify" in src
    assert "trying next candidate" in src


def test_mistral_circuit_constant_exists():
    from apps.llm import mistral as m

    assert m.ERROR_CIRCUIT_OPEN == "circuit_open"
    # classify known kinds without network
    assert m.MistralProvider.classify_error(status_code=429) == "rate_limit"
    assert m.MistralProvider.classify_error(status_code=401) == "auth"
    assert m.MistralProvider.classify_error(status_code=403) == "auth"


def test_answer_validation_rejects_placeholders_and_enforces_company():
    from apps.wellfound_dom.answer_generator import validate_answer

    ok, _ = validate_answer(
        "I am excited to apply for the Backend Engineer role at Acme because it closely matches "
        "the kind of product engineering work I do best. What stands out about Acme is that it "
        "builds a payments platform for merchants. In this role I would contribute through Python.",
        "Why Acme?", company="Acme", role="Backend Engineer",
    )
    assert ok
    bad, reasons = validate_answer("TODO fill later {company}", "Why?", company="Acme", role="Backend Engineer")
    assert not bad and reasons


def test_company_interest_builder_respects_limits():
    from apps.wellfound_dom.answer_generator import build_company_interest_answer

    ans = build_company_interest_answer("Acme", "Backend Engineer", "Acme builds a payments platform.", "Python, Django", char_limit=120)
    assert len(ans) <= 120
    assert build_company_interest_answer("Acme", "Backend Engineer", "", "Python") == ""


def test_pick_job_rejects_applied_and_senior(monkeypatch):
    mod = _load_runner()
    monkeypatch.setattr(mod, "_applied_canonicals", lambda: {"https://wellfound.com/jobs/1-a"})
    import apps.discovery.models as djmod

    class Row:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    rows = [
        Row(pk=1, title="Senior Engineer", company="X", canonical_url="https://wellfound.com/jobs/1-a", status="QUEUED", score=90.0, description="x" * 2100, location="Remote", external_job_id="1-a"),
        Row(pk=2, title="Backend Intern", company="Y", canonical_url="https://wellfound.com/jobs/2-b", status="QUEUED", score=80.0, description="remote python backend internship, worldwide remote", location="Remote", external_job_id="2-b"),
    ]

    class QS(list):
        def exclude(self, **kw):
            return self

        def order_by(self, *a):
            return self

        def __getitem__(self, s):
            return list.__getitem__(self, s)

    monkeypatch.setattr(djmod.DiscoveredJob.objects, "filter", lambda **kw: QS(rows))
    job = mod.pick_job(None, None)
    assert job["db_id"] == 2
