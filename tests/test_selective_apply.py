"""Selective LinkedIn application: fit gate and plan-before-typing gate."""

from __future__ import annotations

from types import SimpleNamespace

from apps.applications.application import DeterministicApplicationAgent
from apps.forms.models import FieldKind, FormOption, Resolution, ResolutionSource


def _agent(resolutions: dict[str, str | None]):
    agent = DeterministicApplicationAgent.__new__(DeterministicApplicationAgent)

    def resolve(field):
        answer = resolutions.get(field.question)
        return Resolution(answer, ResolutionSource.PROFILE if answer else ResolutionSource.NONE, 1.0 if answer else 0.0)

    agent.form_engine = SimpleNamespace(runner=SimpleNamespace(_resolve_with_pipeline=resolve))
    agent._result = lambda status, note: SimpleNamespace(status=status, note=note)
    return agent


def _field(question, kind=FieldKind.TEXT, required=True, value="", checked=False, options=()):
    return SimpleNamespace(question=question, kind=kind, required=required, value=value,
                           checked=checked, options=list(options))


def test_plan_blocks_only_required_empty_unanswerable_fields():
    agent = _agent({"Years with Python?": "3"})
    snapshot = SimpleNamespace(fields=[
        _field("Years with Python?"),
        _field("Years with Java?"),                       # unanswerable -> blocks
        _field("Email", value="prefilled@example.com"),   # already filled
        _field("Hobbies", required=False),                # optional
        _field("Sponsorship?", kind=FieldKind.RADIO, options=[FormOption("y", "Yes", selected=True)]),
    ])
    assert [f.question for f in agent._plan_unanswerable(snapshot)] == ["Years with Java?"]


def test_placeholder_select_counts_as_empty():
    assert DeterministicApplicationAgent._field_is_empty(_field("Q", kind=FieldKind.SELECT, value="Select an option"))
    assert not DeterministicApplicationAgent._field_is_empty(_field("Q", kind=FieldKind.SELECT, value="India"))


def test_selection_skips_low_fit_and_missing_jd(monkeypatch):
    agent = _agent({})
    agent.resume_choice = SimpleNamespace(fit={"score": 0.2, "band": "low", "reasons": ["x"], "missing_required": ["AWS"]},
                                          reason="fit 0.20 below 0.4")
    result = agent._selection_decision()
    assert result.status == "skipped" and "SELECT_LOW_FIT" in result.note
    agent.resume_choice = SimpleNamespace(fit={"score": 0.9}, reason="job description missing or too short")
    assert "SELECT_NO_JD" in agent._selection_decision().note
    agent.resume_choice = SimpleNamespace(fit={"score": 0.8, "band": "strong"}, reason="tailored")
    assert agent._selection_decision() is None


def test_selection_can_be_disabled(monkeypatch):
    import apps.application_intelligence.resume.latex_tailor as lt

    monkeypatch.setattr(lt, "load_settings", lambda: {"select_jobs_by_fit": False})
    agent = _agent({})
    agent.resume_choice = SimpleNamespace(fit={"score": 0.0}, reason="low")
    assert agent._selection_decision() is None


def test_search_link_choice_skips_card_chrome_live_shape():
    """Live /jobs/search-results/ layout (2026-11-28): chrome links precede the title."""
    from apps.jobboards.search import _best_link_per_job

    links = [
        {"href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4462509397&", "text": "More"},
        {"href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4462509397&", "text": "Hybrid"},
        {"href": "https://www.linkedin.com/jobs/view/4462509397/?trackingId=x", "text": "Full Stack Developer"},
        {"href": "https://www.linkedin.com/jobs/search-results/?currentJobId=4462509397&", "text": "Show all"},
        {"href": "https://www.linkedin.com/jobs/search-results/?currentJobId=111&", "text": "More"},
    ]
    picked = _best_link_per_job(links)
    assert [p["text"] for p in picked] == ["Full Stack Developer"]


def test_component_card_parsing_live_shape():
    from apps.jobboards.search import _card_to_job, _parse_component_card

    text = ("Selected, Full Stack Developer (Verified job)\nFull Stack Developer \n\nDeloitte\n\n"
            "Bengaluru (Hybrid)\n\nActively reviewing applicants\n\nEasy Apply")
    card = _parse_component_card("4462509397", text)
    assert (card["title"], card["company"], card["location"]) == ("Full Stack Developer", "Deloitte", "Bengaluru (Hybrid)")
    job = _card_to_job(card, "software engineer")
    assert job.job_id == "4462509397" and job.title == "Full Stack Developer" and job.list_easy_apply
    single = _parse_component_card("1", "Fullstack Developer\n\nVenxr\n\nMumbai (Hybrid)\n\nPosted 2 days ago")
    assert single["company"] == "Venxr"


def test_success_toast_is_not_a_validation_error():
    from apps.applications.application import DeterministicApplicationAgent as A

    assert not A._looks_like_error("Resume uploaded successfully")
    assert not A._looks_like_error("Saved")
    assert A._looks_like_error("Please enter a valid answer")
    assert A._looks_like_error("Enter a whole number between 0 and 99")
    assert A._looks_like_error("Upload failed: file too large")
    assert A._looks_like_error("This field is required")


def test_validation_stop_discards_and_reports(monkeypatch):
    agent = DeterministicApplicationAgent.__new__(DeterministicApplicationAgent)
    calls = []
    monkeypatch.setattr(agent, "_inline_form_errors", lambda: ["Enter a whole number between 0 and 99"], raising=False)
    monkeypatch.setattr(agent, "_discard_application", lambda: calls.append("discard"), raising=False)
    monkeypatch.setattr(agent, "_record_intelligence_outcome", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(agent, "_result", lambda status, msg: SimpleNamespace(status=status, message=msg), raising=False)
    result = agent._validation_stop("before Review")
    assert calls == ["discard"]
    assert result.status == "needs_review" and "FORM_VALIDATION_ERROR" in result.message

    monkeypatch.setattr(agent, "_inline_form_errors", lambda: [], raising=False)
    assert agent._validation_stop("before Review") is None


def test_linkedin_choice_questions_count_as_required():
    """Live 2026-11-28: an unmarked required radio stalled Review."""
    agent = _agent({})
    agent.page = SimpleNamespace(url="https://www.linkedin.com/jobs/view/1/")
    commute = _field("Are you comfortable commuting to this job's location?", kind=FieldKind.RADIO,
                     required=False, options=[FormOption("y", "Yes"), FormOption("n", "No")])
    optional_choice = _field("Pronouns (optional)", kind=FieldKind.SELECT, required=False, value="Select an option")
    optional_text = _field("Enter city or location", required=False)
    snapshot = SimpleNamespace(fields=[commute, optional_choice, optional_text])
    assert [f.question for f in agent._plan_unanswerable(snapshot)] == [commute.question]
    agent.page = SimpleNamespace(url="https://boards.greenhouse.io/acme/jobs/1")
    assert agent._plan_unanswerable(snapshot) == []
