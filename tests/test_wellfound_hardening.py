"""Hardening regression suite for the Wellfound application pipeline.

Derived from the contaminated answers in the latest live-apply report
(3Pillar Global, Unize, Eshal AI, Fastr Pay, Nixora, Moblize.it) and the
`success_text: null` outcome case. All fixtures are synthetic and contain
no private account data or secrets. No test touches the network or a real
browser; submission paths use mocks/interception only.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from apps.wellfound_dom.answer_generator import (
    build_answer_request,
    generate_answer,
    validate_answer_gate,
)
from apps.wellfound_dom.guardrails import evaluate_job_fit
from apps.wellfound_dom.job_context import (
    JobContext,
    build_job_context,
    check_context_quality,
    split_jd_and_company,
)
from apps.wellfound_dom.llm_policy import (
    is_mistral_provider,
    provider_identity,
    require_mistral_provider,
)


def _load_apply_helpers():
    path = Path("scripts/wellfound_live_apply.py")
    spec = importlib.util.spec_from_file_location("wellfound_live_apply", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["wellfound_live_apply"] = mod
    spec.loader.exec_module(mod)
    return mod


APPLY = _load_apply_helpers()

CLEAN_JD = (
    "About the job. We build a payments platform for small merchants. "
    "We are looking for a backend engineer to own billing services in Django "
    "and PostgreSQL, scale APIs for thousands of merchants, and improve "
    "reliability across the platform. "
    "Requirements: 1+ years of Python experience, comfort with REST APIs, "
    "and clear written communication."
)

CARD_CHROME = (
    "discoverStartups3pillarglobal.com3pillarglobal.comActively Hiring"
    "1001-5000 EmployeesTop 10% of responders3pillarglobal.com is in the "
    "top 10% of companies in terms of response time to applications"
    "Responds within a few days."
)


class FakeMistral:
    """Mistral-shaped stub (module + class name matter for identity)."""

    model = "ministral-8b-latest"

    def __init__(self, payload: str = "", raises: bool = False):
        self.payload = payload
        self.raises = raises
        self.calls = 0

    def generate_text(self, prompt: str) -> str:
        self.calls += 1
        if self.raises:
            raise RuntimeError("mistral unavailable")
        return self.payload


class FakeOtherProvider:
    model = "some-other-model"

    def __init__(self):
        self.calls = 0

    def generate_text(self, prompt: str) -> str:
        self.calls += 1
        return "other provider text"


# ---------------------------------------------------------------------------
# Extraction / canonical context
# ---------------------------------------------------------------------------


class TestJobContext:
    def test_clean_jd_passes(self):
        ctx = build_job_context(
            canonical_url="https://wellfound.com/jobs/1-backend",
            job_id="1-backend",
            title="Backend Engineer",
            company="Acme",
            jd_text=CLEAN_JD,
            extraction_scope="jd-section:About the job",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "PASS", diags
        assert ctx.completeness == "partial"  # <2000 chars, still usable
        assert ctx.confidence in ("medium", "high")
        assert ctx.missing_fields == []

    def test_sidebar_contamination_rejected(self):
        ctx = build_job_context(
            title="Fullstack Developer",
            company="3Pillar Global",
            jd_text=f"{CARD_CHROME} We build enterprise software. Join our team.",
            extraction_scope="listing-minus-boilerplate",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "startup_card_fragment" for d in diags)

    def test_long_sidebar_rejected(self):
        chrome = ("Similar Jobs. Jobs at Acme. More jobs. " + CARD_CHROME + " ") * 4
        ctx = build_job_context(
            title="AI Engineer",
            company="Unize",
            jd_text=f"Implement features. {chrome}",
            extraction_scope="listing-minus-boilerplate",
        )
        verdict, _ = check_context_quality(ctx)
        assert verdict == "REJECT"

    def test_split_sections_keeps_chrome_out(self):
        jd, company = split_jd_and_company(
            [
                {
                    "heading": "About the job",
                    "body": "Build billing services in Django.",
                },
                {"heading": "About the company", "body": "Acme is hiring fast."},
                {"heading": "Similar jobs", "body": "Other roles you may like."},
            ]
        )
        assert "billing services" in jd
        assert "hiring fast" not in jd
        assert "Other roles" in company

    def test_missing_heading_defaults_conservatively(self):
        ctx = build_job_context(
            title="Backend Engineer",
            company="Acme",
            jd_text="",
            extraction_scope="unknown",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "jd_missing_or_thin" for d in diags)
        assert "description" in ctx.missing_fields

    def test_duplicate_blocks_rejected(self):
        sent = "We build scalable billing infrastructure for merchants worldwide. "
        ctx = build_job_context(
            title="Backend Engineer",
            company="Acme",
            jd_text=sent * 3 + "Extra detail here for length padding " * 4,
            extraction_scope="jd-section:About the job",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert any(d["code"] == "duplicated_blocks" for d in diags)

    def test_repeated_company_glued_rejected(self):
        jd = (
            "discoverStartupsNixoraNixoraActively Hiring The control plane "
            "for AI software. Build features with the team."
        )
        ctx = build_job_context(
            title="Founding Engineer",
            company="Nixora",
            jd_text=jd,
            extraction_scope="listing-minus-boilerplate",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict == "REJECT"
        assert {d["code"] for d in diags} & {
            "startup_card_fragment",
            "repeated_company_name",
        }

    def test_title_mismatch_warns_not_rejects(self):
        jd = (
            "We operate a fleet of food trucks across the city. Drivers "
            "needed for morning routes, vehicle maintenance, and customer "
            "service at events."
        )
        ctx = build_job_context(
            title="Backend Engineer",
            company="Acme",
            jd_text=jd * 3,
            extraction_scope="jd-section:About the job",
        )
        verdict, diags = check_context_quality(ctx)
        assert verdict in ("PASS", "REVIEW_REQUIRED")
        assert any(d["code"] == "title_content_mismatch" for d in diags)

    def test_to_job_dict_compat(self):
        ctx = build_job_context(
            title="Backend Engineer", company="Acme", jd_text=CLEAN_JD
        )
        job = ctx.to_job_dict()
        assert job["description"] == ctx.description
        assert isinstance(job["_context"], JobContext)


# ---------------------------------------------------------------------------
# Guardrails evidence (no double-counting)
# ---------------------------------------------------------------------------


class TestGuardrailEvidence:
    def test_same_string_not_double_counted(self):
        job = {
            "title": "Backend Engineer",
            "company": "Acme",
            "description": CLEAN_JD,
            "location": "Remote",
        }
        dec = evaluate_job_fit(job, CLEAN_JD, allow_partial=True)
        assert dec.evidence["evidence_source"] == "jd"
        # haystack = title + location + one copy of the JD
        assert dec.evidence["haystack_len"] == len(
            "\n".join([job["title"], job["location"], CLEAN_JD])
        )

    def test_yoe_uses_single_evidence_text(self):
        jd = "Need 2+ years of Python. " + CLEAN_JD
        job = {
            "title": "Backend Engineer",
            "company": "Acme",
            "description": jd,
            "location": "Remote",
        }
        dec = evaluate_job_fit(job, jd, allow_partial=True)
        assert dec.evidence["yoe_max"] == 2
        assert dec.evidence["yoe_matches"].count("2+ years") == 1

    def test_senior_still_excluded(self):
        job = {
            "title": "Senior Backend Engineer",
            "company": "Acme",
            "description": CLEAN_JD,
            "location": "Remote",
        }
        dec = evaluate_job_fit(job, CLEAN_JD, allow_partial=True)
        assert dec.eligible is False
        assert any("senior_title" in r for r in dec.reasons)

    def test_five_year_demand_excluded(self):
        jd = "Requires 5+ years of experience. " + CLEAN_JD
        job = {
            "title": "Backend Engineer",
            "company": "Acme",
            "description": jd,
            "location": "Remote",
        }
        dec = evaluate_job_fit(job, jd, allow_partial=True)
        assert dec.eligible is False
        assert any("5yrs" in r for r in dec.reasons)


# ---------------------------------------------------------------------------
# Mistral-only enforcement
# ---------------------------------------------------------------------------


class TestMistralOnly:
    def test_require_mistral_rejects_other_provider(self):
        with pytest.raises(RuntimeError, match="Non-Mistral"):
            require_mistral_provider(FakeOtherProvider())

    def test_require_mistral_rejects_none(self):
        with pytest.raises(RuntimeError, match="unavailable"):
            require_mistral_provider(None)

    def test_is_mistral_provider_false_for_stub(self):
        assert is_mistral_provider(FakeOtherProvider()) is False

    def test_provider_identity_no_secrets(self):
        ident = provider_identity(FakeOtherProvider())
        assert "api_key" not in str(ident).lower()
        assert ident["provider"]

    def test_mistral_failure_never_calls_other_provider(self):
        other = FakeOtherProvider()
        with pytest.raises(RuntimeError):
            require_mistral_provider(other)
        assert other.calls == 0  # rejected before any generation call

    def test_generate_answer_mistral_only_rejects_stub(self):
        job = {
            "title": "Backend Engineer",
            "company": "Acme",
            "description": CLEAN_JD,
            "location": "Remote",
        }
        with pytest.raises(RuntimeError, match="Non-Mistral"):
            generate_answer(
                "What interests you about Acme?",
                job,
                llm_provider=FakeOtherProvider(),
                mistral_only=True,
            )

    def test_live_apply_refuses_non_mistral(self, monkeypatch, capsys):
        import scripts.wellfound_live_dryrun as DR  # noqa: F401  (ensures importable)

        assert hasattr(APPLY, "main")
        # Static check: production entry refuses non-mistral resolution.
        src = Path("scripts/wellfound_live_apply.py").read_text(encoding="utf-8")
        assert 'llm_name != "mistral"' in src
        assert "require_mistral_provider(provider)" in src


# ---------------------------------------------------------------------------
# Answer-validation gate: report-derived contamination fixtures
# ---------------------------------------------------------------------------


def _request(company: str, role: str) -> object:
    job = {
        "title": role,
        "company": company,
        "description": CLEAN_JD,
        "location": "Remote",
    }
    return build_answer_request(f"What interests you about {company}?", job, 1000)


class TestContaminationGate:
    @pytest.mark.parametrize(
        "company,role,fragment",
        [
            (
                "3Pillar Global",
                "Fullstack Developer",
                "discoverStartups3pillarglobal.com3pillarglobal.comActively Hiring",
            ),
            (
                "Unize",
                "AI Engineer",
                "discoverStartupsUnizeUnizeActively HiringImplementing Web 10",
            ),
            (
                "Fastr Pay",
                "Protocol Engineer",
                "discoverStartupsFastr PayFastr PayActively HiringFlexible payments",
            ),
            (
                "Nixora",
                "Founding Engineer",
                "discoverStartupsNixoraNixoraActively HiringThe control plane",
            ),
            (
                "Jobgo",
                "Full Stack Developer",
                "Top 5% of respondersJobgo is in the top 5%",
            ),
            (
                "Moblize",
                "AI Automation Engineer",
                "Responds within a few days. View 12 jobs.",
            ),
        ],
    )
    def test_report_contamination_rejected(self, company, role, fragment):
        answer = (
            f"I am excited to apply for the {role} role at {company} because "
            f"it closely matches the kind of product engineering work I do best. "
            f"What stands out about {company} is that {fragment} In this role "
            f"I would contribute through software development work."
        )
        verdict, codes = validate_answer_gate(answer, _request(company, role))
        assert verdict == "REJECT", codes
        assert any(c.startswith("scraping_artifact") for c in codes)

    def test_requirement_copy_rejected(self):
        req = _request("Eshal AI", "Associate DevOps Engineer")
        answer = (
            "I am excited to apply for the Associate DevOps Engineer role at "
            "Eshal AI. Requirements: you will manage CI pipelines, you have "
            "5+ years of Kubernetes, must have Terraform certification. "
            "Requirements: on-call rotations and infrastructure ownership."
        )
        verdict, codes = validate_answer_gate(answer, req)
        assert verdict == "REJECT", codes

    def test_wrong_company_rejected(self):
        verdict, codes = validate_answer_gate(
            "I am excited to apply for the Backend Engineer role at Globex "
            "because it matches my Python and Django work building billing "
            "services for merchants.",
            _request("Acme", "Backend Engineer"),
        )
        assert verdict == "REJECT", codes
        assert any("missing_company" in c for c in codes)

    def test_unrelated_company_rejected(self):
        verdict, codes = validate_answer_gate(
            "I am excited to apply for the Backend Engineer role at Acme and "
            "also admire Unize because it matches my Python work on billing "
            "services for merchants.",
            _request("Acme", "Backend Engineer"),
        )
        assert verdict == "REJECT", codes

    def test_repeated_company_rejected(self):
        verdict, codes = validate_answer_gate(
            "I am excited to apply for the Backend Engineer role at Acme "
            "because Acme Acme matches my Python work on billing services "
            "for merchants at scale.",
            _request("Acme", "Backend Engineer"),
        )
        assert verdict == "REJECT", codes

    def test_char_limit_rejected(self):
        req = build_answer_request(
            "Why Acme?",
            {"title": "Backend Engineer", "company": "Acme", "description": CLEAN_JD},
            char_limit=100,
        )
        verdict, codes = validate_answer_gate(
            "x" * 500 + " Acme Backend Engineer.", req
        )
        assert verdict == "REJECT", codes

    def test_truncated_answer_flagged(self):
        verdict, codes = validate_answer_gate(
            "I am excited to apply for the Backend Engineer role at Acme "
            "because it matches my Python work and I would contribute through",
            _request("Acme", "Backend Engineer"),
        )
        assert verdict in ("REVIEW_REQUIRED", "REJECT"), codes

    def test_clean_answer_passes(self):
        answer = (
            "I am excited to apply for the Backend Engineer role at Acme "
            "because it closely matches the kind of product engineering work "
            "I do best. What stands out about Acme is that Acme builds a "
            "payments platform for small merchants. In this role I would "
            "contribute through software development work in Python."
        )
        verdict, codes = validate_answer_gate(
            answer, _request("Acme", "Backend Engineer")
        )
        assert verdict == "PASS", codes

    def test_clean_mentions_of_stack_pass(self):
        # Mentions of tech/requirements must not alone reject a good answer.
        answer = (
            "I am excited to apply for the Golang Backend Engineer role at "
            "Atomity because it matches my backend API work. What stands out "
            "about Atomity is that Atomity builds developer tools for teams. "
            "In this role I would contribute through REST API design."
        )
        verdict, codes = validate_answer_gate(
            answer, _request("Atomity", "Golang Backend Engineer")
        )
        assert verdict == "PASS", codes


class TestGenerateAnswerGateIntegration:
    def test_contaminated_context_blocks_generation(self):
        job = {
            "title": "Fullstack Developer",
            "company": "3Pillar Global",
            "description": CARD_CHROME + " Build enterprise software.",
            "location": "Remote",
            "_context": build_job_context(
                title="Fullstack Developer",
                company="3Pillar Global",
                jd_text=CARD_CHROME + " Build enterprise software.",
            ),
        }
        res = generate_answer(
            "What interests you about 3Pillar Global?",
            job,
            llm_provider=FakeMistral(payload="x" * 10),
        )
        # Contaminated JD must not flow into a submittable answer.
        assert res.answer == "" or res.gate != "PASS"
        assert res.review_required or res.source == "unresolved"

    def test_mistral_draft_records_provenance(self):
        job = {
            "title": "Backend Engineer",
            "company": "Acme",
            "description": CLEAN_JD,
            "location": "Remote",
        }
        payload = (
            "I am excited to apply for the Backend Engineer role at Acme "
            "because it matches my Python and Django work on billing services. "
            "What stands out about Acme is that Acme builds a payments "
            "platform for small merchants. I would contribute through API work."
        )
        res = generate_answer(
            "What interests you about Acme?",
            job,
            llm_provider=FakeMistral(payload=payload),
        )
        assert res.answer
        assert res.gate == "PASS"
        assert res.validation["generator"] == "llm"
        assert res.validation["provider"]  # identity recorded


# ---------------------------------------------------------------------------
# Form handling (mocked page controls only)
# ---------------------------------------------------------------------------


class _FakeLocator:
    def __init__(
        self,
        value: str = "",
        visible: bool = True,
        count: int = 1,
        select_ok: bool = True,
    ):
        self._value = value
        self._visible = visible
        self._count = count
        self._select_ok = select_ok
        self.filled_with: str | None = None

    def count(self):
        return self._count

    def is_visible(self):
        return self._visible

    def fill(self, text: str):
        self.filled_with = text
        self._value = text

    def input_value(self, timeout: int = 2000):
        return self._value

    def select_option(self, label: str | None = None, **kwargs):
        if not self._select_ok:
            raise RuntimeError("no matching option")
        self._value = label or ""


class TestFormHandling:
    def test_select_mismatch_must_block(self):
        loc = _FakeLocator(value="Choose...", select_ok=False)
        with pytest.raises(RuntimeError):
            loc.select_option(label="Nonexistent Option")
        # Value unchanged -> strict read-back fails.
        assert "Nonexistent Option" not in loc.input_value()

    def test_strict_readback_rejects_default(self):
        loc = _FakeLocator(value="Choose...")
        answer = "Senior Architect, Mars Division"
        ok = bool(loc.input_value()) and (
            answer[:40] in loc.input_value() or loc.input_value()[:40] in answer
        )
        assert ok is False

    def test_strict_readback_accepts_match(self):
        loc = _FakeLocator()
        loc.fill("Hello world, this is my answer.")
        answer = "Hello world, this is my answer."
        ok = bool(loc.input_value()) and (
            answer[:40] in loc.input_value() or loc.input_value()[:40] in answer
        )
        assert ok is True

    def test_scan_parser_marks_scope(self):
        import scripts.wellfound_live_dryrun as DRmod

        fields, scoped = DRmod._parse_scan_result(
            {"scoped": True, "controls": [{"tag": "textarea"}]}
        )
        assert scoped is True
        assert fields == [{"tag": "textarea"}]
        _, scoped2 = DRmod._parse_scan_result(
            {"scoped": False, "controls": [{"tag": "input"}]}
        )
        assert scoped2 is False


# ---------------------------------------------------------------------------
# Submission state + idempotency (no real submits)
# ---------------------------------------------------------------------------


class TestSubmissionState:
    def test_success_text_confirms(self):
        status, outcome, verified = APPLY.decide_submission_outcome(
            True, "application has been sent", False
        )
        assert (status, outcome, verified) == ("applied", "confirmed", True)

    def test_click_without_confirmation_is_unknown(self):
        # Regression: the Nixora `success_text: null` case must not read
        # as confirmed success, even with the dialog closed.
        status, outcome, verified = APPLY.decide_submission_outcome(True, None, False)
        assert status == "submit_unknown"
        assert outcome == "unknown"
        assert verified is False

    def test_click_with_open_dialog_is_unknown(self):
        status, outcome, verified = APPLY.decide_submission_outcome(True, None, True)
        assert (status, outcome, verified) == ("submit_unknown", "unknown", False)

    def test_no_click_is_failed(self):
        assert APPLY.decide_submission_outcome(False, None, True)[0] == "submit_failed"

    def test_graphql_alone_is_not_evidence(self):
        src = Path("scripts/wellfound_live_apply.py").read_text(encoding="utf-8")
        # Submission POST filter must not count generic graphql traffic.
        assert '("apply", "application")' in src
        assert '("apply", "application", "graphql")' not in src

    def test_canonical_url_idempotent(self):
        from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger

        canon = SQLiteAppliedJobsLogger._canonical_url
        a = canon("https://wellfound.com/jobs/123-backend?utm_source=x&utm_medium=y")
        b = canon("https://wellfound.com/jobs/123-backend/")
        c = canon("https://wellfound.com/jobs/123-backend")
        assert a == b == c
        assert "utm_source" not in a

    def test_review_mode_markers_present(self):
        src = Path("scripts/wellfound_live_dryrun.py").read_text(encoding="utf-8")
        assert "DRY_RUN = True" in src
        assert 'add_argument("--allow-submit"' not in src
