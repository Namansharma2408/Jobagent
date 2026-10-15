"""Regression tests for LinkedIn People outreach classification/ranking fixes.

Covers the dry-run examples: CTO-in-headline, engineering leadership,
founding engineer elevation, curriculum-developer veto, historical-role
protection, and deterministic ranking order. All deterministic, no network.
"""

from apps.outreach.classification import RoleCategory, classify_role
from apps.outreach.ranking import rank_candidates, rank_score


def _rec(name, title, headline="", company="Acme", url=None):
    return {
        "name": name,
        "profile_url": url or f"https://www.linkedin.com/in/{name}/",
        "title": title,
        "headline": headline,
        "company_name": company,
    }


# A. "Building Stork | CTO" must not be UNKNOWN.
def test_building_stork_cto_is_leadership():
    r = classify_role("Building Stork | CTO", "", "Stork")
    assert r.category is not RoleCategory.UNKNOWN
    assert r.category is RoleCategory.ENGINEERING
    assert any(s in r.signals for s in ("CTO", "ENGINEERING_LEADERSHIP"))
    assert r.confidence >= 0.85
    assert r.reason


def test_truncated_title_with_cto_headline_fallback():
    # Parser may yield title="Building Stork" with full headline intact.
    r = classify_role("Building Stork", "Building Stork | CTO", "Stork")
    assert r.category is RoleCategory.ENGINEERING
    assert "CTO" in r.signals
    assert r.confidence >= 0.85


# B. Co-Founder & CTO -> FOUNDER with technical-founder/CTO signal.
def test_cofounder_cto_is_technical_founder():
    r = classify_role("Co-Founder & CTO @ Stork", "", "Stork")
    assert r.category is RoleCategory.FOUNDER
    assert any(s in r.signals for s in ("TECHNICAL_FOUNDER", "CTO"))


# C. CTO @ Stork -> technical leadership, high confidence.
def test_cto_at_company_is_leadership():
    r = classify_role("CTO @ Stork", "", "Stork")
    assert r.category is RoleCategory.ENGINEERING
    assert "CTO" in r.signals
    assert r.confidence >= 0.85


# D. Engineering Leader -> ENGINEERING + leadership signal.
def test_engineering_leader_is_leadership():
    r = classify_role("Engineering Leader @ Rewst", "", "Rewst")
    assert r.category is RoleCategory.ENGINEERING
    assert "ENGINEERING_LEADERSHIP" in r.signals
    score, reason = rank_score(r, "Engineering Leader @ Rewst")
    assert score > 48
    assert "leadership" in reason.lower()


# E/F. Founding Engineer variants -> ENGINEERING + FOUNDING signal.
def test_founding_engineer_variants():
    for title in (
        "Founding Engineer @ Kepler (kepler.ai)",
        "Founding Software Engineer @ Kepler",
        "Founding Backend Engineer @ Kepler",
        "Founding Frontend Engineer @ Kepler",
    ):
        r = classify_role(title, "", "Kepler")
        assert r.category is RoleCategory.ENGINEERING, title
        assert "FOUNDING_ENGINEER" in r.signals, title
        assert "founding" in r.reason.lower(), title


# G. Curriculum Developer must NOT be ENGINEERING.
def test_senior_curriculum_developer_is_not_engineering():
    r = classify_role("Senior Curriculum Developer at Rewst", "", "Rewst")
    assert r.category is not RoleCategory.ENGINEERING
    assert r.category is RoleCategory.UNKNOWN
    assert "NON_ENGINEERING_DEVELOPER" in r.signals


def test_non_engineering_developer_variants():
    for title in (
        "Curriculum Developer",
        "Instructional Developer",
        "Content Developer",
        "Training Developer",
        "Course Developer",
    ):
        r = classify_role(title)
        assert r.category is not RoleCategory.ENGINEERING, title


# H/I. Valid software developer titles remain ENGINEERING.
def test_valid_software_developer_titles():
    for title in (
        "Senior Software Developer at Rewst",
        "Backend Developer",
        "Full Stack Developer",
        "Frontend Developer",
    ):
        r = classify_role(title)
        assert r.category is RoleCategory.ENGINEERING, title


