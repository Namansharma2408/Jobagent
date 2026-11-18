"""Company qualification: configurable scoring + hard rejection gates.

Weights and thresholds live in ``config/automation.yaml → companyIntel``.
Hard gates reject *before* the weighted score — a high score never rescues
a gated company.

Company qualification is independent of job matching: a top company does
not imply every role there is suitable.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from django.db import transaction

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanyQualification,
    CompanyScoreHistory,
    CompanySourceRecord,
)
from apps.leadgen.models import Company
from apps.pacing.config import get_automation_config

logger = logging.getLogger(__name__)

_DEFAULT_WEIGHTS = {
    "hiringActivity": 25,
    "roleRelevance": 25,
    "credibility": 20,
    "compensation": 10,
    "location": 10,
    "activity": 10,
}
_DEFAULT_KEYWORDS = [
    "software", "engineer", "developer", "machine learning", "ml", "ai",
    "data", "backend", "frontend", "full stack", "platform", "devops",
    "sre", "infrastructure", "security",
]


# Match country names and unambiguous abbreviations as complete tokens.
# Do not use ambiguous two-letter country codes such as "in", "ca", or "de"
# against free-form location strings.
_COUNTRY_SYNONYMS = {
    "us": (
        "united states",
        "united states of america",
        "usa",
        "u.s.a",
        "u.s.",
        "us",
    ),
    "in": ("india",),
    "id": ("indonesia", "jakarta"),
    "sg": ("singapore",),
    "gb": ("united kingdom", "great britain", "uk", "london"),
    "de": ("germany", "berlin"),
    "fr": ("france", "paris"),
    "ca": ("canada",),
    "au": ("australia",),
    "pl": ("poland",),
    "nl": ("netherlands", "the netherlands", "amsterdam"),
}


def _contains_location_phrase(location: str, phrase: str) -> bool:
    """Match a phrase at token boundaries, not as an arbitrary substring."""
    escaped = re.escape(phrase.casefold())
    pattern = rf"(?<![a-z]){escaped}(?![a-z])"
    return re.search(pattern, location) is not None


def location_eligible(opportunities, eligible: list[str]) -> bool:
    if not eligible:
        return True

    if not opportunities:
        return True  # No location evidence; preserve existing policy.

    for opportunity in opportunities:
        if opportunity.remote is True:
            return True

        location = (opportunity.location or "").casefold().strip()
        if not location:
            continue

        for country in eligible:
            country = country.casefold().strip()
            synonyms = _COUNTRY_SYNONYMS.get(country, (country,))

            if any(
                _contains_location_phrase(location, synonym)
                for synonym in synonyms
            ):
                return True

    return False

def company_intel_config() -> dict[str, Any]:
    raw = get_automation_config().extra.get("companyIntel") or {}
    return raw if isinstance(raw, dict) else {}


def _weights() -> dict[str, float]:
    cfg = company_intel_config()
    weights = dict(_DEFAULT_WEIGHTS)
    for key, value in (cfg.get("weights") or {}).items():
        try:
            weights[key] = float(value)
        except (TypeError, ValueError):
            continue
    return weights


def _keywords() -> list[str]:
    cfg = company_intel_config()
    value = cfg.get("targetRoleKeywords")
    if isinstance(value, list) and value:
        return [str(v).casefold() for v in value]
    return list(_DEFAULT_KEYWORDS)


def _matches_role_keyword(title: str | None, keywords: list[str]) -> bool:
    """Match configured role keywords as whole words or complete phrases."""
    normalized_title = (title or "").casefold().strip()
    if not normalized_title:
        return False

    for keyword in keywords:
        keyword = str(keyword).casefold().strip()
        if not keyword:
            continue

        pattern = rf"(?<![a-z0-9]){re.escape(keyword)}(?![a-z0-9])"
        if re.search(pattern, normalized_title):
            return True

    return False


def _eligible_countries() -> list[str]:
    cfg = company_intel_config()
    value = cfg.get("eligibleCountries")
    if isinstance(value, list):
        return [str(v).casefold() for v in value]
    return []


def _thresholds() -> tuple[float, float, float]:
    cfg = company_intel_config()

    def num(key: str, default: float) -> float:
        try:
            return float(cfg.get(key, default))
        except (TypeError, ValueError):
            return default

    return (
        num("priorityA", 75.0),
        num("priorityB", 55.0),
        num("reviewThreshold", 35.0),
    )


_BATCH_RE = re.compile(r"^([SW])(\d{2})$")


def _batch_age_years(batch: str | None) -> float | None:
    """Years since the batch's start (Winter Jan, Summer Jun of batch year)."""
    if not batch:
        return None
    match = _BATCH_RE.match(batch.strip().upper())
    if not match:
        return None
    year = 2000 + int(match.group(2))
    month = 1 if match.group(1) == "W" else 6
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    return max(0.0, (now - start).days / 365.25)


@dataclass
class QualificationResult:
    status: str
    score: float
    breakdown: dict[str, float] = field(default_factory=dict)
    rejection_reasons: list[str] = field(default_factory=list)
    weights_snapshot: dict[str, float] = field(default_factory=dict)


def _hiring_activity(opportunities, waas_is_hiring: bool | None) -> float:
    active = [o for o in opportunities if o.status == "active"]
    count = len(active)
    if count >= 3:
        return 100.0
    if count == 2:
        return 85.0
    if count == 1:
        return 70.0
    if waas_is_hiring:
        return 30.0  # badge only — never full credit
    return 0.0


