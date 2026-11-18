"""Local eligibility evaluation for Indeed jobs.

This module evaluates evidence already present on a job card or listing.
It never invents missing attributes and never treats unknown values as
negative. Hard disqualifiers are kept separate from ranking scores.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


MATCH = "MATCH"
REJECT = "REJECT"
REVIEW = "REVIEW"
UNKNOWN = "UNKNOWN"

TARGET_TITLES = (
    "software engineer",
    "backend engineer",
    "full stack developer",
    "python developer",
    "ai engineer",
)

REMOTE_MARKERS = ("remote", "work from home", "wfh")
ONSITE_ONLY_MARKERS = ("on-site only", "onsite only", "no remote")


@dataclass
class EligibilityResult:
    decision: str
    score: float
    reasons: list[str] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)


def _text(job: Any, key: str) -> str:
    if isinstance(job, dict):
        return str(job.get(key) or "")
    return str(getattr(job, key, "") or "")


def evaluate(job: Any) -> EligibilityResult:
    reasons: list[str] = []
    score = 0.0
    evidence: dict[str, Any] = {}

    title = _text(job, "title").lower()
    location = _text(job, "location").lower()
    remote = bool(getattr(job, "remote", False)) if not isinstance(job, dict) else bool(job.get("remote", False))
    # remote may be inferred from location text
    if "remote" in location:
        remote = True
    evidence["title"] = title
    evidence["location"] = location
    evidence["remote"] = remote

    # Role relevance
    role_match = any(t in title for t in TARGET_TITLES)
    if role_match:
        score += 40.0
        reasons.append("role_relevant")
    else:
        reasons.append("role_uncertain")
    evidence["role_match"] = role_match

    # Work arrangement (all arrangements allowed; remote is a bonus)
    if remote:
        score += 10.0
        reasons.append("remote_available")
    else:
        reasons.append("arrangement_unknown_or_onsite")

    # Experience: unknown -> not negative
    exp = None
    if isinstance(job, dict):
        exp = job.get("experience_years")
    else:
        exp = getattr(job, "experience_years", None)
    evidence["experience_years"] = exp
    if exp is None:
        reasons.append("experience_unknown_retained")
    elif isinstance(exp, (int, float)) and exp <= 3:
        score += 20.0
        reasons.append("experience_within_range")
    elif isinstance(exp, (int, float)) and exp > 3:
        reasons.append("experience_above_range")
        return EligibilityResult(REJECT, score, reasons + ["experience_disqualifier"], evidence)

    # Sponsorship / work authorization: unknown retained
    sponsorship = None
    if isinstance(job, dict):
        sponsorship = job.get("sponsorship")
    else:
        sponsorship = getattr(job, "sponsorship", None)
    evidence["sponsorship"] = sponsorship
    if sponsorship is True:
        score += 15.0
        reasons.append("sponsorship_available")
    elif sponsorship is False:
        reasons.append("sponsorship_unavailable")
        return EligibilityResult(REJECT, score, reasons + ["sponsorship_disqualifier"], evidence)
    else:
        reasons.append("sponsorship_unknown_retained")

    # Posting freshness: unknown retained
    fresh = None
    if isinstance(job, dict):
        fresh = job.get("posted_days_ago")
    else:
        fresh = getattr(job, "posted_days_ago", None)
    evidence["posted_days_ago"] = fresh
    if fresh is None:
        reasons.append("freshness_unknown_retained")
    elif isinstance(fresh, (int, float)) and fresh <= 7:
        score += 15.0
        reasons.append("fresh_posting")
    else:
        reasons.append("stale_posting")

    # Decision
    if "experience_disqualifier" in reasons or "sponsorship_disqualifier" in reasons:
        decision = REJECT
    elif not role_match:
        decision = REVIEW
    elif score >= 60:
        decision = MATCH
    else:
        decision = UNKNOWN

    return EligibilityResult(decision, round(score, 2), reasons, evidence)
