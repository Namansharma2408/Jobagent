"""The deterministic score and its explanation."""

from __future__ import annotations

from apps.outreach.discovery.roles import classify_role
from apps.outreach.discovery.scoring import score_profile


def _score(title, **kwargs):
    classification = classify_role(title, company_name=kwargs.pop("company", ""))
    return score_profile(classification, headline=title, **kwargs)


def test_a_technical_recruiter_scores_the_recruiter_bonus():
    result = _score("Technical Recruiter")
    assert result.breakdown["family_recruiter"] == 40
    assert result.score >= 40
    assert result.is_qualified


def test_an_hr_leader_scores_the_hr_bonus():
    result = _score("Head of People")
    assert result.breakdown["family_hr_people"] == 30


def test_a_founder_scores_the_executive_bonus():
    result = _score("Founder")
    assert result.breakdown["family_executive"] == 30


def test_a_hiring_manager_scores_the_hiring_manager_bonus():
    result = _score("Hiring Manager")
    assert result.breakdown["family_hiring_manager"] == 25


def test_a_director_scores_the_leadership_bonus():
    result = _score("Engineering Director")
    assert result.breakdown["family_leadership"] == 20


def test_an_individual_contributor_is_penalised():
    result = _score("Software Engineer")
    assert result.breakdown["family_individual_contributor"] == -40
    assert result.score < 0
    assert not result.is_qualified


def test_an_intern_is_penalised():
    result = _score("Software Engineering Intern")
    assert result.breakdown["family_junior"] == -30


def test_an_unknown_profile_gets_the_no_evidence_penalty():
    result = _score("Consultant")
    assert result.breakdown["no_evidence"] == -20
    assert result.rejection_reasons


def test_synonymous_titles_are_not_counted_twice():
    """One family contributes once, however many phrases match."""
    result = _score("Head of Talent Acquisition")
    assert result.breakdown["family_recruiter"] == 40
    assert result.breakdown.get("family_leadership", 0) == 0
    assert sum(
        value
        for key, value in result.breakdown.items()
        if key.startswith("family_")
    ) == 40


def test_a_relevant_company_context_adds_the_context_bonus():
    without = _score("Technical Recruiter")
    with_context = _score("Technical Recruiter", company_context=True)
    assert with_context.score == without.score + 15
    assert with_context.breakdown["company_context"] == 15


def test_hiring_evidence_needs_an_independent_phrase():
    """The same words are never counted twice."""
    same_words = _score("Technical Recruiter", hiring_evidence=True)
    assert "hiring_evidence" not in same_words.breakdown

    independent = _score("Technical Recruiter | Hiring Top Tech Talent", hiring_evidence=True)
    assert independent.breakdown["hiring_evidence"] == 10


def test_hiring_evidence_without_a_phrase_is_withheld():
    result = _score("Technical Recruiter", hiring_evidence=True)
    assert "hiring_evidence_without_explicit_phrase" in result.rejection_reasons


def test_a_founder_is_not_assumed_to_hire():
    """A founder gets the executive bonus, but no hiring bonus."""
    result = _score("Founder", hiring_evidence=True)
    assert result.breakdown["family_executive"] == 30
    assert "hiring_evidence" not in result.breakdown


def test_the_score_is_explainable():
    result = _score("Head of Talent Acquisition", company_context=True)
    payload = result.to_dict()
    assert payload["breakdown"]["family_recruiter"] == 40
    assert payload["matched_keywords"]
    assert payload["evidence"]["families"]
    assert payload["confidence"] > 0.8
