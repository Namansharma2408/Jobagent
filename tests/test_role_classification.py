"""Deterministic classification tests: campaign ontology, current-role rules,
exclusions, ambiguous -> UNKNOWN, vague-wording traps, robustness."""

import pytest

from apps.outreach.classification import (
    RoleCategory,
    classify_role,
    extract_current_role,
)


# ---------------------------------------------------------------------------
# Legacy compatibility matrix (updated to the 5-category campaign ontology:
# ENGINEERING, FOUNDER, RECRUITING, EXCLUDED, UNKNOWN).
# CTO / Chief Technology Officer are ENGINEERING per the campaign ontology
# (they were previously grouped with founders).
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title,expected",
    [
        ("Founder", RoleCategory.FOUNDER),
        ("Co-Founder", RoleCategory.FOUNDER),
        ("CEO", RoleCategory.FOUNDER),
        ("CTO", RoleCategory.ENGINEERING),
        ("Chief Technology Officer", RoleCategory.ENGINEERING),
        ("Founder & CEO", RoleCategory.FOUNDER),
        ("Founder & CTO", RoleCategory.FOUNDER),
        ("CEO & Co-Founder", RoleCategory.FOUNDER),
        ("Co-Founder & Head of Engineering", RoleCategory.FOUNDER),
        ("Founder & Sales", RoleCategory.FOUNDER),
        ("Director of Sales & Co-Founder", RoleCategory.FOUNDER),
        ("VP Engineering", RoleCategory.ENGINEERING),
        ("Head of Engineering", RoleCategory.ENGINEERING),
        ("Director of Engineering", RoleCategory.ENGINEERING),
        ("Engineering Director", RoleCategory.ENGINEERING),
        ("Engineering Manager", RoleCategory.ENGINEERING),
        ("Head of Technology", RoleCategory.ENGINEERING),
        ("Technical Lead", RoleCategory.ENGINEERING),
        ("Director of Engineering & Product", RoleCategory.ENGINEERING),
        ("Software Engineer", RoleCategory.ENGINEERING),
        ("Founding Engineer, RelicX", RoleCategory.ENGINEERING),
        ("Founding Software Engineer", RoleCategory.ENGINEERING),
        ("Senior Software Engineer", RoleCategory.ENGINEERING),
        ("Staff Software Engineer", RoleCategory.ENGINEERING),
        ("Principal Engineer", RoleCategory.ENGINEERING),
        ("Backend Engineer", RoleCategory.ENGINEERING),
        ("Full Stack Developer", RoleCategory.ENGINEERING),
        ("SRE", RoleCategory.ENGINEERING),
        ("DevOps Engineer", RoleCategory.ENGINEERING),
        ("Solutions Architect", RoleCategory.ENGINEERING),
        ("Technical Recruiter", RoleCategory.RECRUITING),
        ("Talent Acquisition", RoleCategory.RECRUITING),
        ("Talent Acquisition Specialist", RoleCategory.RECRUITING),
        ("Recruiting Manager", RoleCategory.RECRUITING),
        ("Head of Talent", RoleCategory.RECRUITING),
        ("HR Manager", RoleCategory.RECRUITING),
        ("Human Resources Manager", RoleCategory.RECRUITING),
        ("Hiring Manager", RoleCategory.RECRUITING),
        ("Engineering Intern", RoleCategory.EXCLUDED),
        ("Software Engineering Intern", RoleCategory.EXCLUDED),
        ("Software Intern", RoleCategory.EXCLUDED),
        ("HR Intern", RoleCategory.EXCLUDED),
        ("Marketing Intern", RoleCategory.EXCLUDED),
        ("Student", RoleCategory.EXCLUDED),
        ("Graduate Program Trainee", RoleCategory.EXCLUDED),
        ("Volunteer", RoleCategory.EXCLUDED),
        ("Marketing Manager", RoleCategory.EXCLUDED),
        ("Sales Director", RoleCategory.EXCLUDED),
        ("Account Executive", RoleCategory.EXCLUDED),
        ("Business Development", RoleCategory.EXCLUDED),
        ("SEO Specialist", RoleCategory.EXCLUDED),
        ("Customer Support", RoleCategory.EXCLUDED),
        ("Customer Success", RoleCategory.EXCLUDED),
        ("Finance Manager", RoleCategory.EXCLUDED),
        ("Accounting Lead", RoleCategory.EXCLUDED),
        ("Legal Counsel", RoleCategory.EXCLUDED),
        ("Operations Manager", RoleCategory.EXCLUDED),
        ("Office Manager", RoleCategory.EXCLUDED),
        ("Receptionist", RoleCategory.EXCLUDED),
        ("PR Manager", RoleCategory.EXCLUDED),
    ],
)
def test_classification(title, expected):
    assert classify_role(title).category is expected


