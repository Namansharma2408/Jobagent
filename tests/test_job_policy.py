"""Job selection policy: level, years, geography, language, terms, fit."""

from __future__ import annotations

import pytest

from apps.applications import job_policy as jp

SETTINGS = dict(jp._DEFAULTS)
GOOD_FIT = {"score": 0.7, "band": "strong", "years_required": 2, "missing_required": []}


def decide(title="Software Engineer", location="Bengaluru, Karnataka, India", jd="", fit=None):
    return jp.evaluate(title=title, location=location, jd_text=jd, fit=fit or GOOD_FIT, settings=SETTINGS)


@pytest.mark.parametrize("title", [
    "Senior Software Engineer", "Sr. Backend Developer", "Staff Engineer", "Tech Lead - AI",
    "Principal Engineer", "AI Architect", "Engineering Manager", "Head of AI", "Chief Technology Officer",
])
def test_titles_above_level_are_skipped(title):
    assert decide(title=title).code == "SELECT_TITLE_LEVEL"


@pytest.mark.parametrize("title", [
    "Member of Technical Staff", "Software Developer", "AI Engineer", "Forward Deployed Engineer",
    "Backend Developer (Python)", "Frontend Engineer", "SDE I",
])
def test_target_titles_pass(title):
    assert not decide(title=title).skip


def test_years_above_five_skipped_three_to_five_kept():
    assert decide(fit={**GOOD_FIT, "years_required": 6}).code == "SELECT_TOO_SENIOR"
    assert not decide(fit={**GOOD_FIT, "years_required": 5}).skip
    assert not decide(fit={**GOOD_FIT, "years_required": 3}).skip


def test_fit_floor_is_lower_for_junior_jobs():
    low = {"score": 0.45, "band": "possible", "missing_required": []}
    assert not decide(fit={**low, "years_required": 1}).skip
    assert not decide(fit={**low, "years_required": None}).skip
    assert decide(fit={**low, "years_required": 3}).code == "SELECT_LOW_FIT"
    assert decide(fit={**low, "score": 0.3, "years_required": 1}).code == "SELECT_LOW_FIT"


@pytest.mark.parametrize("location", [
    "India", "Bengaluru, Karnataka, India (Hybrid)", "Gurugram, Haryana", "Pune (On-site)", "Remote", "",
])
def test_india_and_unknown_locations_pass(location):
    assert not decide(location=location).skip


def test_foreign_onsite_needs_sponsorship():
    assert decide(location="London, England, United Kingdom (On-site)", jd="Great team.").code == "SELECT_GEOGRAPHY"
    assert not decide(location="Toronto, Ontario, Canada", jd="Visa sponsorship is available for this role.").skip
    # Sponsorship only counts in the sponsor countries.
    assert decide(location="Berlin, Germany (On-site)", jd="Visa sponsorship is available.").code == "SELECT_GEOGRAPHY"


def test_foreign_remote_passes_unless_restricted():
    assert not decide(location="United States (Remote)", jd="Fully remote team; we hire worldwide.").skip
    assert not decide(location="Remote", jd="Fully remote team.").skip
    # Remote inside one foreign country is not reachable from India.
    assert decide(location="United States (Remote)", jd="Fully remote team.").code == "SELECT_GEOGRAPHY"
    # A JD that merely mentions remote work does not make an onsite job remote.
    assert decide(location="San Francisco, CA", jd="Remote-friendly culture, office in SF.").code == "SELECT_GEOGRAPHY"
    restricted = "Remote. Candidates must be authorized to work in the US without sponsorship."
    assert decide(location="United States (Remote)", jd=restricted).code == "SELECT_GEOGRAPHY"
    assert decide(location="Canada (Remote)", jd="We are unable to sponsor visas.").code == "SELECT_GEOGRAPHY"


def test_required_foreign_language_is_skipped():
    assert decide(jd="Requirements: fluent German and Python.").code == "SELECT_LANGUAGE"
    assert decide(jd="French is mandatory for this client-facing role.").code == "SELECT_LANGUAGE"
    assert not decide(jd="Strong English communication skills and Python.").skip


def test_non_english_posting_is_skipped():
    german = ("Wir suchen eine erfahrene Entwicklerin oder einen erfahrenen Entwickler. Ihre Aufgaben umfassen "
              "Entwicklung, Betrieb und Weiterentwicklung unserer Plattform. ") * 5
    assert decide(jd=german).code == "SELECT_LANGUAGE"


@pytest.mark.parametrize("jd", [
    "This is an unpaid internship for six months.",
    "Commission-only role with uncapped earnings.",
    "Candidates must pay a registration fee of Rs 2000.",
    "A refundable security deposit is collected at joining.",
])
def test_bad_terms_are_skipped(jd):
    assert decide(jd=jd).code == "SELECT_BAD_TERMS"


@pytest.mark.parametrize("jd", [
    "We never charge a placement fee to candidates.",
    "Benefits: paid and unpaid leave, insurance.",
    "Rotational shifts and a 2-year service agreement apply.",
])
def test_negated_terms_bonds_and_shifts_are_fine(jd):
    assert not decide(jd=jd).skip


def test_policy_can_be_disabled():
    off = {**SETTINGS, "enabled": False}
    assert not jp.evaluate(title="Senior Staff Architect", fit=GOOD_FIT, settings=off).skip


def test_agent_uses_policy(monkeypatch):
    from types import SimpleNamespace

    from apps.applications.application import DeterministicApplicationAgent

    agent = DeterministicApplicationAgent.__new__(DeterministicApplicationAgent)
    agent._result = lambda status, note: SimpleNamespace(status=status, note=note)
    agent._current_job = SimpleNamespace(title="Senior Engineer", location="India")
    agent._resolved_job_header = ("Senior Engineer", "Acme")
    agent._jd_text = ""
    agent.resume_choice = SimpleNamespace(fit={"score": 0.9, "band": "strong"}, reason="tailored")
    result = agent._selection_decision()
    assert result.status == "skipped" and "SELECT_TITLE_LEVEL" in result.note


@pytest.mark.parametrize("location,country", [
    ("IN / Remote (IN)", "India"), ("San Francisco, CA, US", "United States"), ("London, England, GB", "United Kingdom"),
    ("Remote", None), ("Worldwide", None), ("Berlin, Germany", "other"), ("Palo Alto, CA", "United States"),
    ("Mumbai, MH, IN", "India"),
])
def test_job_country(location, country):
    assert jp.job_country(location) == country


def test_remote_inside_another_country_is_skipped():
    assert decide(location="KE / Remote (KE)").code == "SELECT_GEOGRAPHY"
    assert not decide(location="IN / Remote (IN)").skip


@pytest.mark.parametrize("title", [
    "User Researcher", "Complaints Analyst III", "Associate General Counsel, EU Legal",
    "Forward Deployed Construction Engineer (Spain)", "Product Designer", "Sales Executive", "Customer Support",
])
def test_off_target_titles_are_skipped(title):
    assert decide(title=title).code in {"SELECT_ROLE_FAMILY", "SELECT_TITLE_LEVEL"}


def test_research_engineer_is_kept():
    assert not decide(title="Research Engineer, Benchmarks").skip


def test_language_words_need_capitals():
    assert not decide(jd="Strong attention to detail and polish in the UI.").skip


def test_training_fee_needs_an_amount():
    assert not decide(jd="You will reduce model training fees and compute cost.").skip
    assert decide(jd="Training fee of Rs 5000 is charged.").code == "SELECT_BAD_TERMS"
