"""Eligibility + deterministic ranking tests.

Covers the 17 required behaviors without hard-coding any person into
production logic (realistic log examples used only here as test data).
"""

from apps.outreach.classification import (
    RoleCategory,
    RoleClassification,
    classify_role,
)
from apps.outreach.ranking import (
    ELIGIBLE_CATEGORY_VALUES,
    MIN_ELIGIBLE_CONFIDENCE,
    cap_targets,
    is_eligible,
    rank_candidates,
    rank_score,
    select_targets,
)


def _rec(name, title, headline="", company="Acme", url=None):
    return {
        "name": name,
        "profile_url": url or f"https://www.linkedin.com/in/{name}/",
        "title": title,
        "headline": headline,
        "company_name": company,
    }


# ---------------------------------------------------------------------------
# Preserved legacy behavior.
# ---------------------------------------------------------------------------


def test_ranking_order():
    records = [
        _rec("e1", "Software Engineer"),
        _rec("f1", "Founder & CTO"),
        _rec("r1", "Technical Recruiter"),
        _rec("l1", "Head of Engineering"),
        _rec("s1", "Senior Software Engineer"),
        _rec("ceo1", "CEO"),
        _rec("other", "Random Role"),
    ]
    ranked = rank_candidates(records)
    names = [r.name for r in ranked]
    # founder & CTO is tier-1; leadership above recruiter above senior IC
    assert names.index("f1") < names.index("l1")
    assert names.index("l1") < names.index("r1")
    assert names.index("r1") < names.index("s1")
    assert names.index("s1") < names.index("e1")
    assert "other" not in names  # UNKNOWN excluded from ranking


def test_excluded_and_unknown_never_rank():
    records = [
        _rec("intern", "Software Engineering Intern"),
        _rec("sales", "Sales Director"),
        _rec("vague", "Technology enthusiast"),
        _rec("founder", "Founder"),
    ]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == ["founder"]


def test_scores_are_explainable():
    ranked = rank_candidates([_rec("f", "Founder & CTO")])
    assert ranked[0].score > 0
    assert ranked[0].reason
    assert ranked[0].category is RoleCategory.FOUNDER_EXECUTIVE


def test_cap_targets():
    records = [_rec(f"eng{i}", f"Software Engineer {i}") for i in range(20)]
    ranked = rank_candidates(records)
    assert len(cap_targets(ranked, 8)) == 8


# ---------------------------------------------------------------------------
# 1. Founder outranks all other categories.
# ---------------------------------------------------------------------------


def test_founder_outranks_all():
    records = [
        _rec("eng", "Software Engineer"),
        _rec("senior", "Senior Software Engineer"),
        _rec("cto", "CTO"),
        _rec("vp", "VP of Engineering"),
        _rec("mgr", "Engineering Manager"),
        _rec("rec", "Technical Recruiter"),
        _rec("founder", "Founder"),
        _rec("cofounder", "Co-Founder & CTO"),
    ]
    ranked = rank_candidates(records)
    names = [r.name for r in ranked]
    assert names[0] in {"founder", "cofounder"}
    assert names.index("founder") < names.index("cto")
    assert names.index("cofounder") < names.index("cto")
    assert names.index("founder") < names.index("vp")
    assert names.index("founder") < names.index("rec")
    assert names.index("founder") < names.index("senior")


# ---------------------------------------------------------------------------
# 2. CTO outranks ordinary engineering.
# ---------------------------------------------------------------------------


def test_cto_outranks_ordinary_engineering():
    ranked = rank_candidates(
        [_rec("cto", "CTO"), _rec("eng", "Software Engineer")]
    )
    assert [r.name for r in ranked] == ["cto", "eng"]
    by_name = {r.name: r for r in ranked}
    assert by_name["cto"].score > by_name["eng"].score
    assert by_name["cto"].score == 92