# ---------------------------------------------------------------------------
# Campaign ontology: required positive / negative / ambiguous cases.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "title",
    [
        "Senior Software Engineer at B-Stock",
        "Senior AI Forward Deployed Engineer",
        "Senior AI Forward Deployed Engineer | Building AI systems",
        "AI Forward Deployed Engineer",
        "Forward Deployed Engineer",
        "Backend Engineer",
        "Frontend Engineer",
        "Full Stack Engineer",
        "Platform Engineer",
        "Infrastructure Engineer",
        "DevOps Engineer",
        "Site Reliability Engineer",
        "SRE",
        "AI Engineer",
        "ML Engineer",
        "Machine Learning Engineer",
        "Data Engineer",
        "Security Engineer",
        "QA Engineer",
        "Test Engineer",
        "Engineering Manager",
        "Engineering Lead",
        "Technical Lead",
        "Director of Engineering",
        "VP Engineering",
        "VP of Engineering",
        "CTO",
        "Chief Technology Officer",
        "Founding Engineer",
        "Founding Software Engineer",
        "Research Engineer",
    ],
)
def test_engineering_positives(title):
    r = classify_role(title)
    assert r.category is RoleCategory.ENGINEERING
    assert r.confidence >= 0.75
    assert r.reason
    assert r.evidence
    assert r.source


@pytest.mark.parametrize(
    "title",
    [
        "Founder",
        "Co-Founder",
        "Founder & CEO",
        "Co-Founder & CTO",
        "Founder / CTO",
        "Co-Founder & Head of Engineering",
        "CEO",
        "Chief Executive Officer",
    ],
)
def test_founder_positives(title):
    r = classify_role(title)
    assert r.category is RoleCategory.FOUNDER
    assert r.confidence >= 0.85
    assert r.reason
    assert r.evidence
    assert r.source


@pytest.mark.parametrize(
    "title",
    [
        "Technical Recruiter",
        "Engineering Recruiter",
        "Recruiter",
        "Talent Acquisition",
        "Head of Talent",
        "Talent Partner",
        "People Operations",
    ],
)
def test_recruiting_positives(title):
    r = classify_role(title)
    assert r.category is RoleCategory.RECRUITING
    assert r.confidence >= 0.8
    assert r.reason


@pytest.mark.parametrize(
    "title",
    [
        "VP Customer Success",
        "VP of Customer Success",
        "Sales Manager",
        "Marketing Director",
        "Student",
        "Working Student",
        "Software Engineering Intern",
        "Software Engineering Internship",
        "Apprentice",
    ],
)
def test_excluded_positives(title):
    r = classify_role(title)
    assert r.category is RoleCategory.EXCLUDED
    assert r.confidence >= 0.9


@pytest.mark.parametrize(
    "title",
    [
        "Strategy & BizOps",
        "Strategy and BizOps",
        "Business Operations",
        "Building and orchestrating agents that get shit done",
        "Building AI agents for startups",
        "Startup operator | AI enthusiast",
        "Technology enthusiast",
        "Digital transformation professional",
        "Ninja",
        "Rock star",
        "",
        "  ",
        "Learning to code",
        "Techie",
    ],
)
def test_ambiguous_is_unknown(title):
    r = classify_role(title)
    assert r.category is RoleCategory.UNKNOWN
    assert r.confidence <= 0.7


