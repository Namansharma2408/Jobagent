"""Lead scoring: a configurable 0-100 relevance score.

Scoring ranks records; it never grants eligibility.  The hard gates
(company size, persona, opt-out) live in
:func:`apps.leadgen.companies.size_eligibility` and
:func:`apps.leadgen.models.Contact.is_eligible` and are evaluated
*before* a score is considered.

Weight defaults (configurable in ``config/leadgen.yaml``):

======================================  ======
hiring influence over software hiring    30
verified company size eligibility         20
evidence of current relevant openings    15
relevant technology industry             10
current role / employment verification   10
evidence of technical hiring duty        10
useful context for personalized outreach   5
======================================  ======
"""

from __future__ import annotations

from dataclasses import dataclass, field

from apps.leadgen.companies import ELIGIBLE, is_target_industry, size_eligibility
from apps.leadgen.config import DEFAULT_WEIGHTS
from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    VERIFICATION_PARTIAL,
    VERIFICATION_REJECTED,
    VERIFICATION_REVIEW,
    VERIFICATION_UNVERIFIED,
    VERIFICATION_VERIFIED,
)


#: How strongly each persona influences software-engineering hiring.
PERSONA_INFLUENCE: dict[str, float] = {
    PERSONA_TIER_A: 1.0,
    PERSONA_TIER_B: 0.85,
    PERSONA_TIER_C: 0.6,
}

#: Confidence -> score fraction for the "role verified" component.
_VERIFICATION_FRACTION = {
    VERIFICATION_VERIFIED: 1.0,
    VERIFICATION_PARTIAL: 0.6,
    VERIFICATION_UNVERIFIED: 0.3,
    VERIFICATION_REVIEW: 0.4,
    VERIFICATION_REJECTED: 0.0,
}


@dataclass
class LeadScore:
    total: float
    breakdown: dict[str, float] = field(default_factory=dict)
    eligible: bool = False
    blockers: list[str] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.total >= 80:
            return "high"
        if self.total >= 55:
            return "medium"
        return "low"


def score_contact(
    contact,
    *,
    weights: dict[str, int] | None = None,
    min_employees: int = 50,
    max_employees: int = 5000,
) -> LeadScore:
    """Score one contact.

    ``contact`` is a Django ``Contact`` instance (or an object with the
    same attributes).  The returned ``eligible`` flag applies the hard
    gates; a high score never rescues a failed gate.
    """
    weight_map = dict(DEFAULT_WEIGHTS)
    weight_map.update(weights or {})

    breakdown: dict[str, float] = {}
    blockers: list[str] = []

    # -- hard gates -------------------------------------------------------
    if contact.opt_out:
        blockers.append("contact opted out")
    if contact.do_not_contact:
        blockers.append("contact flagged do-not-contact")

    persona = contact.persona_category
    if persona not in PERSONA_INFLUENCE:
        blockers.append("persona not established")

    eligibility = size_eligibility(
        exact=contact.employee_count_exact,
        minimum=contact.employee_count_min,
        maximum=contact.employee_count_max,
        min_employees=min_employees,
        max_employees=max_employees,
    )
    if eligibility == "ineligible":
        blockers.append("company size outside the configured range")
    elif eligibility != ELIGIBLE:
        blockers.append("company size unverified")

    if contact.verification_status == VERIFICATION_REJECTED:
        blockers.append("record rejected during validation")

    # -- 1. hiring influence ---------------------------------------------
    influence = PERSONA_INFLUENCE.get(persona, 0.0)
    breakdown["hiring_influence"] = round(weight_map["hiring_influence"] * influence, 2)

    # -- 2. company size eligibility -------------------------------------
    breakdown["company_size_eligible"] = (
        round(weight_map["company_size_eligible"], 2) if eligibility == ELIGIBLE else 0.0
    )

    # -- 3. evidence of current openings ---------------------------------
    evidence = contact.technical_hiring_evidence or {}
    strength = float(evidence.get("strength", 0.0) or 0.0)
    breakdown["hiring_evidence"] = round(weight_map["hiring_evidence"] * strength, 2)

    # -- 4. relevant technology industry ---------------------------------
    industry_ok = is_target_industry(contact.industry)
    breakdown["industry_relevance"] = (
        round(weight_map["industry_relevance"], 2) if industry_ok else 0.0
    )

    # -- 5. current role / employment verification ------------------------
    fraction = _VERIFICATION_FRACTION.get(contact.verification_status, 0.3)
    breakdown["role_verification"] = round(weight_map["role_verification"] * fraction, 2)

    # -- 6. evidence of technical hiring responsibility -------------------
    responsibility = 0.0
    if persona == PERSONA_TIER_A:
        responsibility = 1.0
    elif persona == PERSONA_TIER_B:
        responsibility = 0.9
    elif persona == PERSONA_TIER_C:
        responsibility = 0.6
    if contact.technical_hiring_evidence:
        method = contact.technical_hiring_evidence.get("method")
        if method == "public_job_postings":
            responsibility = min(1.0, responsibility + 0.1)
    breakdown["hiring_responsibility"] = round(
        weight_map["hiring_responsibility"] * responsibility, 2
    )

    # -- 7. useful context for personalized outreach ----------------------
    context = 0.0
    if contact.contact_city:
        context += 0.3
    if contact.contact_country:
        context += 0.3
    if contact.current_company_name:
        context += 0.2
    if contact.industry:
        context += 0.2
    breakdown["outreach_context"] = round(weight_map["outreach_context"] * context, 2)

    total = round(sum(breakdown.values()), 2)
    return LeadScore(
        total=total,
        breakdown=breakdown,
        eligible=not blockers,
        blockers=blockers,
    )


def score_batch(
    contacts,
    *,
    weights: dict[str, int] | None = None,
    min_employees: int = 50,
    max_employees: int = 5000,
) -> dict[str, LeadScore]:
    """Score a batch, keyed by contact id."""
    return {
        str(contact.contact_id): score_contact(
            contact,
            weights=weights,
            min_employees=min_employees,
            max_employees=max_employees,
        )
        for contact in contacts
    }
