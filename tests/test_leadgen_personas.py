"""Persona classification: tiers, the "manager" trap and unicode titles."""

from __future__ import annotations

import pytest

from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    PERSONA_UNCLASSIFIED,
)
from apps.leadgen.personas import (
    classify_title,
    normalize_person_name,
    split_name,
)


TIER_A_TITLES = [
    "Engineering Manager",
    "Software Engineering Manager",
    "Senior Engineering Manager",
    "Director of Engineering",
    "Head of Engineering",
    "VP of Engineering",
    "VP Engineering",
    "Chief Technology Officer",
    "CTO",
    "Technical Lead",
    "Lead Software Engineer",
    "Engineering Team Lead",
    "Head of Software Development",
    "Development Manager",
    "Technical Hiring Manager",
]

TIER_B_TITLES = [
    "Technical Recruiter",
    "Senior Technical Recruiter",
    "Technical Talent Acquisition Partner",
    "Technical Talent Acquisition Manager",
    "IT Recruiter",
    "Engineering Recruiter",
    "Technical Recruitment Lead",
    "Talent Acquisition Partner - Engineering",
    "Technical Recruitment Manager",
    "Talent Acquisition Lead",
]

TIER_C_TITLES = [
    "Founder",
    "Co-Founder",
    "Technical Co-Founder",
    "CEO",
    "VP of Technology",
    "Head of Technology",
    "Director of Software Development",
]


@pytest.mark.parametrize("title", TIER_A_TITLES)
def test_tier_a_titles_are_classified(title):
    result = classify_title(title)
    assert result.persona == PERSONA_TIER_A, f"{title} -> {result.persona}"
    assert result.influence > 0.5
    assert result.evidence["method"] == "title_match"


@pytest.mark.parametrize("title", TIER_B_TITLES)
def test_tier_b_titles_are_classified(title):
    result = classify_title(title)
    assert result.persona == PERSONA_TIER_B, f"{title} -> {result.persona}"
    assert result.hiring_relevance == "recruiting_influence"


@pytest.mark.parametrize("title", TIER_C_TITLES)
def test_tier_c_titles_are_classified(title):
    result = classify_title(title)
    assert result.persona == PERSONA_TIER_C, f"{title} -> {result.persona}"
    # Tier C is conditional: it must document the conditionality.
    assert result.evidence.get("conditional_on")


@pytest.mark.parametrize(
    "title",
    [
        "Product Manager",
        "Project Manager",
        "Marketing Manager",
        "Office Manager",
        "HR Business Partner",
        "Recruiter",
        "Talent Acquisition Specialist",
        "Senior Software Engineer",
        "Data Analyst",
        "Account Executive",
    ],
)
def test_non_persona_titles_are_not_promoted(title):
    result = classify_title(title)
    assert result.persona == PERSONA_UNCLASSIFIED, f"{title} -> {result.persona}"
    assert result.influence == 0.0


def test_manager_word_alone_is_not_a_persona():
    result = classify_title("Engineering Program Manager")
    assert result.persona == PERSONA_UNCLASSIFIED
    assert result.needs_review is True


def test_adjacent_titles_are_queued_for_review():
    result = classify_title("Engineering Program Manager")
    assert result.needs_review is True
    assert result.review_reason == "no_persona_match"


def test_historical_titles_are_flagged():
    result = classify_title("Former Engineering Manager")
    assert result.persona == PERSONA_TIER_A
    assert result.is_historical is True
    assert result.needs_review is True
    assert result.review_reason == "historical_title"
    assert result.confidence < 0.5


def test_missing_title_is_a_review_case():
    result = classify_title("")
    assert result.persona == PERSONA_UNCLASSIFIED
    assert result.review_reason == "missing_title"


def test_unicode_titles_are_classified():
    result = classify_title("Directeur d'Ingénierie")
    # "directeur" is not an English persona keyword: the record must go
    # to review rather than being guessed into a persona.
    assert result.persona == PERSONA_UNCLASSIFIED
    assert result.needs_review is True


def test_case_and_punctuation_insensitive_matching():
    lower = classify_title("engineering manager")
    upper = classify_title("ENGINEERING MANAGER")
    dotted = classify_title("Engineering  Manager, ")
    assert lower.persona == upper.persona == dotted.persona == PERSONA_TIER_A


def test_name_normalization_and_split():
    assert normalize_person_name("José  Ángel-García") == "jose angel garcia"
    assert split_name("Ada Lovelace") == ("Ada", "Lovelace")
    assert split_name("Ada") == ("Ada", None)
    assert split_name("") == (None, None)


def test_seniority_is_derived():
    assert classify_title("Senior Engineering Manager").seniority in ("manager", "senior")
    assert classify_title("VP of Engineering").seniority == "vp"
    assert classify_title("Chief Technology Officer").seniority == "c_level"
    assert classify_title("Founder").seniority == "founder"


# -- precision guards (added after a real-data pilot) ---------------------


def test_a_business_development_manager_is_not_a_technical_hiring_manager():
    result = classify_title("Business Development Manager at Stork Labs")
    assert result.persona == PERSONA_UNCLASSIFIED
    assert result.review_reason == "non_technical_domain"


def test_a_product_development_manager_is_not_a_technical_hiring_manager():
    assert classify_title("Product Development Manager").persona == PERSONA_UNCLASSIFIED


def test_a_real_development_manager_is_still_tier_a():
    assert classify_title("Development Manager").persona == PERSONA_TIER_A
    assert (
        classify_title("Software Development Manager").persona == PERSONA_TIER_A
    )


def test_a_sales_manager_is_not_a_technical_hiring_manager():
    assert classify_title("Sales Manager").persona == PERSONA_UNCLASSIFIED
    assert classify_title("Marketing Manager").persona == PERSONA_UNCLASSIFIED


def test_a_chief_of_staff_to_the_ceo_is_not_the_ceo():
    result = classify_title("Chief of Staff to CEO at Snappy")
    assert result.persona == PERSONA_UNCLASSIFIED
    assert result.review_reason == "title_names_another_role"


def test_founder_mode_is_not_a_role():
    assert classify_title("Founder Mode @ Nascent Materials").persona == PERSONA_UNCLASSIFIED


def test_an_exited_founder_is_historical():
    result = classify_title("Exited Founder")
    assert result.is_historical is True
    assert result.needs_review is True


def test_a_former_cto_is_historical():
    result = classify_title("Applying AI in Government - Former HHS CTO, USDS")
    assert result.is_historical is True
    assert result.needs_review is True