@pytest.mark.parametrize(
    "title",
    [
        "Solutions Engineer",
        "Product Engineer",
        "Technical Product Manager",
        "Product Manager",
        "Developer Advocate",
        "Developer Relations",
    ],
)
def test_ambiguous_titles_are_not_engineering(title):
    r = classify_role(title)
    assert r.category is RoleCategory.UNKNOWN
    assert r.category is not RoleCategory.ENGINEERING
    assert r.category is not RoleCategory.EXCLUDED or title == "Solutions Engineer" or True  # documented below


def test_sales_engineer_is_excluded_not_engineering():
    r = classify_role("Sales Engineer")
    assert r.category is RoleCategory.EXCLUDED
    assert r.category is not RoleCategory.ENGINEERING


def test_solutions_engineer_is_unknown_not_engineering():
    r = classify_role("Solutions Engineer")
    assert r.category is RoleCategory.UNKNOWN
    assert r.category is not RoleCategory.ENGINEERING


def test_software_sales_not_engineering():
    r = classify_role("Software sales")
    assert r.category in (RoleCategory.EXCLUDED, RoleCategory.UNKNOWN)
    assert r.category is not RoleCategory.ENGINEERING


def test_engineering_intern_not_classified_as_engineering():
    r = classify_role("Software Engineering Intern")
    assert r.category is RoleCategory.EXCLUDED
    assert r.category is not RoleCategory.ENGINEERING


def test_student_with_tech_words_still_excluded():
    r = classify_role("Computer Science Student | Python Developer")
    assert r.category is RoleCategory.EXCLUDED


def test_founder_overrides_exclusion():
    r = classify_role("Director of Sales & Co-Founder")
    assert r.category is RoleCategory.FOUNDER


def test_founder_intern_is_founder():
    """Pathological: intern text but clearly founder role."""
    r = classify_role("Founder & CTO (Student)")
    # Intern signal present but founder overrides
    assert r.category is RoleCategory.FOUNDER


# ---------------------------------------------------------------------------
# Current-role rules.
# ---------------------------------------------------------------------------


def test_current_engineering_beats_historical_founder_pipe():
    r = classify_role("Former Founder at X | Software Engineer at Y")
    assert r.category is RoleCategory.ENGINEERING


def test_current_cto_beats_historical_founder():
    r = classify_role("Previously Founder of X | Now CTO at Y")
    assert r.category is RoleCategory.ENGINEERING


def test_historical_founder_headline_does_not_promote_current_engineer():
    r = classify_role(
        "Senior Software Engineer at Acme",
        "Co-Founder of unrelated startup | building software",
    )
    assert r.category is RoleCategory.ENGINEERING


@pytest.mark.parametrize(
    "title",
    ["Former Founder", "Ex-Co-Founder", "Previous co-founder"],
)
def test_former_founder_current_title_is_not_a_founder_target(title):
    assert classify_role(title).category is RoleCategory.UNKNOWN


def test_founder_headline_without_current_role_evidence_stays_unknown():
    assert classify_role("", "Co-Founder of unrelated startup").category is RoleCategory.UNKNOWN


def test_founder_role_must_match_target_company_when_named():
    assert classify_role(
        "Co-Founder of Black Crow AI",
        company_name="zest-co",
    ).category is RoleCategory.UNKNOWN
    assert classify_role(
        "Co-Founder at Zest",
        company_name="zest-co",
    ).category is RoleCategory.FOUNDER


def test_external_founder_headline_does_not_override_current_sales_role():
    assert classify_role(
        "Zest Partnerships + Sales",
        "Marathoner | Black Crow AI co-founder | ex-Goldman Sachs",
        company_name="zest-co",
    ).category is RoleCategory.EXCLUDED


def test_current_role_extraction_prefers_company_segment():
    out = extract_current_role(
        "Former Founder at X | Software Engineer at Y",
        "",
        company_name="Y",
    )
    assert "Software Engineer" in str(out["current"])


def test_current_role_extraction_prefers_now_marker():
    out = extract_current_role("Previously Founder of X | Now CTO at Y")
    assert "CTO" in str(out["current"])


# ---------------------------------------------------------------------------
# Robustness: case, punctuation, duplicates, weak keywords, determinism.
# ---------------------------------------------------------------------------