def test_cto_outranks_vp_engineering():
    ranked = rank_candidates(
        [_rec("cto", "CTO"), _rec("vp", "VP of Engineering")]
    )
    assert [r.name for r in ranked] == ["cto", "vp"]


# ---------------------------------------------------------------------------
# 3. Engineering leadership outranks senior engineering.
# ---------------------------------------------------------------------------


def test_engineering_leadership_outranks_senior():
    records = [
        _rec("senior", "Senior Software Engineer"),
        _rec("vp", "VP of Engineering"),
        _rec("head", "Head of Engineering"),
        _rec("director", "Director of Engineering"),
        _rec("mgr", "Engineering Manager"),
        _rec("lead", "Engineering Lead"),
    ]
    ranked = rank_candidates(records)
    by_name = {r.name: r for r in ranked}
    for leader in ("vp", "head", "director", "mgr", "lead"):
        assert by_name[leader].score > by_name["senior"].score, leader
    # VP/Head/Director (88) above Manager/Lead (84).
    assert by_name["vp"].score == 88
    assert by_name["mgr"].score == 84
    assert by_name["vp"].score > by_name["mgr"].score


# ---------------------------------------------------------------------------
# 4. Technical recruiter outranks ordinary engineering.
# ---------------------------------------------------------------------------


def test_technical_recruiter_outranks_ordinary_engineering():
    ranked = rank_candidates(
        [
            _rec("rec", "Technical Recruiter"),
            _rec("eng", "Software Engineer"),
        ]
    )
    assert [r.name for r in ranked] == ["rec", "eng"]


def test_head_of_talent_outranks_ordinary_engineering():
    ranked = rank_candidates(
        [_rec("talent", "Head of Talent"), _rec("eng", "Software Engineer")]
    )
    assert [r.name for r in ranked] == ["talent", "eng"]
    by_name = {r.name: r for r in ranked}
    assert by_name["talent"].score == 70
    assert by_name["eng"].score == 48


def test_engineering_recruiter_is_technical_not_other():
    ranked = rank_candidates([_rec("er", "Engineering Recruiter")])
    assert ranked[0].score > 58  # above senior engineering
    assert "recruiting" in ranked[0].reason.lower()


# ---------------------------------------------------------------------------
# 5. Senior/staff/principal outrank ordinary engineers.
# ---------------------------------------------------------------------------


def test_senior_staff_principal_outrank_ordinary():
    records = [
        _rec("junior", "Software Engineer"),
        _rec("senior", "Senior Software Engineer"),
        _rec("staff", "Staff Software Engineer"),
        _rec("principal", "Principal Engineer"),
    ]
    ranked = rank_candidates(records)
    by_name = {r.name: r for r in ranked}
    for senior in ("senior", "staff", "principal"):
        assert by_name[senior].score == 58
        assert by_name[senior].score > by_name["junior"].score
    assert by_name["junior"].score == 48


# ---------------------------------------------------------------------------
# 6/7. UNKNOWN / EXCLUDED never selected.
# ---------------------------------------------------------------------------


def test_unknown_never_selected():
    records = [
        _rec("bizops", "Strategy & BizOps"),
        _rec("generic", "Building and orchestrating agents that get shit done"),
        _rec("solutions", "Solutions Engineer"),
        _rec("empty", ""),
        _rec("eng", "Software Engineer"),
    ]
    ranked = rank_candidates(records)
    names = [r.name for r in ranked]
    assert names == ["eng"]


def test_excluded_never_selected():
    records = [
        _rec("cs", "VP of Customer Success"),
        _rec("sales", "Sales Manager"),
        _rec("mkt", "Marketing Director"),
        _rec("student", "Student"),
        _rec("intern", "Software Engineering Intern"),
        _rec("eng", "Backend Engineer"),
    ]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == ["eng"]


