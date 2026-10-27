"""Lead scoring: weights, hard gates and confidence levels."""

from __future__ import annotations

import pytest

from apps.leadgen.models import PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C
from apps.leadgen.scoring import score_contact

from leadgen_factories import make_company, make_contact


@pytest.mark.django_db
def test_a_strong_record_scores_high():
    company = make_company()
    contact = make_contact(
        company=company,
        persona=PERSONA_TIER_A,
        verification_status="verified",
        industry="Software & SaaS",
    )
    result = score_contact(contact)
    assert result.total > 70
    assert result.eligible is True
    assert result.level in ("high", "medium")


@pytest.mark.django_db
def test_weights_are_configurable():
    company = make_company()
    contact = make_contact(company=company, persona=PERSONA_TIER_A)
    default = score_contact(contact)
    reweighted = score_contact(contact, weights={"hiring_influence": 0, "company_size_eligible": 0,
                                                 "hiring_evidence": 0, "industry_relevance": 0,
                                                 "role_verification": 0, "hiring_responsibility": 0,
                                                 "outreach_context": 0})
    assert reweighted.total == 0.0
    assert default.total > 0


@pytest.mark.django_db
def test_a_high_score_never_overrides_a_failed_size_requirement():
    company = make_company(exact=5001)
    contact = make_contact(company=company, persona=PERSONA_TIER_A, exact=5001)
    result = score_contact(contact)
    assert result.eligible is False
    assert "company size outside the configured range" in result.blockers
    assert result.breakdown["company_size_eligible"] == 0.0


@pytest.mark.django_db
def test_an_unverified_size_blocks_eligibility():
    company = make_company(exact=None)
    contact = make_contact(company=company, persona=PERSONA_TIER_A, exact=None)
    result = score_contact(contact)
    assert result.eligible is False
    assert "company size unverified" in result.blockers


@pytest.mark.django_db
def test_opt_out_blocks_eligibility():
    company = make_company()
    contact = make_contact(company=company, persona=PERSONA_TIER_A, opt_out=True)
    result = score_contact(contact)
    assert result.eligible is False
    assert "contact opted out" in result.blockers


@pytest.mark.django_db
def test_tier_order_of_influence():
    company = make_company()
    tier_a = make_contact(company=company, persona=PERSONA_TIER_A, source_record_id="a")
    tier_b = make_contact(company=company, persona=PERSONA_TIER_B, source_record_id="b")
    tier_c = make_contact(company=company, persona=PERSONA_TIER_C, source_record_id="c")
    scores = [
        score_contact(tier_a).breakdown["hiring_influence"],
        score_contact(tier_b).breakdown["hiring_influence"],
        score_contact(tier_c).breakdown["hiring_influence"],
    ]
    assert scores[0] > scores[1] > scores[2]


@pytest.mark.django_db
def test_hiring_evidence_adds_points():
    company = make_company()
    without = make_contact(company=company, source_record_id="a")
    without.technical_hiring_evidence = {"method": "none", "strength": 0.0}
    with_evidence = make_contact(company=company, source_record_id="b")
    with_evidence.technical_hiring_evidence = {
        "method": "public_job_postings",
        "strength": 0.9,
    }
    assert (
        score_contact(with_evidence).breakdown["hiring_evidence"]
        > score_contact(without).breakdown["hiring_evidence"]
    )


@pytest.mark.django_db
def test_score_never_exceeds_one_hundred():
    company = make_company()
    contact = make_contact(company=company, persona=PERSONA_TIER_A)
    assert score_contact(contact).total <= 100.0
