"""Explainable target eligibility + ranking.

Pipeline stage after role classification:
    People extracted
    -> role classification
    -> eligibility filtering (this module)
    -> deterministic ranking (this module)
    -> top N targets per company (cap_targets / select_targets)
    -> existing connection-state inspection (people_workflow, unchanged)

Eligibility (conservative, explicit):
    Only FOUNDER / ENGINEERING / RECRUITING with confidence >=
    MIN_ELIGIBLE_CONFIDENCE are eligible. EXCLUDED / UNKNOWN /
    missing / invalid categories are never eligible. UNKNOWN is never
    "rescued" by ranking.

    The threshold rejects uncertain classifications while allowing strong
    real-world classifications:
      Senior Software Engineer (0.95), Senior AI Forward Deployed
      Engineer (0.95), CTO (0.95), Founder (0.95),
      Technical Recruiter (0.93) all pass.
    Classifier UNKNOWN confidences max out at ~0.65 and fuzzy positives
    sit at 0.78, so 0.75 is the explicit conservative cut.

Ranking priority (highest to lowest, deterministic):
    1. Founder / Co-Founder                                  (95)
    2. CTO / technical founder                               (92)
    3. VP / Head / Director of Engineering                   (88)
    4. Engineering Manager / Engineering Lead                (84)
    5. Technical Recruiting (Technical/Engineering Recruiter,  (70/62)
       Talent Acquisition, Recruiting leadership)
    6. Staff / Principal / Senior Engineer                   (58)
    7. Other Engineering                                     (48)
    8. Other Recruiting (generic HR / People / Hiring)       (42)

Scores reuse the project's existing model (95 founder, 88 eng
leadership, 70 recruiting leadership, 62 recruiting role, 58 senior,
48 engineering) and only add the missing splits (92 CTO, 84 eng
management, 42 other-recruiting, 94 founder/executive fallback) so the
required 8-level order holds without replacing the model.

Determinism: no LLM, no network, no randomness. Sort key is
(-score, name.lower(), profile_url). Dedupe by normalized LinkedIn
profile URL before ranking; the same profile never appears twice.

Company association (current vs historical) is owned by the classifier
(extract_current_role + company_qualifier_rule). Ranking consumes the
classifier result and never re-implements founder-vs-history logic:
an ENGINEERING candidate with historical founder wording still ranks
as engineering, never as founder.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from apps.outreach.classification import (
    RoleCategory,
    RoleClassification,
    classify_role,
)

try:  # Canonical URL dedupe; local only, no network.
    from apps.outreach.people_parser import canonical_profile_url
except Exception:  # pragma: no cover - parser always present in practice

    def canonical_profile_url(url: str) -> str:  # type: ignore[no-redef]
        return (url or "").strip()


# ---------------------------------------------------------------------------
# Eligibility threshold (explicit, conservative).
# ---------------------------------------------------------------------------

#: Minimum classifier confidence for target eligibility.
#: Rationale: strong real-world classifications emit 0.92-0.95, fuzzy
#: positives 0.78, UNKNOWN at most ~0.65. 0.75 therefore rejects uncertain
#: classifications while allowing every strong example in the spec.
MIN_ELIGIBLE_CONFIDENCE: float = 0.75

#: Category values eligible for outreach. EXCLUDED / UNKNOWN never eligible.
ELIGIBLE_CATEGORY_VALUES: frozenset[str] = frozenset(
    {"FOUNDER", "ENGINEERING", "RECRUITING"}
)


def is_eligible(classification: RoleClassification | None) -> bool:
    """Return True iff the classification is an eligible outreach target."""
    if classification is None:
        return False
    try:
        value = classification.category.value
    except Exception:
        return False
    if value not in ELIGIBLE_CATEGORY_VALUES:
        return False
    try:
        confidence = float(classification.confidence)
    except Exception:
        return False
    return confidence >= MIN_ELIGIBLE_CONFIDENCE


@dataclass(frozen=True)
class RankedCandidate:
    name: str
    profile_url: str
    title: str
    category: RoleCategory
    score: int
    reason: str
    confidence: float
    company: str = ""
    evidence: str = ""
    source: str = ""
    current_role: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "profile_url": self.profile_url,
            "title": self.title,
            "category": self.category.value,
            "score": self.score,
            "reason": self.reason,
            "confidence": self.confidence,
            "company": self.company,
            "evidence": self.evidence,
            "source": self.source,
            "current_role": self.current_role,
        }


# ---------------------------------------------------------------------------
# Title signals (specific role phrases only -- never generic AI/startup/
# technology/product/software/building keywords).
# ---------------------------------------------------------------------------

_FOUNDER_RE = re.compile(
    r"\b(founder|founders|co[\-\s]?founder|cofounder|co\s+founder)\b",
    re.IGNORECASE,
)
_CTO_RE = re.compile(
    r"\b(cto|chief\s+technolog\w*|chief\s+technical(\s+officer)?|"
    r"technical\s+founder)\b",
    re.IGNORECASE,
)
_VP_HEAD_DIRECTOR_RE = re.compile(
    r"\b(vp\s+(of\s+)?engineering|vice\s+president\s+(of\s+)?engineering|"
    r"head\s+of\s+(engineering|technology)|"
    r"director\s+of\s+(engineering|technology|software\s+engineering)|"
    r"engineering\s+director|director\s+of\s+technology)\b",
    re.IGNORECASE,
)
_MANAGER_LEAD_RE = re.compile(
    r"\b(engineering\s+manager|software\s+engineering\s+manager|"
    r"engineering\s+lead|engineering\s+leader|engineering\s+leadership|"
    r"technical\s+lead|tech\s+lead)\b",
    re.IGNORECASE,
)
_FOUNDING_ENGINEER_RE = re.compile(
    r"\bfounding\b.{0,40}\b(engineer|engineers|developer|developers|"
    r"programmer|sre)\b",
    re.IGNORECASE,
)
_ENGINEERING_LEADER_ROLE_RE = re.compile(
    r"\bengineering\s+(leader|leadership)\b",
    re.IGNORECASE,
)
_RECRUITING_LEADERSHIP_RE = re.compile(
    r"\b(head\s+of\s+talent|head\s+of\s+recruiting|"
    r"recruiting\s+manager|talent\s+lead)\b",
    re.IGNORECASE,
)
_TECHNICAL_RECRUITING_RE = re.compile(
    r"\b(technical\s+recruiter|engineering\s+recruiter|"
    r"talent\s+acquisition|technical\s+talent|"
    r"recruitment\s+lead|talent\s+acquisition\s+specialist|"
    r"recruiter|recruiting)\b",
    re.IGNORECASE,
)
_SENIOR_RE = re.compile(
    r"\b(senior|staff|principal|lead)\b", re.IGNORECASE
)


def _classification_signals(classification: RoleClassification) -> tuple[str, ...]:
    try:
        sigs = getattr(classification, "signals", ()) or ()
    except Exception:
        return ()
    if isinstance(sigs, str):
        return (sigs,)
    try:
        return tuple(sigs)
    except Exception:
        return ()


def rank_score(
    classification: RoleClassification, title: str = ""
) -> tuple[int, str]:
    """Return (score, reason) for a classified candidate.

    Category-gated: an ENGINEERING candidate never receives a founder
    score even when the raw title contains historical founder wording;
    the classifier's category is authoritative. Explicit classification
    signals (CTO, ENGINEERING_LEADERSHIP, FOUNDING_ENGINEER, ...) take
    precedence over raw-title regex so truncated parser titles (e.g.
    'Building Stork' with headline 'Building Stork | CTO') still rank
    at the correct leadership tier.
    """
    cat = classification.category
    try:
        value = cat.value
    except Exception:
        return 0, ""
    t = title or ""
    # Combine title + classifier evidence for regex fallback (deterministic).
    try:
        evidence_text = " ".join(
            [
                t,
                str(getattr(classification, "current_role", "") or ""),
                str(getattr(classification, "evidence", "") or ""),
            ]
        )
    except Exception:
        evidence_text = t
    signals = _classification_signals(classification)
    def has(name):
        return name in signals

    # --- FOUNDER: always outranks every non-founder (min 94 > max 92) ---
    if value == "FOUNDER":
        if _FOUNDER_RE.search(t) or _FOUNDER_RE.search(evidence_text):
            return 95, "Founder / Co-Founder priority"
        # CEO / executive fallback within FOUNDER (still outranks CTO 92).
        return 94, "Founder / executive priority"

    # --- ENGINEERING: CTO > VP/Head/Director > Manager/Lead/Leader >
    # --- Founding > Senior/Staff/Principal > Other ---
    if value == "ENGINEERING":
        if has("CTO") or _CTO_RE.search(evidence_text):
            return 92, "CTO / technical founder"
        if _VP_HEAD_DIRECTOR_RE.search(evidence_text):
            return 88, "Engineering leadership"
        if has("ENGINEERING_LEADERSHIP") and not (
            _MANAGER_LEAD_RE.search(evidence_text)
            or _VP_HEAD_DIRECTOR_RE.search(evidence_text)
            or _FOUNDING_ENGINEER_RE.search(evidence_text)
        ):
            # Leadership signal without a finer title hint (e.g. signal-only
            # fallback): rank at management tier, above founding/generic.
            if _ENGINEERING_LEADER_ROLE_RE.search(evidence_text):
                return 84, "Engineering leadership role"
            return 84, "Engineering management"
        if _MANAGER_LEAD_RE.search(evidence_text):
            if _ENGINEERING_LEADER_ROLE_RE.search(evidence_text):
                return 84, "Engineering leadership role"
            return 84, "Engineering management"
        if has("FOUNDING_ENGINEER") or _FOUNDING_ENGINEER_RE.search(
            evidence_text
        ):
            return 81, "Founding engineering role"
        if _SENIOR_RE.search(evidence_text):
            return 58, "Senior engineering role"
        return 48, "Engineering role"

    # --- RECRUITING: technical (70/62) > senior-eng threshold; other last ---
    if value == "RECRUITING":
        if _RECRUITING_LEADERSHIP_RE.search(t):
            return 70, "Technical recruiting role"
        if _TECHNICAL_RECRUITING_RE.search(t):
            return 62, "Technical recruiting role"
        return 42, "Recruiting role"

    # UNKNOWN, EXCLUDED (and deprecated OTHER -> UNKNOWN) never rank.
    return 0, ""


def _dedupe_key(profile_url: str) -> str:
    try:
        canonical = canonical_profile_url(profile_url or "")
    except Exception:
        canonical = (profile_url or "").strip()
    return canonical or (profile_url or "").strip()


def rank_candidates(
    records: list[dict],
) -> list[RankedCandidate]:
    """Classify + eligibility-filter + dedupe + deterministically rank.

    - Only FOUNDER / ENGINEERING / RECRUITING with confidence >=
      MIN_ELIGIBLE_CONFIDENCE survive (no UNKNOWN rescue).
    - Deduplicated by normalized LinkedIn profile URL (first wins).
    - Sorted by (-score, name.lower(), profile_url) -- fully deterministic.
    """
    seen_urls: set[str] = set()
    ranked: list[RankedCandidate] = []
    for rec in records or []:
        raw_url = rec.get("profile_url") or rec.get("profileUrl") or ""
        key = _dedupe_key(raw_url)
        if key and key in seen_urls:
            continue
        title = rec.get("title") or rec.get("headline") or ""
        classification = rec.get("classification")
        if classification is None:
            try:
                classification = classify_role(
                    title,
                    rec.get("headline", ""),
                    company_name=rec.get("company_name", ""),
                )
            except Exception:
                continue
        if not is_eligible(classification):
            continue
        score, reason = rank_score(classification, title)
        if score <= 0 or not reason:
            continue
        profile_url = key or raw_url
        name = rec.get("name", "")
        ranked.append(
            RankedCandidate(
                name=name,
                profile_url=profile_url,
                title=title,
                category=classification.category,
                score=score,
                reason=reason,
                confidence=float(classification.confidence),
                company=rec.get("company_name", rec.get("company", "")),
                evidence=getattr(classification, "evidence", "") or "",
                source=getattr(classification, "source", "") or "",
                current_role=getattr(classification, "current_role", "") or "",
            )
        )
        if key:
            seen_urls.add(key)
    ranked.sort(key=lambda r: (-r.score, (r.name or "").lower(), r.profile_url))
    return ranked


def cap_targets(
    ranked: list[RankedCandidate], max_targets: int
) -> list[RankedCandidate]:
    """Take the top N already-eligible/ranked candidates."""
    return ranked[: max(0, max_targets)]


def select_targets(
    records: list[dict], max_targets: int
) -> list[RankedCandidate]:
    """Eligibility-filter + rank + cap in one step (counts only eligible)."""
    return cap_targets(rank_candidates(records), max_targets)
