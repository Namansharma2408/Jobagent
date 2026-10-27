"""Deterministic scoring for discovered profiles.

The score is a *ranking* signal, never a gate.  Every point that is
added or removed is recorded in the explanation, so a score can always be
audited against the profile that produced it.

Weights (configurable, see ``config/discovery.yaml``)::

    +40  explicit recruiter / talent acquisition title
    +30  HR or people leadership
    +30  founder, CEO, owner or managing director
    +25  explicit hiring-manager responsibility
    +20  VP / director / head level leadership
    +15  a relevant company context is available
    +10  strong evidence of recruitment or hiring responsibility
    -40  a clearly unrelated individual-contributor role
    -30  a student, intern or junior role
    -20  no evidence that connects the profile to the audience

Rules that keep the score honest:

* a *family* contributes **once**: "Head of Talent Acquisition" and
  "Talent Acquisition Head" never add up;
* a hiring-evidence bonus is only granted when the evidence is
  *independent* of the phrase that already produced the score (otherwise
  the same words would be counted twice);
* hiring intent is never inferred from seniority or from a company name
  alone - it needs an explicit phrase.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from apps.outreach.discovery.roles import (
    CATEGORY_EXCLUDED,
    CATEGORY_UNCLASSIFIED,
    FAMILY_EXECUTIVE,
    FAMILY_HIRING_MANAGER,
    FAMILY_HR_PEOPLE,
    FAMILY_INDIVIDUAL_CONTRIBUTOR,
    FAMILY_JUNIOR,
    FAMILY_LEADERSHIP,
    FAMILY_RECRUITER,
    FAMILY_WEIGHTS,
    RoleClassification,
    normalize_title,
)


#: Extra weight for a relevant company context.
WEIGHT_COMPANY_CONTEXT = 15
#: Extra weight for strong, explicit hiring evidence.
WEIGHT_HIRING_EVIDENCE = 10
#: Penalty when nothing connects the profile to the audience.
WEIGHT_NO_EVIDENCE = -20

DEFAULT_WEIGHTS: dict[str, int] = {
    **{f"family_{name}": value for name, value in FAMILY_WEIGHTS.items()},
    "company_context": WEIGHT_COMPANY_CONTEXT,
    "hiring_evidence": WEIGHT_HIRING_EVIDENCE,
    "no_evidence": WEIGHT_NO_EVIDENCE,
}

#: Phrases that are explicit evidence of recruitment / hiring duty.
HIRING_EVIDENCE_PHRASES: tuple[str, ...] = (
    "hiring",
    "recruiting",
    "recruitment",
    "talent acquisition",
    "headcount",
    "job openings",
    "talent partner",
    "employer brand",
)


@dataclass
class ScoreResult:
    """A score with its explanation."""

    score: float
    classification: RoleClassification
    breakdown: dict[str, float] = field(default_factory=dict)
    matched_keywords: list[str] = field(default_factory=list)
    rejection_reasons: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    confidence: float = 0.0

    @property
    def is_qualified(self) -> bool:
        return self.classification.is_qualified

    def to_dict(self) -> dict:
        return {
            "score": round(self.score, 2),
            "category": self.classification.category,
            "category_label": self.classification.category_label,
            "label": self.classification.label,
            "breakdown": {k: round(v, 2) for k, v in self.breakdown.items()},
            "matched_keywords": list(self.matched_keywords),
            "rejection_reasons": list(self.rejection_reasons),
            "evidence": dict(self.evidence),
            "confidence": round(self.confidence, 3),
            "is_qualified": self.is_qualified,
        }


def _evidence_phrases(text: str) -> list[str]:
    normalized = f" {normalize_title(text)} "
    return [phrase for phrase in HIRING_EVIDENCE_PHRASES if f" {phrase} " in normalized]


def score_profile(
    classification: RoleClassification,
    *,
    headline: str = "",
    company_context: bool = False,
    hiring_evidence: bool = False,
    weights: dict[str, int] | None = None,
) -> ScoreResult:
    """Score one classified profile.

    ``company_context``
        True when the profile names a company in the target industry
        (software / technology).  It is a *context* signal, never a
        substitute for a role.
    ``hiring_evidence``
        True when the profile carries explicit hiring evidence.
    """
    weight_map = dict(DEFAULT_WEIGHTS)
    weight_map.update(weights or {})

    breakdown: dict[str, float] = {}
    matched = list(classification.matched_keywords)
    reasons = list(classification.rejection_reasons)

    families = set(classification.evidence.get("families") or [])
    if classification.family:
        families.add(classification.family)

    positive_families = [
        family
        for family in (
            FAMILY_RECRUITER,
            FAMILY_HR_PEOPLE,
            FAMILY_EXECUTIVE,
            FAMILY_HIRING_MANAGER,
            FAMILY_LEADERSHIP,
        )
        if family in families
    ]
    for family in positive_families:
        breakdown[f"family_{family}"] = float(weight_map.get(f"family_{family}", 0))

    if classification.category == CATEGORY_UNCLASSIFIED and not positive_families:
        breakdown["no_evidence"] = float(weight_map.get("no_evidence", WEIGHT_NO_EVIDENCE))
        reasons.append("no_evidence_connecting_profile_to_audience")
    if classification.category == CATEGORY_EXCLUDED:
        family = classification.family or FAMILY_INDIVIDUAL_CONTRIBUTOR
        if family == FAMILY_JUNIOR:
            breakdown["family_junior"] = float(weight_map.get("family_junior", -30))
        else:
            breakdown["family_individual_contributor"] = float(
                weight_map.get("family_individual_contributor", -40)
            )

    if company_context:
        breakdown["company_context"] = float(weight_map.get("company_context", 15))

    evidence_phrases = _evidence_phrases(headline)
    independent_evidence = [
        phrase for phrase in evidence_phrases if phrase not in set(matched)
    ]
    if hiring_evidence and independent_evidence:
        breakdown["hiring_evidence"] = float(weight_map.get("hiring_evidence", 10))
        matched.extend(independent_evidence)
    elif hiring_evidence and not evidence_phrases:
        # The caller asserted hiring evidence, but no explicit phrase
        # supports it: the bonus is withheld rather than trusted.
        reasons.append("hiring_evidence_without_explicit_phrase")

    total = round(sum(breakdown.values()), 2)
    return ScoreResult(
        score=total,
        classification=classification,
        breakdown=breakdown,
        matched_keywords=sorted(set(matched)),
        rejection_reasons=reasons,
        evidence={
            "families": sorted(families),
            "company_context": bool(company_context),
            "hiring_evidence_phrases": evidence_phrases,
            "rule": classification.label,
        },
        confidence=classification.confidence,
    )