# J. Historical CTO must not become current CTO.
def test_former_cto_is_not_current_cto():
    for title in ("Former CTO at Company A", "Ex-CTO at Company A", "Previously CTO"):
        r = classify_role(title, "", "Company A")
        assert r.category is not RoleCategory.ENGINEERING or "CTO" not in r.signals, title
        # Strongest assertion: historical-only -> UNKNOWN.
        assert r.category is RoleCategory.UNKNOWN, title


# K. Founder of A must not become founder of B.
def test_founder_of_a_not_founder_of_b():
    r = classify_role(
        "Founder of Company A; Engineering at Company B", "", "Company B"
    )
    assert r.category is not RoleCategory.FOUNDER


# L. CTO of A must not become CTO of B.
def test_cto_of_a_not_cto_of_b():
    r = classify_role("CTO of Company A; Building Company B", "", "Company B")
    assert "CTO" not in r.signals
    # Must not be promoted to current CTO leadership for Company B.
    if r.category is RoleCategory.ENGINEERING:
        assert "CTO" not in r.signals


# M/N. Head of Engineering / Engineering Manager -> leadership.
def test_head_of_engineering_is_leadership():
    r = classify_role("Head of Engineering @ Rewst", "", "Rewst")
    assert r.category is RoleCategory.ENGINEERING
    assert "ENGINEERING_LEADERSHIP" in r.signals


def test_engineering_manager_is_leadership():
    r = classify_role("Engineering Manager")
    assert r.category is RoleCategory.ENGINEERING
    assert "ENGINEERING_LEADERSHIP" in r.signals


# O. SRE remains ENGINEERING.
def test_sre_is_engineering():
    assert classify_role("Site Reliability Engineer (SRE)").category is RoleCategory.ENGINEERING
    assert classify_role("Consultant; Site Reliability Engineer (SRE) at Kepler", "", "Kepler").category is RoleCategory.ENGINEERING


# P. Developer Advocate preserves UNKNOWN policy, deterministically.
def test_developer_advocate_stays_unknown_deterministic():
    first = classify_role("Developer Advocate")
    assert first.category is RoleCategory.UNKNOWN
    for _ in range(3):
        assert classify_role("Developer Advocate") == first


# Safety: vague/company-only headlines stay UNKNOWN.
def test_vague_company_headlines_stay_unknown():
    for title, company in (
        ("Building Stork", "Stork"),
        ("Building @ Kepler", "Kepler"),
        ("Product @ Kepler", "Kepler"),
        ("@ Kepler", "Kepler"),
        ("Helping MSPs Automate for Efficiency and Security", "Acme"),
    ):
        r = classify_role(title, "", company)
        assert r.category is RoleCategory.UNKNOWN, title
        assert r.category is not RoleCategory.ENGINEERING


# Ranking order.
def test_ranking_relative_order():
    records = [
        _rec("founder", "Founder"),
        _rec("cto", "CTO"),
        _rec("leader", "Engineering Leader @ Rewst", company="Rewst"),
        _rec("founding", "Founding Engineer @ Kepler", company="Kepler"),
        _rec("senior", "Senior Software Engineer"),
        _rec("eng", "Software Engineer"),
    ]
    ranked = rank_candidates(records)
    by_name = {r.name: r for r in ranked}
    assert by_name["founder"].score > by_name["cto"].score
    assert by_name["cto"].score > by_name["leader"].score
    assert by_name["leader"].score > by_name["eng"].score
    assert by_name["founding"].score > by_name["senior"].score
    assert by_name["senior"].score > by_name["eng"].score
    assert by_name["founding"].score > by_name["eng"].score


def test_curriculum_developer_absent_from_ranked_targets():
    ranked = rank_candidates(
        [
            _rec("lauren", "Senior Curriculum Developer at Rewst", company="Rewst"),
            _rec("eng", "Software Engineer"),
        ]
    )
    assert [r.name for r in ranked] == ["eng"]


def test_ranking_deterministic_tie_break():
    records = [_rec("zoe", "Software Engineer"), _rec("amy", "Software Engineer")]
    first = [r.name for r in rank_candidates(records)]
    assert first == ["amy", "zoe"]
    for _ in range(3):
        assert [r.name for r in rank_candidates(records)] == first
    assert [r.name for r in rank_candidates(list(reversed(records)))] == first
