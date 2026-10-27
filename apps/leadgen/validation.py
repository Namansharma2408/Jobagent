"""Validation pipeline: profile, employment, company and hiring evidence.

Validation never invents data.  When a fact cannot be verified the
record says so explicitly (``profile_url_status``, an empty evidence
block, ``needs_review``) instead of carrying a plausible-looking
default.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, urlunparse

from apps.leadgen.companies import (
    ELIGIBLE,
    INELIGIBLE,
    UNKNOWN,
    assess_size,
    classify_industry,
    is_target_industry,
    size_eligibility,
)
from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    PERSONA_UNCLASSIFIED,
    VERIFICATION_PARTIAL,
    VERIFICATION_REJECTED,
    VERIFICATION_REVIEW,
    VERIFICATION_UNVERIFIED,
    VERIFICATION_VERIFIED,
)


#: Hosts that may carry a professional person profile.
DEFAULT_PROFILE_HOSTS: tuple[str, ...] = ("linkedin.com",)

#: LinkedIn paths that are *not* a person profile.
_NON_PROFILE_LINKEDIN_PATHS = ("/company/", "/jobs/", "/school/", "/posts/", "/jobs/view")

_LINKEDIN_IN_PATH = re.compile(r"^/in/([^/?#]+)")
_LINKEDIN_PUB_PATH = re.compile(r"^/pub/([^/?#]+)")

#: How old an employment observation may be before it is "stale".
DEFAULT_MAX_EMPLOYMENT_AGE_DAYS = 540

PROFILE_VERIFIED = "verified"
PROFILE_UNVERIFIED = "unverified"
PROFILE_INVALID = "invalid"
PROFILE_MISSING = "missing"


@dataclass
class ProfileValidation:
    url: str = ""
    status: str = PROFILE_MISSING
    identifier: str | None = None
    reason: str = ""

    @property
    def is_usable(self) -> bool:
        return self.status == PROFILE_VERIFIED


def normalize_profile_url(
    url: str | None,
    *,
    allowed_hosts: tuple[str, ...] = DEFAULT_PROFILE_HOSTS,
) -> ProfileValidation:
    """Validate and canonicalize a professional profile URL.

    The canonical form of a LinkedIn profile is
    ``https://www.linkedin.com/in/<slug>``.  A company page, a job page
    or a malformed URL is reported as invalid - identifiers are never
    invented.
    """
    raw = (url or "").strip()
    if not raw:
        return ProfileValidation(status=PROFILE_MISSING, reason="no profile URL supplied")

    if raw.startswith("//"):
        raw = f"https:{raw}"
    if raw.startswith("/"):
        raw = f"https://www.linkedin.com{raw}"
    if "://" not in raw:
        raw = f"https://{raw}"

    try:
        parsed = urlparse(raw)
    except ValueError:
        return ProfileValidation(url=raw, status=PROFILE_INVALID, reason="unparsable URL")

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ProfileValidation(url=raw, status=PROFILE_INVALID, reason="not an http(s) URL")

    host = parsed.netloc.lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    if not host or " " in host or "_" in host:
        return ProfileValidation(url=raw, status=PROFILE_INVALID, reason="not a valid URL")

    path = parsed.path or ""
    lowered = path.lower()

    if "linkedin.com" in host:
        if any(lowered.startswith(prefix) for prefix in _NON_PROFILE_LINKEDIN_PATHS):
            return ProfileValidation(
                url=raw,
                status=PROFILE_INVALID,
                reason="URL is not a person profile (company/job/school page)",
            )
        match = _LINKEDIN_IN_PATH.match(lowered)
        if match:
            slug = match.group(1).strip("/")
            canonical = urlunparse(("https", "www.linkedin.com", f"/in/{slug}", "", "", ""))
            return ProfileValidation(
                url=canonical, status=PROFILE_VERIFIED, identifier=slug
            )
        pub = _LINKEDIN_PUB_PATH.match(lowered)
        if pub:
            slug = pub.group(1).strip("/")
            canonical = urlunparse(("https", "www.linkedin.com", f"/in/{slug}", "", "", ""))
            return ProfileValidation(
                url=canonical, status=PROFILE_VERIFIED, identifier=slug
            )
        return ProfileValidation(
            url=raw, status=PROFILE_INVALID, reason="not a LinkedIn person profile path"
        )

    if any(host == allowed or host.endswith("." + allowed) for allowed in allowed_hosts):
        canonical = urlunparse(("https", host, path.rstrip("/") or "/", "", "", ""))
        return ProfileValidation(url=canonical, status=PROFILE_VERIFIED)

    return ProfileValidation(
        url=raw,
        status=PROFILE_UNVERIFIED,
        reason=f"host '{host}' is not an allowed professional profile host",
    )


@dataclass
class EmploymentValidation:
    is_current: bool = True
    is_stale: bool = False
    age_days: int | None = None
    reason: str = ""

    @property
    def confidence_penalty(self) -> float:
        return 0.35 if self.is_stale else 0.0


def validate_employment(
    *,
    observed_at: datetime | None,
    last_verified_at: datetime | None = None,
    title_looks_historical: bool = False,
    now: datetime | None = None,
    max_age_days: int = DEFAULT_MAX_EMPLOYMENT_AGE_DAYS,
) -> EmploymentValidation:
    """Check whether the employment observation is still usable."""
    reference = now or datetime.now(timezone.utc)
    moment = last_verified_at or observed_at
    if moment is None:
        return EmploymentValidation(
            is_current=not title_looks_historical,
            is_stale=False,
            reason="no observation date - employment not verified",
        )
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    age_days = (reference - moment).days
    stale = age_days > max_age_days
    reasons = []
    if stale:
        reasons.append(f"employment observation is {age_days} days old")
    if title_looks_historical:
        reasons.append("title looks historical")
    return EmploymentValidation(
        is_current=not stale and not title_looks_historical,
        is_stale=stale,
        age_days=age_days,
        reason="; ".join(reasons),
    )


@dataclass
class HiringEvidence:
    method: str = "none"
    strength: float = 0.0
    detail: str = ""
    job_postings_url: str = ""
    job_families: list[str] = field(default_factory=list)
    claims_active_hiring: bool = False

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "strength": round(self.strength, 3),
            "detail": self.detail,
            "job_postings_url": self.job_postings_url,
            "job_families": list(self.job_families),
            "claims_active_hiring": self.claims_active_hiring,
        }


def assess_hiring_evidence(
    *,
    job_postings_url: str | None,
    job_families: list[str] | None,
    persona: str,
    title: str | None = None,
) -> HiringEvidence:
    """Record what - if anything - shows that this person is hiring.

    A job-postings URL is public hiring evidence.  A title alone is
    *not*: it shows responsibility, not an open requisition, and the
    evidence block says so.
    """
    url = (job_postings_url or "").strip()
    families = [f for f in (job_families or []) if f]
    if url:
        return HiringEvidence(
            method="public_job_postings",
            strength=0.9 if families else 0.75,
            detail=(
                f"public job postings at {url}"
                + (f" covering {', '.join(families)}" if families else "")
            ),
            job_postings_url=url,
            job_families=families,
            claims_active_hiring=True,
        )
    if persona in (PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C):
        return HiringEvidence(
            method="role_implied_responsibility",
            strength=0.35,
            detail=(
                f"role '{title or ''}' implies technical hiring responsibility; "
                "no public posting verified"
            ),
            job_families=families,
            claims_active_hiring=False,
        )
    return HiringEvidence(
        method="none",
        strength=0.0,
        detail="no hiring evidence recorded",
        job_families=families,
        claims_active_hiring=False,
    )


@dataclass
class CompanyValidation:
    size_eligibility: str = UNKNOWN
    size_confidence: str = "unknown"
    size_band: str | None = None
    industry: str | None = None
    industry_is_target: bool = False
    needs_review: bool = False
    reasons: list[str] = field(default_factory=list)

    @property
    def is_eligible(self) -> bool:
        return self.size_eligibility == ELIGIBLE


def validate_company(
    *,
    employee_count_exact: int | None,
    employee_count_min: int | None,
    employee_count_max: int | None,
    industry: str | None,
    min_employees: int = 50,
    max_employees: int = 5000,
    reported_exact: int | None = None,
    reported_min: int | None = None,
    reported_max: int | None = None,
) -> CompanyValidation:
    """Validate the company behind a contact."""
    assessment = assess_size(
        exact=employee_count_exact,
        minimum=employee_count_min,
        maximum=employee_count_max,
        reported_exact=reported_exact,
        reported_min=reported_min,
        reported_max=reported_max,
        min_employees=min_employees,
        max_employees=max_employees,
    )
    canonical_industry = classify_industry(industry) or (industry or None)
    reasons: list[str] = []
    needs_review = False

    if assessment.eligibility == UNKNOWN:
        needs_review = True
        reasons.append(assessment.detail or "employee count unknown")
    if assessment.conflict:
        needs_review = True
        reasons.append(assessment.detail)

    return CompanyValidation(
        size_eligibility=assessment.eligibility,
        size_confidence=assessment.confidence,
        size_band=assessment.band,
        industry=canonical_industry,
        industry_is_target=is_target_industry(canonical_industry),
        needs_review=needs_review,
        reasons=reasons,
    )


@dataclass
class ContactValidation:
    verification_status: str = VERIFICATION_UNVERIFIED
    confidence_score: float = 0.0
    confidence_level: str = "low"
    profile_status: str = PROFILE_MISSING
    hiring_evidence: HiringEvidence = field(default_factory=HiringEvidence)
    employment: EmploymentValidation = field(default_factory=EmploymentValidation)
    company: CompanyValidation = field(default_factory=CompanyValidation)
    reasons: list[str] = field(default_factory=list)
    needs_review: bool = False

    @property
    def is_rejected(self) -> bool:
        return self.verification_status == VERIFICATION_REJECTED


def _confidence_level(score: float, thresholds: dict[str, float] | None = None) -> str:
    limits = thresholds or {"high": 0.8, "medium": 0.5}
    if score >= limits.get("high", 0.8):
        return "high"
    if score >= limits.get("medium", 0.5):
        return "medium"
    return "low"


def validate_contact(
    *,
    full_name: str,
    current_job_title: str | None,
    profile_url: str | None,
    persona: str,
    employment: EmploymentValidation,
    hiring_evidence: HiringEvidence,
    company: CompanyValidation,
    profile_hosts: tuple[str, ...] = DEFAULT_PROFILE_HOSTS,
    confidence_thresholds: dict[str, float] | None = None,
) -> ContactValidation:
    """Combine the individual checks into a verification verdict."""
    reasons: list[str] = []
    score = 0.0
    status = VERIFICATION_UNVERIFIED

    profile = normalize_profile_url(profile_url, allowed_hosts=profile_hosts)
    if profile.status == PROFILE_VERIFIED:
        score += 0.3
    elif profile.status == PROFILE_UNVERIFIED:
        score += 0.1
        reasons.append(profile.reason)
    elif profile.status == PROFILE_INVALID:
        reasons.append(profile.reason)
    else:
        reasons.append("no professional profile URL - identity not confirmed")

    if employment.is_current:
        score += 0.2
    else:
        reasons.append(employment.reason or "employment record is not current")

    if persona in (PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C):
        score += 0.2
    elif persona == PERSONA_UNCLASSIFIED:
        reasons.append("title did not match any persona")

    score += min(hiring_evidence.strength, 0.2)

    if company.size_eligibility == ELIGIBLE:
        score += 0.1
    elif company.size_eligibility == INELIGIBLE:
        reasons.append("company size outside the configured range")
    else:
        reasons.append("company size unknown")

    if not (full_name or "").strip():
        reasons.append("missing name")

    needs_review = False
    if company.needs_review:
        needs_review = True
        reasons.extend(company.reasons)
    if profile.status in (PROFILE_MISSING, PROFILE_INVALID):
        needs_review = True
    if employment.is_stale:
        needs_review = True
    if not employment.is_current:
        # The role is not current (a historical title, or a stale
        # observation): the person cannot be treated as an active
        # hiring decision-maker.
        needs_review = True
    if persona == PERSONA_UNCLASSIFIED:
        needs_review = True

    if persona == PERSONA_UNCLASSIFIED:
        status = VERIFICATION_REVIEW
    elif company.size_eligibility == INELIGIBLE:
        status = VERIFICATION_REJECTED
    elif needs_review:
        status = VERIFICATION_REVIEW
    elif profile.status == PROFILE_VERIFIED and employment.is_current:
        status = VERIFICATION_VERIFIED
    else:
        status = VERIFICATION_PARTIAL

    return ContactValidation(
        verification_status=status,
        confidence_score=round(min(score, 1.0), 3),
        confidence_level=_confidence_level(score, confidence_thresholds),
        profile_status=profile.status,
        hiring_evidence=hiring_evidence,
        employment=employment,
        company=company,
        reasons=reasons,
        needs_review=needs_review,
    )


def stale_cutoff(now: datetime | None = None, days: int = DEFAULT_MAX_EMPLOYMENT_AGE_DAYS) -> datetime:
    reference = now or datetime.now(timezone.utc)
    return reference - timedelta(days=days)


def size_only_eligibility(
    *,
    exact: int | None,
    minimum: int | None,
    maximum: int | None,
    min_employees: int = 50,
    max_employees: int = 5000,
) -> str:
    """Thin wrapper used by the model property."""
    return size_eligibility(
        exact=exact,
        minimum=minimum,
        maximum=maximum,
        min_employees=min_employees,
        max_employees=max_employees,
    )