def test_missing_or_invalid_category_never_selected():
    recs = [
        {"name": "noclass", "profile_url": "https://www.linkedin.com/in/noclass/", "title": "", "headline": ""},
        {"name": "eng", "profile_url": "https://www.linkedin.com/in/eng2x/", "title": "Software Engineer"},
    ]
    ranked = rank_candidates(recs)
    assert [r.name for r in ranked] == ["eng"]
    assert not is_eligible(None)


# ---------------------------------------------------------------------------
# 8. Low-confidence eligible classifications rejected per explicit threshold.
# ---------------------------------------------------------------------------


def test_eligibility_threshold_is_explicit_and_conservative():
    assert MIN_ELIGIBLE_CONFIDENCE == 0.75
    assert ELIGIBLE_CATEGORY_VALUES == frozenset(
        {"FOUNDER", "ENGINEERING", "RECRUITING"}
    )
    # Strong real-world classifications all pass the threshold.
    for title in [
        "Senior Software Engineer",
        "Senior AI Forward Deployed Engineer",
        "CTO",
        "Founder",
        "Technical Recruiter",
    ]:
        c = classify_role(title)
        assert c.confidence >= MIN_ELIGIBLE_CONFIDENCE
        assert is_eligible(c)


def test_low_confidence_eligible_rejected():
    low_eng = RoleClassification(RoleCategory.ENGINEERING, 48, "x", 0.5)
    low_founder = RoleClassification(RoleCategory.FOUNDER, 95, "x", 0.6)
    low_rec = RoleClassification(RoleCategory.RECRUITING, 62, "x", 0.4)
    assert not is_eligible(low_eng)
    assert not is_eligible(low_founder)
    assert not is_eligible(low_rec)
    records = [
        {
            "name": "low",
            "profile_url": "https://www.linkedin.com/in/lowconf/",
            "title": "Software Engineer",
            "classification": low_eng,
        },
        _rec("real", "Software Engineer"),
    ]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == ["real"]


def test_unknown_not_rescued_by_ranking():
    c = classify_role("Strategy & BizOps")
    assert c.category is RoleCategory.UNKNOWN
    score, reason = rank_score(c, "Strategy & BizOps")
    assert score == 0
    assert reason == ""
    assert rank_candidates([_rec("u", "Strategy & BizOps")]) == []


# ---------------------------------------------------------------------------
# 9. max_targets_per_company respected; only eligible count toward limit.
# ---------------------------------------------------------------------------


def test_max_targets_respected():
    records = [_rec(f"e{i}", "Software Engineer") for i in range(20)]
    assert len(select_targets(records, 8)) == 8
    assert len(select_targets(records, 3)) == 3
    assert len(select_targets(records, 0)) == 0


def test_only_eligible_count_toward_limit():
    records = [_rec(f"e{i}", "Software Engineer") for i in range(5)]
    records += [_rec(f"x{i}", "VP of Customer Success") for i in range(10)]
    records += [_rec(f"u{i}", "Strategy & BizOps") for i in range(5)]
    # 20 extracted -> 5 eligible -> cap 8 returns all 5 eligible.
    ranked = rank_candidates(records)
    assert len(ranked) == 5
    assert len(cap_targets(ranked, 8)) == 5


# ---------------------------------------------------------------------------
# 10. Deterministic across repeated runs.
# ---------------------------------------------------------------------------


def test_ranking_is_deterministic():
    records = [
        _rec("founder", "Founder"),
        _rec("cto", "CTO"),
        _rec("vp", "VP of Engineering"),
        _rec("mgr", "Engineering Manager"),
        _rec("rec", "Technical Recruiter"),
        _rec("senior", "Senior Software Engineer"),
        _rec("eng", "Software Engineer"),
        _rec("other-rec", "HR Manager"),
    ]
    first = [(r.name, r.score, r.reason) for r in rank_candidates(records)]
    for _ in range(5):
        again = [(r.name, r.score, r.reason) for r in rank_candidates(records)]
        assert again == first


