"""Role classification: Priority A/B/C, the exclusions and the guards."""

from __future__ import annotations

import pytest

from apps.outreach.discovery.roles import (
    CATEGORY_DECISION_MAKER,
    CATEGORY_EXCLUDED,
    CATEGORY_FOUNDER,
    CATEGORY_RECRUITER,
    CATEGORY_UNCLASSIFIED,
    classify_role,
    rules_from_config,
)


# ---------------------------------------------------------------------------
# Priority A - recruiters and HR
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Technical Recruiter",
        "Senior Technical Recruiter",
        "Corporate Recruiter",
        "Technical Recruiting Manager",
        "Recruiting Manager",
        "Talent Acquisition Specialist",
        "Talent Acquisition Partner",
        "Senior Talent Acquisition Partner",
        "Talent Acquisition Manager",
        "Head of Talent Acquisition",
        "Director of Talent Acquisition",
        "Recruiting Lead",
        "Head of Recruitment",
        "HR Manager",
        "HR Business Partner",
        "Human Resources Director",
        "People Operations Manager",
        "Head of People",
        "VP of People",
        "Chief Human Resources Officer",
    ],
)
def test_priority_a_titles_are_recruiters_or_hr(title):
    result = classify_role(title)
    assert result.category in {CATEGORY_RECRUITER, CATEGORY_FOUNDER}
    assert result.is_qualified
    assert result.matched_keywords


# ---------------------------------------------------------------------------
# Priority B - founders and business leaders
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Founder",
        "Co-Founder",
        "Startup Founder",
        "CEO",
        "Chief Executive Officer",
        "Managing Director",
        "Owner",
        "President",
        "Managing Partner",
        "CTO",
        "Chief Technology Officer",
        "VP Engineering",
        "Engineering Director",
        "Head of Engineering",
        "Technical Director",
        "Hiring Manager",
        "Department Head",
        "Business Unit Head",
    ],
)
def test_priority_b_titles_are_founders_or_leaders(title):
    result = classify_role(title)
    assert result.is_qualified
    assert result.category in {CATEGORY_FOUNDER, CATEGORY_DECISION_MAKER}


def test_a_technical_term_does_not_exclude_a_leader():
    """The brief is explicit: a technical word never disqualifies."""
    for title in ("CTO", "Engineering Director", "Technical Director", "VP Engineering"):
        result = classify_role(title)
        assert result.category != CATEGORY_EXCLUDED
        assert result.is_qualified


def test_a_technical_recruiting_manager_stays_eligible():
    result = classify_role("Technical Recruiting Manager")
    assert result.is_qualified
    assert result.category == CATEGORY_RECRUITER


# ---------------------------------------------------------------------------
# Priority C - other decision-makers
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Workforce Planning Manager",
        "Recruitment Operations Manager",
        "University Recruiting Manager",
        "Early Careers Recruiting Manager",
        "Staffing Agency Owner",
        "Staffing Director",
        "People and Culture Director",
    ],
)
def test_priority_c_titles_are_decision_makers(title):
    result = classify_role(title)
    assert result.is_qualified
    assert result.category == CATEGORY_DECISION_MAKER


def test_delivery_director_needs_a_recruitment_firm():
    without = classify_role("Delivery Director")
    assert without.category == CATEGORY_UNCLASSIFIED

    with_firm = classify_role("Delivery Director", company_name="Acme Staffing Ltd")
    assert with_firm.category == CATEGORY_DECISION_MAKER
    assert with_firm.is_qualified


# ---------------------------------------------------------------------------
# Exclusions
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Software Engineer",
        "Backend Engineer",
        "Frontend Engineer",
        "Full-Stack Developer",
        "Data Engineer",
        "QA Engineer",
        "Individual Contributor",
        "Senior Software Engineer",
    ],
)
def test_individual_contributors_are_excluded(title):
    result = classify_role(title)
    assert result.category == CATEGORY_EXCLUDED
    assert not result.is_qualified
    assert result.rejection_reasons


@pytest.mark.parametrize("title", ["Intern", "Software Engineering Intern", "Student", "Junior Analyst"])
def test_students_and_interns_are_excluded(title):
    result = classify_role(title)
    assert result.category == CATEGORY_EXCLUDED


def test_a_junior_role_is_excluded_even_with_a_positive_phrase():
    result = classify_role("Technical Recruiter Intern")
    assert result.category == CATEGORY_EXCLUDED


def test_a_founder_phrase_is_not_a_role():
    result = classify_role("Founder Mode")
    assert result.category == CATEGORY_UNCLASSIFIED


def test_a_missing_title_is_unclassified():
    result = classify_role("")
    assert result.category == CATEGORY_UNCLASSIFIED
    assert result.rejection_reasons == ["missing_title"]


def test_a_link_label_is_not_a_title():
    result = classify_role("Connect")
    assert result.category == CATEGORY_UNCLASSIFIED


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def test_rules_can_be_replaced_from_the_configuration():
    rules = rules_from_config(
        [
            {
                "label": "only_astronaut",
                "category": CATEGORY_DECISION_MAKER,
                "family": "hiring_manager",
                "phrases": ["Chief Astronaut"],
            }
        ]
    )
    result = classify_role("Chief Astronaut", rules=rules)
    assert result.category == CATEGORY_DECISION_MAKER
    # The built-in rules are gone: a recruiter is no longer classified.
    assert classify_role("Technical Recruiter", rules=rules).category == CATEGORY_UNCLASSIFIED


def test_a_malformed_rule_is_ignored():
    rules = rules_from_config([{"label": "", "phrases": []}, "not-a-rule"])
    from apps.outreach.discovery.roles import DEFAULT_RULES

    assert rules == DEFAULT_RULES


def test_the_classification_is_explainable():
    result = classify_role("Head of Talent Acquisition")
    payload = result.to_dict()
    assert payload["category"] == CATEGORY_RECRUITER
    assert payload["matched_keywords"]
    assert payload["evidence"]["rule"]
    assert payload["confidence"] > 0.8