def _role_relevance(opportunities) -> float:
    keywords = _keywords()
    active = [o for o in opportunities if o.status == "active"]
    if not active:
        return 0.0

    matches = sum(
        1
        for opportunity in active
        if _matches_role_keyword(
            opportunity.normalized_title or opportunity.title or "",
            keywords,
        )
    )

    if matches == 0:
        return 10.0
    if matches == 1:
        return 60.0
    if matches == 2:
        return 80.0
    return 100.0


def _credibility(company: Company, record) -> float:
    score = 0.0
    if company.website:
        score += 20.0
    if record is not None:
        score += 20.0  # official Waas/YC presence
        batch = record.yc_batch
    else:
        batch = None
    age = _batch_age_years(batch)
    if age is not None:
        if age <= 2:
            score += 40.0
        elif age <= 4:
            score += 30.0
        elif age <= 8:
            score += 20.0
        else:
            score += 10.0
    size = company.employee_count_exact
    if size is None and company.employee_count_min is not None:
        size = company.employee_count_min
    if size is not None:
        if 10 <= size <= 200:
            score += 20.0
        elif 5 <= size <= 1000:
            score += 12.0
        else:
            score += 5.0
    return min(score, 100.0)


def _compensation(opportunities) -> float:
    active = [o for o in opportunities if o.status == "active"]
    if any(o.salary_min for o in active):
        return 100.0
    return 40.0  # undisclosed — not a penalty, just no signal


def _location_score(opportunities, eligible: list[str]) -> float:
    if not opportunities:
        return 60.0
    remote = [o for o in opportunities if o.remote]
    if remote:
        return 100.0
    if eligible and location_eligible(opportunities, eligible):
        return 80.0
    return 60.0


def _activity_score(opportunities, record) -> float:
    active = [o for o in opportunities if o.status == "active"]
    if not active:
        return 20.0
    fresh = sum(1 for o in active)
    return min(100.0, 40.0 + 20.0 * fresh)


def qualify_company(
    company: Company, *, trigger: str = "manual", dry_run: bool = False
) -> CompanyQualification:
    """Score one company. Marker-aware: a loop-marked calling thread is
    re-dispatched to a dedicated worker thread so the ORM never runs in the
    event-loop thread."""
    return run_orm_safely(
        lambda: _qualify_company(company, trigger=trigger, dry_run=dry_run)
    )


def _qualify_company(
    company: Company, *, trigger: str, dry_run: bool
) -> CompanyQualification:
    record = (
        CompanySourceRecord.objects.filter(company=company)
        .order_by("-observed_at")
        .first()
    )
    opportunities = list(CompanyJobOpportunity.objects.filter(company=company))
    weights = _weights()
    eligible = _eligible_countries()

    rejection_reasons: list[str] = []

    active = [o for o in opportunities if o.status == "active"]
    waas_is_hiring = record.is_hiring if record else None

    # ---- hard gates --------------------------------------------------
    if not active and not waas_is_hiring:
        rejection_reasons.append("no_verified_hiring_signal")
    elif not active and waas_is_hiring:
        # Badge present but no verified open job: never ACTIVE-grade.
        logger.info("[company_intel] %s has badge but no visible jobs", company.name)
    if eligible and not location_eligible(opportunities, eligible):
        rejection_reasons.append("location_ineligible")
    keywords = _keywords()
    if active:
        any_role = any(
            _matches_role_keyword(
                opportunity.normalized_title or opportunity.title or "",
                keywords,
            )
            for opportunity in active
        )
        if not any_role:
            rejection_reasons.append("no_relevant_roles")

    # ---- weighted score ----------------------------------------------
    components = {
        "hiringActivity": _hiring_activity(opportunities, waas_is_hiring),
        "roleRelevance": _role_relevance(opportunities),
        "credibility": _credibility(company, record),
        "compensation": _compensation(opportunities),
        "location": _location_score(opportunities, eligible),
        "activity": _activity_score(opportunities, record),
    }
    total_weight = sum(weights.values()) or 1.0
    score = (
        sum(components[name] * weights.get(name, 0.0) for name in components)
        / total_weight
    )

    priority_a, priority_b, review = _thresholds()

    if rejection_reasons:
        status = CompanyQualification.Status.REJECTED
        score = 0.0
    elif score >= priority_a:
        status = CompanyQualification.Status.PRIORITY_A
    elif score >= priority_b:
        status = CompanyQualification.Status.PRIORITY_B
    elif score >= review:
        status = CompanyQualification.Status.REVIEW_REQUIRED
    else:
        status = CompanyQualification.Status.REJECTED
        rejection_reasons.append(f"score_below_{review:.0f}")

    if dry_run:
        return CompanyQualification(
            company=company,
            status=status,
            score=score,
            breakdown={
                name: round(value, 1) for name, value in components.items()
            },
            rejection_reasons=rejection_reasons,
            weights_snapshot=weights,
        )

    with transaction.atomic():
        qualification, _ = CompanyQualification.objects.update_or_create(
            company=company,
            defaults={
                "status": status,
                "score": score,
                "breakdown": {
                    **{name: round(value, 1) for name, value in components.items()},
                },
                "rejection_reasons": rejection_reasons,
                "weights_snapshot": weights,
            },
        )
        CompanyScoreHistory.objects.create(
            company=company,
            score=score,
            status=status,
            trigger=trigger,
            breakdown=qualification.breakdown,
        )
    logger.info(
        "[company_intel] qualify %s -> %s (%.1f) reasons=%s",
        company.name,
        status,
        score,
        rejection_reasons,
    )
    return qualification