def test_tie_break_is_deterministic():
    records = [_rec("zoe", "Software Engineer"), _rec("amy", "Software Engineer")]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == ["amy", "zoe"]
    assert rank_candidates(list(reversed(records)))[0].name == "amy"


# ---------------------------------------------------------------------------
# 11. Duplicate profile URLs removed.
# ---------------------------------------------------------------------------


def test_duplicate_profile_urls_removed():
    records = [
        _rec("a1", "Software Engineer", url="https://www.linkedin.com/in/alice/"),
        _rec("a2", "Senior Software Engineer", url="https://linkedin.com/in/alice?trk=abc"),
        _rec("a3", "CTO", url="/in/alice"),
        _rec("bob", "Software Engineer", url="https://www.linkedin.com/in/bob/"),
    ]
    ranked = rank_candidates(records)
    urls = [r.profile_url for r in ranked]
    assert len(urls) == len(set(urls)) == 2
    assert "https://www.linkedin.com/in/alice/" in urls
    assert "https://www.linkedin.com/in/bob/" in urls


# ---------------------------------------------------------------------------
# 12. Historical founder wording never ranks ENGINEERING as founder.
# ---------------------------------------------------------------------------


def test_historical_founder_does_not_rank_as_founder():
    c = classify_role("Former Founder at X | Software Engineer at Y")
    assert c.category is RoleCategory.ENGINEERING
    score, reason = rank_score(c, "Former Founder at X | Software Engineer at Y")
    assert score == 48
    assert "founder" not in reason.lower()
    ranked = rank_candidates(
        [
            _rec("hist", "Former Founder at X | Software Engineer at Y"),
            _rec("founder", "Founder"),
        ]
    )
    assert [r.name for r in ranked] == ["founder", "hist"]


def test_current_cto_with_founder_history_ranks_as_cto_not_founder():
    c = classify_role("Previously Founder of X | Now CTO at Y")
    assert c.category is RoleCategory.ENGINEERING
    score, _ = rank_score(c, "Previously Founder of X | Now CTO at Y")
    assert score == 92  # CTO tier, not founder 95


# ---------------------------------------------------------------------------
# 13. Generic AI/agent UNKNOWN never selected.
# ---------------------------------------------------------------------------


def test_generic_ai_agent_headlines_never_selected():
    records = [
        _rec("kyle", "Building and orchestrating agents that get shit done"),
        _rec("ai", "Building AI agents for startups"),
        _rec("enthusiast", "AI enthusiast"),
        _rec("eng", "Software Engineer"),
    ]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == ["eng"]


# ---------------------------------------------------------------------------
# 14/15. Fewer eligible returns all; zero eligible returns empty.
# ---------------------------------------------------------------------------


def test_fewer_eligible_returns_all():
    records = [
        _rec("e1", "Software Engineer"),
        _rec("e2", "Senior Software Engineer"),
        _rec("x1", "Marketing Manager"),
    ]
    assert len(select_targets(records, 8)) == 2


def test_zero_eligible_returns_empty_without_error():
    records = [
        _rec("x1", "Marketing Manager"),
        _rec("u1", "Strategy & BizOps"),
        _rec("s1", "Student"),
    ]
    assert rank_candidates(records) == []
    assert select_targets(records, 8) == []


# ---------------------------------------------------------------------------
# 16. Candidates contain ranking reason and score (+ evidence where known).
# ---------------------------------------------------------------------------


def test_candidates_contain_reason_score_evidence():
    ranked = rank_candidates(
        [
            _rec("founder", "Founder"),
            _rec("cto", "CTO"),
            _rec("vp", "VP of Engineering"),
            _rec("rec", "Technical Recruiter"),
            _rec("senior", "Senior Software Engineer"),
            _rec("eng", "Software Engineer"),
        ]
    )
    for cand in ranked:
        assert cand.score > 0
        assert cand.reason
        assert cand.confidence >= MIN_ELIGIBLE_CONFIDENCE
        assert cand.profile_url.startswith("https://")
        assert cand.name and cand.title and cand.category
        d = cand.to_dict()
        for key in (
            "profile_url",
            "name",
            "title",
            "category",
            "score",
            "confidence",
            "reason",
            "evidence",
            "source",
        ):
            assert key in d, key