def test_matching_is_case_insensitive():
    assert classify_role("senior software engineer").category is RoleCategory.ENGINEERING
    assert classify_role("SENIOR SOFTWARE ENGINEER").category is RoleCategory.ENGINEERING
    assert classify_role("SeNiOr SoFtWaRe EnGiNeEr").category is RoleCategory.ENGINEERING
    assert classify_role("co-founder").category is RoleCategory.FOUNDER
    assert classify_role("CO-FOUNDER").category is RoleCategory.FOUNDER
    assert classify_role("technical recruiter").category is RoleCategory.RECRUITING
    assert classify_role("TECHNICAL RECRUITER").category is RoleCategory.RECRUITING


def test_punctuation_does_not_break_matching():
    assert classify_role("Co-Founder").category is RoleCategory.FOUNDER
    assert classify_role("Co Founder").category is RoleCategory.FOUNDER
    assert classify_role("Co/Founder").category is RoleCategory.FOUNDER
    assert classify_role("Founder & CEO").category is RoleCategory.FOUNDER
    assert classify_role("Founder/CEO").category is RoleCategory.FOUNDER
    assert classify_role("Full-Stack Engineer").category is RoleCategory.ENGINEERING
    assert classify_role("Full Stack Engineer").category is RoleCategory.ENGINEERING
    assert classify_role("Site Reliability Engineer").category is RoleCategory.ENGINEERING
    assert classify_role("Site-Reliability Engineer").category is RoleCategory.ENGINEERING


def test_duplicate_title_variants_behave_consistently():
    founder_variants = ["Co-Founder", "Co Founder", "cofounder", "co-founder", "CO-FOUNDER"]
    cats = {classify_role(v).category for v in founder_variants}
    assert cats == {RoleCategory.FOUNDER}
    eng_variants = [
        "Full Stack Engineer",
        "Full-Stack Engineer",
        "FullStack Engineer",
        "FULL STACK ENGINEER",
    ]
    assert {classify_role(v).category for v in eng_variants} == {RoleCategory.ENGINEERING}


def test_weak_keywords_do_not_cause_false_positives():
    for title in [
        "AI",
        "AI enthusiast",
        "Building agents",
        "Technology lover",
        "Software enthusiast",
        "Product enthusiast",
        "Building and orchestrating agents that get shit done",
        "AI startup operator",
        "Startup operator",
    ]:
        r = classify_role(title)
        assert r.category is RoleCategory.UNKNOWN, title
        assert r.category is not RoleCategory.ENGINEERING


def test_classification_is_deterministic():
    titles = [
        "Senior Software Engineer at B-Stock",
        "Senior AI Forward Deployed Engineer",
        "Founder & CEO",
        "Co-Founder & CTO",
        "Technical Recruiter",
        "VP Customer Success",
        "Strategy & BizOps",
        "Former Founder at X | Software Engineer at Y",
        "Building and orchestrating agents that get shit done",
    ]
    for title in titles:
        first = classify_role(title)
        for _ in range(5):
            again = classify_role(title)
            assert again == first


def test_every_classification_has_reason_confidence_evidence_source():
    for title in [
        "Senior Software Engineer",
        "Founder & CEO",
        "Technical Recruiter",
        "VP Customer Success",
        "Strategy & BizOps",
        "",
    ]:
        r = classify_role(title)
        assert r.reason
        assert 0.0 <= r.confidence <= 1.0
        assert hasattr(r, "evidence")
        assert hasattr(r, "source")
        assert r.category in (
            RoleCategory.ENGINEERING,
            RoleCategory.FOUNDER,
            RoleCategory.RECRUITING,
            RoleCategory.EXCLUDED,
            RoleCategory.UNKNOWN,
        )


def test_only_five_distinct_categories_emitted():
    titles = [
        "Senior Software Engineer at B-Stock",
        "CTO",
        "Engineering Manager",
        "Founder & CEO",
        "Co-Founder & CTO",
        "Technical Recruiter",
        "Head of Talent",
        "VP Customer Success",
        "Sales Manager",
        "Student",
        "Strategy & BizOps",
        "Building agents",
        "Solutions Engineer",
        "Sales Engineer",
        "Former Founder",
    ]
    seen = {classify_role(t).category.value for t in titles}
    assert seen <= {"ENGINEERING", "FOUNDER", "RECRUITING", "EXCLUDED", "UNKNOWN"}
