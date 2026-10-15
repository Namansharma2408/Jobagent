"""Good-jobs-only guardrails for Wellfound DOM jobs.

Wraps the shared discovery primitives:

- :class:`apps.discovery.filtering.FilterConfig` /
  :func:`apps.discovery.filtering.evaluate_filters`
- :func:`apps.discovery.scoring.score_job`
- :func:`apps.jobboards.remote_filter.check_job_remote`
- ``config/search_config.json`` (salary floor, keywords, remote-only flag)

Candidate profile (hard-coded policy, documented here so it stays visible):

- ~1 year of experience, student graduating 2027.
- India-only work authorization (no US sponsorship available).

Single entry point: :func:`evaluate_job_fit`.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from apps.discovery.filtering import FilterConfig, evaluate_filters
from apps.jobboards.remote_filter import (
    RemoteOnlyRejection,
    check_job_remote,
    extract_remote_region,
    remote_region_is_eligible,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SEARCH_CONFIG_PATH = REPO_ROOT / "config" / "search_config.json"

#: Candidate has ~1yr experience; anything demanding 5+ yrs is out of reach.
CANDIDATE_YEARS_EXPERIENCE = 1
SENIOR_YOE_DENY_THRESHOLD = 5
SENIOR_YOE_SOFT_THRESHOLD = 3

#: Title tokens that mark a role as senior-family. Matching is done on word
#: boundaries so "leading" does not trip the "lead" token. These roles are
#: NEVER auto-passed (see _SENIOR_TITLE_RE).
_SENIOR_TITLE_TOKENS = (
    "senior",
    "staff",
    "principal",
    "lead",
    "head",
    "director",
    "vp",
    "manager",
    "architect",
    "distinguished",
    "fellow",
    "sr",
    "snr",
)
_SENIOR_TITLE_RE = re.compile(
    r"\b(?:" + r"|".join(re.escape(t) for t in _SENIOR_TITLE_TOKENS) + r")\b",
    re.IGNORECASE,
)
# "sr." with a dot is common in titles ("Sr. Engineer").
_SR_DOT_RE = re.compile(r"\bsr\s*\.", re.IGNORECASE)

#: Junior-friendly title signals. Intern/entry/junior roles are always
#: allowed through the title gate (still subject to YoE / salary / remote).
_JUNIOR_TITLE_RE = re.compile(
    r"\b(?:intern(?:ship)?|entry(?:-?level)?|junior|graduate|grad\b"
    r"|new\s*grad|fresher|trainee|apprentice)\b",
    re.IGNORECASE,
)

#: "founding" is allowed only when the posting does NOT demand 5+ years.
_FOUNDING_RE = re.compile(r"\bfound(?:ing|er)\b|\bco-?founder\b", re.IGNORECASE)

#: Employment types the candidate accepts.
ALLOWED_EMPLOYMENT_TYPES = ("full-time", "contract", "internship")
_ALLOWED_EMPLOYMENT_NORM = {
    "full-time",
    "full time",
    "full_time",
    "contract",
    "internship",
}

#: Years-of-experience demand, e.g. "5+ years of experience", "3 yrs exp".
_YOE_RE = re.compile(
    r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b"
    r"(?:\s*(?:of\s+)?(?:experience|exp)\b)?",
    re.IGNORECASE,
)

#: Signals that a posting is US-only (candidate is India-only authorized).
_US_ONLY_RE = re.compile(
    r"\b(?:us[\s\-]*only|usa[\s\-]*only|us-based[\s\-]*only|u\.s\.[\s\-]*only"
    r"|us\s*citizens?(?:\s*only)?|must\s+be\s+a\s+us\s+citizen"
    r"|authorized\s+to\s+work\s+in\s+the\s+us\b"
    r"|eligible\s+to\s+work\s+in\s+the\s+us\b"
    r"|work\s+authorization\s+in\s+the\s+us\b)\b",
    re.IGNORECASE,
)

#: India / Asia / worldwide allowance signals. NOTE: a bare "remote"
#: mention is deliberately NOT in this set. An explicit US-only demand
#: ("US only", "must be a US citizen", ...) is rejected unless the posting
#: also carries an explicit India/worldwide-inclusive signal; otherwise a
#: stray "remote" word anywhere in the page would overrule a genuine
#: work-authorization restriction.
_INDIA_ELIGIBLE_RE = re.compile(
    r"\b(?:india|indian|asia|apac|asia[ -]?pacific|worldwide|global"
    r"|anywhere|everywhere|distributed"
    r"|work\s+from\s+(?:home|anywhere))\b",
    re.IGNORECASE,
)

#: Sponsorship / US-authorization demands -> defer (candidate cannot satisfy).
#:
#: The leading ``\b`` is load-bearing: page-embedded machine JSON such as
#: ``"visaSponsorship":false`` must never read as a human sponsorship demand
#: (it is structured data, and ``false`` means none is offered anyway).
#: Human prose ("Visa Sponsorship", "will not sponsor", ...) still matches.
_SPONSORSHIP_RE = re.compile(
    r"\b(?:"
    r"sponsorship|will\s+not\s+sponsor|can(?:not|'t)\s+sponsor"
    r"|unable\s+to\s+sponsor|do(?:es)?\s+not\s+sponsor"
    r"|not\s+sponsor(?:ing)?|no\s+sponsorship"
    r"|without\s+sponsorship|requires?\s+sponsorship"
    r"|visa\s+sponsorship|sponsor\s+(?:a\s+)?visa"
    r"|h-?1b\b|tn\s+visa|security\s+clearance"
    r"|must\s+be\s+authorized\s+to\s+work\s+in\s+the\s+us"
    r"|authorized\s+to\s+work\s+in\s+the\s+us"
    r"|us\s+work\s+authorization|us\s+person\b"
    r"|itars?\b|ear\b.*export"
    r")",
    re.IGNORECASE,
)

#: Explicit worldwide/anywhere remote tags. Wellfound lists these as their
#: own location tag (e.g. "Remote (Everywhere)"), so a job that also offers
#: onsite roles elsewhere is still remote-eligible. This is a DOM-pipeline
#: exception only; the global remote_filter policy is unchanged.
_WORLDWIDE_REMOTE_RE = re.compile(
    r"\bremote\s*\((?:everywhere|anywhere)\)\b"
    r"|\bremote\s+(?:everywhere|anywhere|worldwide)\b"
    r"|\bwork\s+from\s+(?:anywhere|everywhere)\b"
    r"|\beverywhere\s*•\s*remote\b",
    re.IGNORECASE,
)

#: Minimum description length (chars) to count as "available".
DESCRIPTION_MIN_CHARS = 50

#: Descriptions at least this long count as complete (a full job
#: description from a detail page). Listing cards carry only snippets.
DOM_FULL_DESCRIPTION_CHARS = 2000

_STAGE_ELIGIBLE = "eligible"
_STAGE_FILTERED = "filtered"
_STAGE_DEFERRED = "deferred"


# ---------------------------------------------------------------------------
# Public types
# ---------------------------------------------------------------------------


@dataclass
class FitDecision:
    """Outcome of :func:`evaluate_job_fit`."""

    eligible: bool
    score_total: float
    reasons: list[str] = field(default_factory=list)
    stage: str = _STAGE_FILTERED
    #: Explainability evidence: matched trigger spans with context, so a
    #: ``sponsorship_us_only_deferred`` (or YoE) decision can be traced to
    #: the exact text that caused it. Keys: ``sponsorship_matches`` (list
    #: of ``{"match", "context"}``), ``yoe_matches`` (list of matched
    #: substrings), ``yoe_max``, ``description_len``, ``haystack_len``.
    evidence: dict[str, Any] = field(default_factory=dict)


def _match_context(haystack: str, start: int, end: int, window: int = 120) -> str:
    return haystack[max(0, start - window) : end + window]


def sponsorship_evidence(text: str, window: int = 120) -> list[dict[str, str]]:
    """Return every sponsorship-gate trigger with surrounding context."""
    return [
        {
            "match": m.group(0),
            "context": _match_context(text, m.start(), m.end(), window),
        }
        for m in _SPONSORSHIP_RE.finditer(text or "")
    ]


def experience_evidence(text: str, window: int = 80) -> tuple[int | None, list[str]]:
    """Return (max YoE demand, matched substrings with context)."""
    matches = [m.group(0) for m in _YOE_RE.finditer(text or "")]
    ymax = _extract_max_yoe(text)
    return ymax, matches


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_search_config(
    override: dict[str, Any] | None = None,
    path: str | Path | None = None,
) -> dict[str, Any]:
    """Load ``config/search_config.json`` with safe defaults."""
    if override is not None:
        return dict(override)
    config_path = Path(path) if path else DEFAULT_SEARCH_CONFIG_PATH
    try:
        return json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _str(obj: Any, name: str) -> str:
    value = _get(obj, name, "")
    return str(value or "")


def _extract_max_yoe(text: str) -> int | None:
    """Return the largest years-of-experience demand found, if any."""
    if not text:
        return None
    matches = _YOE_RE.findall(text)
    if not matches:
        return None
    try:
        return max(int(m) for m in matches)
    except ValueError:
        return None


def _has_senior_title(title: str) -> str | None:
    """Return the matched senior token, or None."""
    if not title:
        return None
    match = _SENIOR_TITLE_RE.search(title)
    if match:
        return match.group(0).lower()
    if _SR_DOT_RE.search(title):
        return "sr."
    return None


def _is_junior_title(title: str) -> bool:
    return bool(title and _JUNIOR_TITLE_RE.search(title))


def _is_founding_title(title: str) -> bool:
    return bool(title and _FOUNDING_RE.search(title))


def _norm_employment(value: str) -> str:
    return re.sub(r"[\s_]+", " ", (value or "").strip().lower()).replace("-", "-")


def _india_eligible(title: str, location: str, full_text: str) -> tuple[bool, str]:
    """India-eligibility: remote/everywhere/India/Asia allowed; US-only rejected."""
    remote, region = extract_remote_region(title=title, location=location)
    haystack = f"{title} {location} {full_text or ''}"
    us_only = bool(_US_ONLY_RE.search(haystack))
    india_ok = bool(_INDIA_ELIGIBLE_RE.search(haystack))

    if region:
        norm = region.strip().casefold()
        if norm == "unspecified":
            # Bare "Remote" label: allow unless explicitly US-only with no
            # India/worldwide allowance.
            if us_only and not india_ok:
                return False, "us_only_onsite"
            return True, ""
        if not remote_region_is_eligible(region, {"india"}):
            # Known region incompatible with India authorization
            # (e.g. United States, Canada, Europe) -> reject, unless the
            # posting text explicitly allows India/worldwide too.
            if india_ok and not us_only:
                return True, ""
            return False, f"region_not_india_eligible:{region}"
        return True, ""

    # No parseable region: fall back to text signals.
    if us_only and not india_ok:
        return False, "us_only_onsite"
    return True, ""


def _as_scorable(job: Any) -> Any:
    """Adapt dict-style jobs to the attribute access ``score_job`` needs."""
    if not isinstance(job, dict):
        return job
    return SimpleNamespace(
        title=job.get("title") or "",
        description=job.get("description"),
        skills=job.get("skills") or [],
        remote=job.get("remote"),
        salary_min=job.get("salary_min"),
        salary_max=job.get("salary_max"),
        employment_type=job.get("employment_type"),
    )


# ---------------------------------------------------------------------------
# DOM-aware fit score
# ---------------------------------------------------------------------------


def _keyword_relevance(title: str, keywords: tuple[str, ...]) -> float:
    """Fraction in [0, 1] of how well ``title`` matches the configured keywords.

    Full-phrase hits score 1.0; otherwise the keyword's significant tokens
    (len > 3) are compared against the title tokens, because role keywords
    like "backend developer" should still match a "Python Developer" title.
    """
    keys = [k.strip().lower() for k in (keywords or ()) if k.strip()]
    if not keys:
        return 0.5  # no keyword config -> neutral relevance
    title_lower = title.lower()
    title_tokens = set(re.findall(r"[a-z0-9+#.]+", title_lower))
    ratios: list[float] = []
    for key in keys:
        if key in title_lower:
            ratios.append(1.0)
            continue
        key_tokens = {t for t in re.findall(r"[a-z0-9+#.]+", key) if len(t) > 3}
        if not key_tokens:
            continue
        overlap = len(key_tokens & title_tokens)
        if overlap:
            ratios.append(min(1.0, overlap / len(key_tokens)))
    if not ratios:
        return 0.0
    return sum(ratios) / len(ratios)


def _dom_fit_score(
    normalized_job: Any,
    jd: str,
    keywords: tuple[str, ...],
) -> float:
    """Fit score in [0, 100] tuned for sparse Wellfound DOM listings.

    ``apps.discovery.scoring.score_job`` assumes full descriptions, so it
    under-scores card-only listings (no salary/skills/description bonus).
    This score rewards the same signals but tolerates sparse cards:

      - title keyword relevance   (0-30)
      - skills mentioned          (0-15, DOM tags or JD text)
      - remote arrangement        (0-15)
      - description completeness  (0-20)
      - employment type / salary  (0-10)
      - junior-friendly title     (0-10 bonus for intern/entry/junior)
    """
    title = _str(normalized_job, "title")

    title_score = 30.0 * _keyword_relevance(title, keywords)

    skills = _get(normalized_job, "skills", None) or []
    skill_score = min(15.0, 3.0 * len(skills))

    workplace = _str(normalized_job, "workplace") or _str(normalized_job, "location")
    remote_score = 15.0 if "remote" in workplace.lower() else 0.0

    desc_len = len((jd or "").strip())
    if desc_len >= PARTIAL_DESCRIPTION_CHARS_FOR_SCORE:
        desc_score = 20.0
    elif desc_len > 0:
        desc_score = 10.0
    else:
        desc_score = 0.0

    employment = _norm_employment(_str(normalized_job, "employment_type"))
    salary_min = _get(normalized_job, "salary_min")
    misc_score = 0.0
    if employment in _ALLOWED_EMPLOYMENT_NORM:
        misc_score += 5.0
    if salary_min is not None:
        misc_score += 5.0

    junior_bonus = 10.0 if _is_junior_title(_str(normalized_job, "title")) else 0.0

    return round(
        min(
            100.0,
            title_score
            + skill_score
            + remote_score
            + desc_score
            + misc_score
            + junior_bonus,
        ),
        2,
    )


#: Descriptions at least this long count as complete for scoring purposes.
PARTIAL_DESCRIPTION_CHARS_FOR_SCORE = DOM_FULL_DESCRIPTION_CHARS


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def evaluate_job_fit(
    normalized_job: Any,
    jd_text: str | None = None,
    *,
    search_config: dict[str, Any] | None = None,
    search_config_path: str | Path | None = None,
    allow_partial: bool = False,
    min_salary: float | None = None,
    keywords: tuple[str, ...] = (),
    score_threshold: float = 0.0,
) -> FitDecision:
    """Decide whether a normalized Wellfound job is worth pursuing.

    Args:
        normalized_job: :class:`NormalizedJob` (or mapping) with title,
            company, description, location, employment_type, salary_*, etc.
        jd_text: Full job-description text (detail page). Falls back to the
            job's own description when omitted.
        search_config: Optional override for ``config/search_config.json``.
        allow_partial: When False (default), a missing description defers the
            job instead of passing it.
        min_salary: Optional salary-floor override (defaults to config).
        keywords: Keywords for deterministic scoring (defaults to config).
        score_threshold: Passed to :func:`score_job` as its threshold.

    Returns:
        :class:`FitDecision` with explicit ``reasons`` and ``stage`` in
        ``{"eligible", "filtered", "deferred"}``.
    """
    config = load_search_config(search_config, search_config_path)
    title = _str(normalized_job, "title")
    company = _str(normalized_job, "company")
    location = _str(normalized_job, "location")
    employment_type = _str(normalized_job, "employment_type")
    description = _str(normalized_job, "description")
    jd = jd_text if jd_text is not None else description
    jd = jd or ""
    # Structured evidence: jd_text (canonical JD section) is authoritative;
    # fall back to description only when no separate JD was supplied.
    # Never concatenate both when they hold the same string — that
    # double-counted boilerplate in sponsorship/YoE/remote gates.
    if jd_text is not None and description and jd_text.strip() == description.strip():
        evidence_text = jd
        evidence_source = "jd"
    elif jd_text is not None and jd.strip():
        evidence_text = jd
        evidence_source = "jd"
    else:
        evidence_text = description
        evidence_source = "description"
    full_text = "\n".join(p for p in (title, location, evidence_text) if p)
    _ = company  # company is recorded by callers; not a filter signal here.

    hard_reasons: list[str] = []
    defer_reasons: list[str] = []

    # --- 1. Shared hard filters (title/company/employment/remote flag). ---
    filter_config = FilterConfig(
        remote_only=bool(config.get("remote_only", True)),
        required_employment_types=tuple(ALLOWED_EMPLOYMENT_TYPES),
    )
    filter_result = evaluate_filters(_as_scorable(normalized_job), filter_config)
    for reason in filter_result.reasons:
        if reason == "employment_type_mismatch":
            hard_reasons.append(
                f"employment_type_mismatch:{employment_type or 'unknown'}"
            )
        elif reason == "not_remote":
            hard_reasons.append("not_remote_flag")
        else:
            hard_reasons.append(reason)

    # --- 2. Remote-only enforcement over free text (stronger than the flag). ---
    if bool(config.get("remote_only", True)):
        worldwide_remote = bool(_WORLDWIDE_REMOTE_RE.search(full_text))
        try:
            if not worldwide_remote:
                # A worldwide/anywhere remote tag satisfies remote-only
                # even when other postings at the same company are onsite.
                check_job_remote(
                    title,
                    location=location,
                    description=jd or description,
                    source="wellfound",
                )
        except RemoteOnlyRejection as exc:
            hard_reasons.append(f"remote_only:{exc}")

        eligible_region, region_reason = _india_eligible(title, location, full_text)
        if not eligible_region:
            hard_reasons.append(region_reason or "region_not_india_eligible")

    # --- 3. Senior-title gate: never auto-pass senior roles. ---
    title_lower = title.lower()
    senior_token = _has_senior_title(title)
    junior = _is_junior_title(title)
    founding = _is_founding_title(title)
    yoe_max = _extract_max_yoe(evidence_text)

    if senior_token and not junior:
        # Candidate has 1yr exp / graduating 2027: senior, staff, principal,
        # lead (and peers) are never eligible, regardless of score.
        hard_reasons.append(f"senior_title_never_autopass:{senior_token}")
        if yoe_max is not None and yoe_max >= SENIOR_YOE_SOFT_THRESHOLD:
            hard_reasons.append(f"experience_demand:{yoe_max}yrs_exceeds_candidate_1yr")
    elif founding and not junior:
        # Founding roles are allowed only without a 5+ yr demand.
        if yoe_max is not None and yoe_max >= SENIOR_YOE_DENY_THRESHOLD:
            hard_reasons.append(
                f"founding_role_demands_{yoe_max}yrs_exceeds_candidate_1yr"
            )
        # else: allowed through the title gate.
    elif yoe_max is not None and yoe_max >= SENIOR_YOE_DENY_THRESHOLD and not junior:
        # Non-junior role demanding 5+ years is out of reach for a 1yr candidate.
        hard_reasons.append(f"experience_demand:{yoe_max}yrs_exceeds_candidate_1yr")
    _ = title_lower  # kept for debugging clarity.

    # --- 4. Employment-type allowlist (explicit reason even when empty-ok). ---
    if employment_type:
        norm = _norm_employment(employment_type).replace(" ", "-")
        norm_space = _norm_employment(employment_type)
        if (
            norm not in _ALLOWED_EMPLOYMENT_NORM
            and norm_space not in _ALLOWED_EMPLOYMENT_NORM
        ):
            reason = f"employment_type_not_allowed:{employment_type}"
            if (
                reason not in hard_reasons
                and "employment_type_mismatch" not in " ".join(hard_reasons)
            ):
                hard_reasons.append(reason)
    # Empty employment type is allowed (many Wellfound posts omit it).

    # --- 5. Salary floor from config. ---
    floor = min_salary if min_salary is not None else config.get("min_salary", 0)
    try:
        floor_value = float(floor or 0)
    except (TypeError, ValueError):
        floor_value = 0.0
    salary_min = _get(normalized_job, "salary_min")
    salary_max = _get(normalized_job, "salary_max")
    if floor_value > 0:
        stated: float | None = None
        if salary_max is not None:
            try:
                stated = float(salary_max)
            except (TypeError, ValueError):
                stated = None
        elif salary_min is not None:
            try:
                stated = float(salary_min)
            except (TypeError, ValueError):
                stated = None
        if stated is not None and stated < floor_value:
            hard_reasons.append(f"salary_below_floor:{stated:g}_below_{floor_value:g}")
    # No stated salary -> allowed (scoring simply awards no salary points).

    # --- 6. Sponsorship gate -> defer (India-only authorized). ---
    if _SPONSORSHIP_RE.search(full_text):
        defer_reasons.append("sponsorship_us_only_deferred")

    # --- 7. Description completeness gate -> defer unless allow_partial. ---
    # A listing card only carries a short snippet; that is a PARTIAL
    # description, not a complete one. Full job descriptions come from the
    # saved detail page (>= ~2000 chars) and are required by default.
    desc_len = len((jd or description or "").strip())
    if desc_len >= DOM_FULL_DESCRIPTION_CHARS:
        pass  # complete
    elif desc_len > 0:
        if allow_partial:
            defer_reasons.append("description_partial_allowed")
        else:
            defer_reasons.append("description_partial_deferred")
    else:
        if allow_partial:
            defer_reasons.append("description_incomplete_allowed")
        else:
            defer_reasons.append("description_incomplete_deferred")

    # --- 8. Deterministic score (informational; never overrides hard gates). ---
    scoring_keywords = tuple(keywords) or tuple(config.get("keywords", ()) or ())
    score_total = _dom_fit_score(normalized_job, jd, scoring_keywords)

    # --- 9. Explainability evidence (which text drove the gates). ---
    evidence: dict[str, Any] = {
        "sponsorship_matches": sponsorship_evidence(full_text),
        "yoe_max": yoe_max,
        "yoe_matches": [m.group(0) for m in _YOE_RE.finditer(evidence_text)],
        "description_len": desc_len,
        "haystack_len": len(full_text),
        "evidence_source": evidence_source,
        "evidence_field": "jd" if evidence_source == "jd" else "description",
    }

    # "good_job_fit" is only reported when the job actually passes every
    # gate; a low score is reported separately so the reasons never
    # contradict the decision.
    if hard_reasons:
        reasons = [*hard_reasons, *defer_reasons]
        return FitDecision(
            eligible=False,
            score_total=score_total,
            reasons=reasons,
            stage=_STAGE_FILTERED,
            evidence=evidence,
        )
    if defer_reasons:
        reasons = [*defer_reasons]
        # A description that is merely partial (explicitly allowed) is not
        # a blocker; anything else that deferred the job stays deferred.
        if reasons == ["description_partial_allowed"]:
            return FitDecision(
                eligible=True,
                score_total=score_total,
                reasons=reasons,
                stage=_STAGE_ELIGIBLE,
                evidence=evidence,
            )
        return FitDecision(
            eligible=False,
            score_total=score_total,
            reasons=reasons,
            stage=_STAGE_DEFERRED,
            evidence=evidence,
        )
    return FitDecision(
        eligible=True,
        score_total=score_total,
        reasons=["good_job_fit"],
        stage=_STAGE_ELIGIBLE,
        evidence=evidence,
    )