def test_ranking_reasons_are_human_readable_and_deterministic():
    expected = {
        "Founder": "Founder / Co-Founder priority",
        "CTO": "CTO / technical founder",
        "VP of Engineering": "Engineering leadership",
        "Engineering Manager": "Engineering management",
        "Technical Recruiter": "Technical recruiting role",
        "Senior Software Engineer": "Senior engineering role",
        "Software Engineer": "Engineering role",
    }
    for title, reason in expected.items():
        score, got = rank_score(classify_role(title), title)
        assert got == reason, title
        assert rank_score(classify_role(title), title) == (score, reason)


# ---------------------------------------------------------------------------
# 17. Existing consumer code continues to work.
# ---------------------------------------------------------------------------


def test_other_engineering_outranks_other_recruiting():
    ranked = rank_candidates(
        [_rec("eng", "Software Engineer"), _rec("hr", "HR Manager")]
    )
    by_name = {r.name: r for r in ranked}
    assert by_name["eng"].score == 48
    assert by_name["hr"].score == 42
    assert [r.name for r in ranked] == ["eng", "hr"]


def test_full_priority_chain_end_to_end():
    records = [
        _rec("other-rec", "HR Manager"),
        _rec("other-eng", "Software Engineer"),
        _rec("senior", "Senior Software Engineer"),
        _rec("rec", "Technical Recruiter"),
        _rec("mgr", "Engineering Manager"),
        _rec("vp", "VP of Engineering"),
        _rec("cto", "CTO"),
        _rec("founder", "Founder"),
    ]
    ranked = rank_candidates(records)
    assert [r.name for r in ranked] == [
        "founder",
        "cto",
        "vp",
        "mgr",
        "rec",
        "senior",
        "other-eng",
        "other-rec",
    ]


def test_realistic_log_examples():
    records = [
        _rec("helen", "Senior Software Engineer at B-Stock"),
        _rec("andrew", "Senior AI Forward Deployed Engineer"),
        _rec("carlos", "Professional Services Engineer at Gladly"),
        _rec("eumi", "Strategy & BizOps"),
        _rec("kyle", "Building and orchestrating agents that get shit done"),
        _rec("melissa", "VP of Customer Success"),
        _rec("student", "Computer Science Student | Python Developer"),
    ]
    ranked = rank_candidates(records)
    names = [r.name for r in ranked]
    assert "helen" in names
    assert "andrew" in names
    assert "eumi" not in names
    assert "kyle" not in names
    assert "melissa" not in names
    assert "student" not in names
    by_name = {r.name: r for r in ranked}
    assert by_name["helen"].category is RoleCategory.ENGINEERING
    # "Professional Services Engineer" has no canonical engineering phrase;
    # the classifier is conservative (UNKNOWN) and ranking never rescues it.
    assert by_name["carlos"].category in (
        RoleCategory.ENGINEERING,
        RoleCategory.UNKNOWN,
    )
    if by_name["carlos"].category is RoleCategory.UNKNOWN:
        assert False, "carlos unexpectedly UNKNOWN -- check ontology"


def test_ranked_candidate_backward_compatible():
    from apps.outreach.ranking import RankedCandidate

    cand = RankedCandidate(
        name="A",
        profile_url="https://www.linkedin.com/in/a/",
        title="Software Engineer",
        category=RoleCategory.ENGINEERING,
        score=48,
        reason="Engineering role",
        confidence=0.95,
    )
    assert cand.evidence == ""
    assert cand.company == ""
    d = cand.to_dict()
    assert d["category"] == "ENGINEERING"
