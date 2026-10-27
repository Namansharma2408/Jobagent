"""Deterministic, non-LLM role classification for the People Outreach pipeline.

Campaign categories (exactly these five distinct values):
    ENGINEERING, FOUNDER, RECRUITING, EXCLUDED, UNKNOWN

No LLM / API / embedding / model inference / network call happens here.
Matching is purely rule-based and deterministic: same input => same output.

Pipeline:
    1. Normalize title/headline (case-insensitive, punctuation-insensitive).
    2. Extract the most likely CURRENT role segment from the headline.
    3. Match against a maintained campaign ontology (structured Python data).
    4. Exact/phrase/token matching first (regex + optional spaCy PhraseMatcher).
    5. RapidFuzz fuzzy matching only when deterministic matching is insufficient.
    6. Explicit exclusion + historical-role rules.
    7. Emit (category, score, reason, confidence, evidence, source).

spaCy usage: rule-based only via a blank English pipeline (``spacy.blank("en")``)
with PhraseMatcher/Matcher. No trained model is loaded and no model download
is required. If spaCy is not installed, a regex fallback with identical
semantics is used. RapidFuzz is used only for the fuzzy fallback.

O*NET note: O*NET job-title vocabulary was used offline as an auxiliary source
to expand/validate title variants (e.g. O*NET 15-1252 Software Developers,
15-1253 Software QA Engineers, 15-1299 Computer Occupations). We do NOT blindly
map every O*NET title: our own canonical campaign ontology below is
authoritative, and O*NET titles that are sales/marketing/operational
(e.g. O*NET 41-9031 Sales Engineers, 11-2021 Marketing Managers) are explicitly
NOT mapped to ENGINEERING -- they fall into EXCLUDED/UNKNOWN via explicit rules.

Order (important): student/intern -> founder -> exclusion -> recruiting ->
ambiguous-unknown -> engineering -> fuzzy -> UNKNOWN.
UNKNOWN is terminal-safe: never guess-elevated.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
import time
import unicodedata
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Optional rule-based dependencies (no model download, no network).
# ---------------------------------------------------------------------------

try:  # spaCy rule-based matching only; blank pipeline needs no model.
    import spacy  # type: ignore
    from spacy.matcher import PhraseMatcher  # type: ignore

    _SPACY_AVAILABLE = True
except Exception:  # pragma: no cover - environment without spaCy
    spacy = None  # type: ignore
    PhraseMatcher = None  # type: ignore
    _SPACY_AVAILABLE = False

try:  # Lightweight fuzzy matching, deterministic, local only.
    from rapidfuzz import fuzz, process  # type: ignore

    _RAPIDFUZZ_AVAILABLE = True
except Exception:  # pragma: no cover
    fuzz = None  # type: ignore
    process = None  # type: ignore
    _RAPIDFUZZ_AVAILABLE = False


# ---------------------------------------------------------------------------
# Categories: exactly five distinct values. Deprecated names are kept as
# same-value aliases so old imports / persisted strings keep working.
# ---------------------------------------------------------------------------


class RoleCategory(str, Enum):
    ENGINEERING = "ENGINEERING"
    FOUNDER = "FOUNDER"
    RECRUITING = "RECRUITING"
    EXCLUDED = "EXCLUDED"
    UNKNOWN = "UNKNOWN"

    # --- deprecated aliases (same values, not distinct categories) ---
    FOUNDER_EXECUTIVE = "FOUNDER"
    TECHNICAL_LEADERSHIP = "ENGINEERING"
    HR_RECRUITING = "RECRUITING"
    OTHER = "UNKNOWN"
    NON_TARGET = "EXCLUDED"
    OTHER_TECHNICAL = "ENGINEERING"

    @classmethod
    def _missing_(cls, value):  # type: ignore[override]
        if isinstance(value, str):
            key = value.strip().upper()
            legacy = {
                "FOUNDER_EXECUTIVE": cls.FOUNDER,
                "TECHNICAL_LEADERSHIP": cls.ENGINEERING,
                "HR_RECRUITING": cls.RECRUITING,
                "OTHER": cls.UNKNOWN,
                "NON_TARGET": cls.EXCLUDED,
                "OTHER_TECHNICAL": cls.ENGINEERING,
            }
            if key in legacy:
                return legacy[key]
        return None


class ClassificationMethod(str, Enum):
    """How a persisted classification result was produced."""

    RULE = "RULE"
    LOCAL_MODEL = "LOCAL_MODEL"
    MANUAL = "MANUAL"


#: Bump whenever the deterministic rules or the fallback contract change.
#: Persisted results from an older version are reclassified.
CLASSIFIER_VERSION = "2026-10-09.1"

#: Classifier modes (see people_config.PeopleCampaignConfig.classifier_mode).
CLASSIFIER_MODE_RULES_ONLY = "rules_only"
CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL = "rules_then_local_model"
CLASSIFIER_MODES = (CLASSIFIER_MODE_RULES_ONLY, CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL)


@dataclass(frozen=True)
class RoleClassification:
    category: RoleCategory
    score: int
    reason: str
    confidence: float
    evidence: str = ""
    source: str = ""
    current_role: str = ""
    # Explicit deterministic role signals (immutable, backward-compatible).
    # Category stays one of the five campaign values; signals carry the
    # finer-grained evidence (e.g. CTO, FOUNDING_ENGINEER) for ranking
    # and explainability without breaking existing constructors.
    signals: tuple[str, ...] = ()
    # Pretrained zero-shot provenance (None/"" when deterministic only).
    # Added backward-compatibly; old constructors keep working.
    model_score: float | None = None
    model_label: str = ""
    # How the result was produced: RULE / LOCAL_MODEL / MANUAL.
    # Added backward-compatibly; old constructors keep working.
    method: str = ClassificationMethod.RULE.value


# ---------------------------------------------------------------------------
# Canonical campaign ontology (structured data, easy to extend).
# All matching is done on normalized forms (see _normalize).
# ---------------------------------------------------------------------------

# -- canonical engineering families: canonical -> title variants ------------
ENGINEERING_FAMILIES: dict[str, tuple[str, ...]] = {
    "software_engineer": (
        "software engineer",
        "senior software engineer",
        "staff software engineer",
        "principal software engineer",
        "principal engineer",
        "staff engineer",
        "senior engineer",
        "lead engineer",
        "engineer",
        "software developer",
        "senior software developer",
        "developer",
        "programmer",
        "software programmer",
    ),
    "backend_frontend_fullstack": (
        "backend engineer",
        "back end engineer",
        "frontend engineer",
        "front end engineer",
        "full stack engineer",
        "fullstack engineer",
        "full-stack engineer",
        "backend developer",
        "frontend developer",
        "full stack developer",
        "fullstack developer",
        "web developer",
        "react developer",
        "mobile engineer",
        "mobile developer",
        "android engineer",
        "ios engineer",
    ),
    "platform_infra_devops": (
        "platform engineer",
        "infrastructure engineer",
        "devops engineer",
        "site reliability engineer",
        "sre",
        "cloud engineer",
        "systems engineer",
        "system engineer",
        "application engineer",
        "embedded engineer",
        "firmware engineer",
    ),
    "ai_ml_data": (
        "ai engineer",
        "artificial intelligence engineer",
        "ml engineer",
        "machine learning engineer",
        "data engineer",
        "forward deployed engineer",
        "ai forward deployed engineer",
        "research engineer",
        "ai research engineer",
    ),
    "quality_security": (
        "qa engineer",
        "quality assurance engineer",
        "test engineer",
        "software test engineer",
        "security engineer",
        "information security engineer",
    ),
    "engineering_leadership": (
        "engineering manager",
        "software engineering manager",
        "engineering lead",
        "engineering leader",
        "engineering leadership",
        "technical lead",
        "tech lead",
        "technical director",
        "director of engineering",
        "director of software engineering",
        "engineering director",
        "vp engineering",
        "vp of engineering",
        "vice president engineering",
        "vice president of engineering",
        "head of engineering",
        "head of software engineering",
        "head of technology",
        "director of technology",
        "cto",
        "chief technology officer",
        "chief technical officer",
    ),
    "founding_engineering": (
        "founding engineer",
        "founding software engineer",
        "founding frontend engineer",
        "founding backend engineer",
        "founding full stack engineer",
        "founding infrastructure engineer",
        "founding platform engineer",
        "founding data engineer",
        "founding devops engineer",
        "founding mobile engineer",
        "founding ai engineer",
        "founding machine learning engineer",
    ),
    "architecture": (
        "solutions architect",
        "software architect",
        "systems architect",
        "cloud architect",
        "data architect",
    ),
}

# O*NET-derived auxiliary variants (offline curated, validated only).
# These were checked against O*NET titles and kept ONLY when unambiguous.
# Explicitly NOT included: Sales Engineers, Marketing Managers, etc.
ONET_ENGINEERING_VARIANTS: tuple[str, ...] = (
    "software developers",
    "software quality assurance engineers",
    "computer systems engineers",
    "systems software developer",
    "applications developer",
)

# Flattened engineering phrase list (normalized at match time).
_ENGINEERING_PHRASES: tuple[str, ...] = tuple(
    variant
    for variants in ENGINEERING_FAMILIES.values()
    for variant in variants
) + ONET_ENGINEERING_VARIANTS

# Leadership subset (higher score, still ENGINEERING).
ENGINEERING_LEADERSHIP_PHRASES: tuple[str, ...] = ENGINEERING_FAMILIES[
    "engineering_leadership"
]

# Founding-engineering subset (elevated ranking, still ENGINEERING).
FOUNDING_ENGINEERING_PHRASES: tuple[str, ...] = ENGINEERING_FAMILIES[
    "founding_engineering"
]

# -- explicit deterministic role signals (stored on RoleClassification.signals)
# Categories stay the five campaign values; signals carry finer evidence.
SIGNAL_CTO = "CTO"
SIGNAL_TECHNICAL_FOUNDER = "TECHNICAL_FOUNDER"
SIGNAL_ENGINEERING_LEADERSHIP = "ENGINEERING_LEADERSHIP"
SIGNAL_FOUNDING_ENGINEER = "FOUNDING_ENGINEER"
SIGNAL_STAFF_ENGINEER = "STAFF_ENGINEER"
SIGNAL_PRINCIPAL_ENGINEER = "PRINCIPAL_ENGINEER"
SIGNAL_SENIOR_ENGINEER = "SENIOR_ENGINEER"
SIGNAL_ENGINEER = "ENGINEER"
SIGNAL_TECHNICAL_RECRUITER = "TECHNICAL_RECRUITER"
SIGNAL_NON_ENGINEERING_DEVELOPER = "NON_ENGINEERING_DEVELOPER"
SIGNAL_EXPLICIT_NON_TARGET_DEPARTMENT = "EXPLICIT_NON_TARGET_DEPARTMENT"

# Non-engineering "Developer" titles: education/content/training roles that
# must NOT become software-engineering targets via generic "developer".
# Matched with word boundaries on normalized text; veto beats generic
# engineering but does NOT override founder/exec evidence.
NON_ENGINEERING_DEVELOPER_PHRASES: tuple[str, ...] = (
    "curriculum developer",
    "instructional developer",
    "learning developer",
    "education developer",
    "educational developer",
    "training developer",
    "course developer",
    "content developer",
)

# -- founder -----------------------------------------------------------------
FOUNDER_FAMILIES: dict[str, tuple[str, ...]] = {
    "founder": (
        "founder",
        "co founder",
        "cofounder",
        "co-founder",
        "technical founder",
        "founding founder",  # rare typo guard, still founder
    ),
    "chief_executive": (
        "ceo",
        "chief executive officer",
        "chief executive",
    ),
}
_FOUNDER_PHRASES: tuple[str, ...] = tuple(
    v for vs in FOUNDER_FAMILIES.values() for v in vs
)

# -- recruiting ---------------------------------------------------------------
RECRUITING_FAMILIES: dict[str, tuple[str, ...]] = {
    "recruiting": (
        "recruiter",
        "technical recruiter",
        "engineering recruiter",
        "talent acquisition",
        "talent acquisition specialist",
        "technical talent",
        "recruiting",
        "recruiting manager",
        "recruitment lead",
        "talent partner",
        "talent manager",
        "talent lead",
        "head of talent",
        "head of recruiting",
        "head of people",
        "people partner",
        "people operations",
        "hr",
        "hr manager",
        "human resources",
        "human resources manager",
        "hr business partner",
        "hiring manager",
    ),
}
_RECRUITING_PHRASES: tuple[str, ...] = tuple(
    v for vs in RECRUITING_FAMILIES.values() for v in vs
)

# -- exclusion: non-target departments ----------------------------------------
EXCLUSION_FAMILIES: dict[str, tuple[str, ...]] = {
    "sales": (
        "sales",
        "sales manager",
        "sales director",
        "vp sales",
        "vp of sales",
        "account executive",
        "business development",
        "bdr",
        "sdr",
        "sales engineer",  # explicit: sales qualifier wins over engineer
    ),
    "marketing": (
        "marketing",
        "marketing manager",
        "marketing director",
        "content marketing",
        "content writer",
        "seo",
        "seo specialist",
        "pr",
        "public relations",
        "pr manager",
    ),
    "support_success": (
        "customer support",
        "customer success",
        "vp customer success",
        "vp of customer success",
        "customer success manager",
    ),
    "finance_legal": (
        "finance",
        "finance manager",
        "accounting",
        "accounting lead",
        "accountant",
        "legal",
        "legal counsel",
        "attorney",
        "lawyer",
    ),
    "operations_admin": (
        "operations manager",
        "operations lead",
        "head of operations",
        "operations head",
        "administrative",
        "admin assistant",
        "office manager",
        "office administrator",
        "receptionist",
    ),
}
_EXCLUSION_PHRASES: tuple[str, ...] = tuple(
    v for vs in EXCLUSION_FAMILIES.values() for v in vs
)

# -- student / intern markers (strong exclusion) -------------------------------
STUDENT_INTERN_MARKERS: tuple[str, ...] = (
    "intern",
    "internship",
    "trainee",
    "apprentice",
    "apprenticeship",
    "student",
    "working student",
    "campus",
    "graduate program",
    "volunteer",
)

# -- historical-role markers ----------------------------------------------------
HISTORICAL_MARKERS: tuple[str, ...] = (
    "former",
    "formerly",
    "previously",
    "previous",
    "prev",
    "ex",
    "past",
    "retired",
    "once",
)

# -- current-role markers (prefer these segments) ---------------------------------
CURRENT_MARKERS: tuple[str, ...] = (
    "now",
    "currently",
    "presently",
    "current",
    "today",
)

# -- ambiguous titles: explicit UNKNOWN, never forced into ENGINEERING ---------
# Rationale documented per entry. These contain engineering-adjacent words but
# the category cannot be established confidently.
AMBIGUOUS_UNKNOWN_PHRASES: tuple[str, ...] = (
    "solutions engineer",  # sales-adjacent; distinct from solutions architect
    "solution engineer",
    "product engineer",  # ambiguous with product management
    "technical product manager",  # product, not engineering
    "product manager",
    "product owner",
    "program manager",
    "project manager",
    "technical program manager",
    "developer advocate",  # advocacy/devrel, not core engineering target
    "developer relations",
    "devrel",
    "advocate",
    "sales consultant",
    "solutions consultant",
)

# -- vague wording that must never trigger a positive ---------------------------
VAGUE_PHRASES: tuple[str, ...] = (
    "technology enthusiast",
    "digital transformation",
    "software sales",
)

# Generic words that alone must NOT imply ENGINEERING.
WEAK_KEYWORDS: tuple[str, ...] = (
    "ai",
    "agents",
    "agent",
    "startup",
    "technology",
    "software",
    "product",
    "building",
    "orchestrating",
)

# Phrases that look like engineering but are explicitly NOT (handled above).
# Kept as documentation of deliberate non-mapping:
#   - "sales engineer"      -> EXCLUDED (sales wins)
#   - "solutions engineer"  -> UNKNOWN (ambiguous)
#   - "product engineer"    -> UNKNOWN (ambiguous)
#   - O*NET "Sales Engineers" -> EXCLUDED, never ENGINEERING


# ---------------------------------------------------------------------------
# Normalization: case-insensitive, punctuation-insensitive, deterministic.
# ---------------------------------------------------------------------------

_ALIAS_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("cofounder", "co founder"),
    ("cofounders", "co founder"),
    ("fullstack", "full stack"),
    ("frontend", "front end"),
    ("backend", "back end"),
)


def _normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "")
    t = t.lower()
    for old, new in _ALIAS_REPLACEMENTS:
        # word-ish replacement on the raw lowered string
        t = re.sub(rf"\b{re.escape(old)}\b", new, t)
    # Punctuation/emoji/separators -> single spaces (keeps word boundaries).
    # This safely exposes role tokens embedded in headlines such as
    # "Building Stork | CTO", "Engineering Leader @ Rewst",
    # "Consultant; SRE", "Site Reliability Engineer (SRE)".
    t = re.sub(r"[^a-z0-9]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def normalize_role_text(text: str) -> str:
    """Deterministic headline/title normalizer reused by all rules.

    Lowercase, NFKC, whitespace-collapsed, common separators
    (| / - ; @ , parentheses etc.) mapped to spaces without destroying
    company context. Token-aware rules must use this (via _normalize)
    instead of ad-hoc lowercasing or naive substring checks.
    """
    return _normalize(text or "")


def _padded(text: str) -> str:
    return f" {text} " if text else " "


def _contains_phrase(normalized_haystack: str, phrase: str) -> bool:
    """Word-boundary phrase match on normalized text."""
    norm_phrase = _normalize(phrase)
    if not norm_phrase:
        return False
    return _padded(norm_phrase) in _padded(normalized_haystack) or (
        " " not in norm_phrase
        and re.search(rf"\b{re.escape(norm_phrase)}\b", normalized_haystack)
        is not None
    )


def _find_first_phrase(
    normalized_haystack: str, phrases: tuple[str, ...]
) -> str | None:
    """Longest-first phrase search so 'senior software engineer' beats 'engineer'."""
    for phrase in sorted(phrases, key=len, reverse=True):
        if _contains_phrase(normalized_haystack, phrase):
            return phrase
    return None


# ---------------------------------------------------------------------------
# spaCy rule-based phrase matching (blank pipeline, no model download).
# Falls back to the regex/padded matcher when spaCy is unavailable.
# ---------------------------------------------------------------------------

_SPACY_NLP = None
_SPACY_MATCHERS: dict[str, object] = {}


def _get_spacy_nlp():
    global _SPACY_NLP
    if not _SPACY_AVAILABLE:
        return None
    if _SPACY_NLP is None:
        _SPACY_NLP = spacy.blank("en")
    return _SPACY_NLP


def _get_spacy_matcher(name: str, phrases: tuple[str, ...]):
    if not _SPACY_AVAILABLE:
        return None
    if name in _SPACY_MATCHERS:
        return _SPACY_MATCHERS[name]
    nlp = _get_spacy_nlp()
    if nlp is None:
        return None
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for phrase in phrases:
        matcher.add(name, [nlp.make_doc(phrase)])
    _SPACY_MATCHERS[name] = matcher
    return matcher


def _spacy_contains(nlp_doc, matcher) -> bool:
    try:
        return bool(matcher(nlp_doc))
    except Exception:
        return False


def _spacy_phrase_hit(category: str, current_segment: str) -> bool:
    """Preferred phrase matcher when spaCy is installed; else False.

    The deterministic regex matcher below has identical semantics and is
    authoritative -- spaCy is an accelerator, never a decider.
    """
    if not _SPACY_AVAILABLE:
        return False
    phrase_map = {
        "engineering": _ENGINEERING_PHRASES,
        "founder": _FOUNDER_PHRASES,
        "recruiting": _RECRUITING_PHRASES,
        "exclusion": _EXCLUSION_PHRASES,
        "student": STUDENT_INTERN_MARKERS,
        "ambiguous": AMBIGUOUS_UNKNOWN_PHRASES,
    }
    phrases = phrase_map.get(category)
    if not phrases:
        return False
    try:
        nlp = _get_spacy_nlp()
        matcher = _get_spacy_matcher(category, phrases)
        if nlp is None or matcher is None:
            return False
        return _spacy_contains(nlp.make_doc(current_segment or ""), matcher)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Current-role extraction.
# ---------------------------------------------------------------------------

_SPLIT_RE = re.compile(
    r"\s*[|\u2022\u00b7\u25cf;\n\r~]+\s*|\s+//+\s+|\s+[\u2014\u2013]+\s+"
)

_HISTORICAL_RE = re.compile(
    r"\b(former|formerly|previously|previous|prev|past|retired|once)\b"
    r"|\bex[\-\s:]+"
    r"|\bex\b",
    re.IGNORECASE,
)

_FOUNDER_TOKEN_RE = re.compile(
    r"\b(founder|founders|cofounder|co[\-\s]?founder|technical\s+founder)\b",
    re.IGNORECASE,
)
_CEO_RE = re.compile(
    r"\b(ceo|chief\s+executive(\s+officer)?)\b",
    re.IGNORECASE,
)


def _split_segments(text: str) -> list[str]:
    parts = _SPLIT_RE.split(text or "")
    return [p.strip() for p in parts if p and p.strip()]


def _is_historical_segment(segment: str) -> bool:
    s = (segment or "").strip()
    if not s:
        return False
    # "ex-" prefix or standalone historical token.
    if _HISTORICAL_RE.search(s):
        return True
    norm = _normalize(s)
    return any(
        re.search(rf"\b{re.escape(m)}\b", norm) for m in HISTORICAL_MARKERS
    )


def _has_current_marker(segment: str) -> bool:
    norm = _normalize(segment or "")
    return any(
        re.search(rf"\b{re.escape(m)}\b", norm) for m in CURRENT_MARKERS
    )


def _brand_token(company_name: str) -> str:
    parts = re.split(r"[^a-z0-9]+", (company_name or "").lower())
    return parts[0] if parts and parts[0] else ""


# Generic tokens that carry no company-distinguishing power.
_GENERIC_COMPANY_TOKENS: frozenset[str] = frozenset(
    {
        "company",
        "companies",
        "co",
        "inc",
        "incorporated",
        "corp",
        "corporation",
        "ltd",
        "limited",
        "llc",
        "group",
        "labs",
        "lab",
        "technologies",
        "technology",
        "solutions",
        "systems",
        "ai",
    }
)


def _company_tokens(company_name: str) -> tuple[str, ...]:
    """Distinctive normalized tokens for a company name."""
    toks = [
        t
        for t in re.split(r"[^a-z0-9]+", (company_name or "").lower())
        if t and t not in _GENERIC_COMPANY_TOKENS
    ]
    return tuple(toks)


def _segment_mentions_company(segment: str, company_name: str) -> bool:
    """True when the segment text mentions the target company."""
    if not (company_name or "").strip() or not (segment or "").strip():
        return False
    toks = _company_tokens(company_name)
    norm_seg = _normalize(segment)
    if toks:
        return any(
            re.search(rf"\b{re.escape(t)}\b", norm_seg) for t in toks
        )
    brand = _brand_token(company_name)
    if not brand:
        return False
    return re.search(rf"\b{re.escape(brand)}\b", norm_seg) is not None


def _qualifier_matches_target(qualifier: str, company_name: str) -> bool:
    """True when an explicit 'at/of/for/@ Company' names the target."""
    if not qualifier or not re.search(r"[a-z0-9]{2,}", qualifier):
        return True  # no explicit company -> treat as matching
    toks = _company_tokens(company_name)
    norm_q = _normalize(qualifier)
    if toks:
        if any(re.search(rf"\b{re.escape(t)}\b", norm_q) for t in toks):
            return True
        return False
    brand = _brand_token(company_name)
    if not brand:
        return True
    return re.search(rf"\b{re.escape(brand)}\b", norm_q) is not None


def _extract_qualifier(segment: str, match_end: int) -> str:
    tail = (segment or "")[match_end:]
    qual = re.search(
        r"(?:\b(?:at|of|for)\s+|@\s*)([^|,;•·\n]+)", tail, re.IGNORECASE
    )
    return qual.group(1) if qual is not None else ""


_CTO_TOKEN_RE = re.compile(
    r"\b(cto|chief\s+technology\s+officer|chief\s+technical\s+officer|"
    r"chief\s+technolog\w*)\b",
    re.IGNORECASE,
)


def _segment_has_role_evidence(segment: str) -> bool:
    """True when the segment contains any ontology role phrase/token."""
    if not (segment or "").strip():
        return False
    norm = normalize_role_text(segment)
    if not norm:
        return False
    if _FOUNDER_TOKEN_RE.search(segment):
        return True
    if _CEO_RE.search(segment):
        return True
    if _CTO_TOKEN_RE.search(segment):
        return True
    for phrases in (
        STUDENT_INTERN_MARKERS,
        _EXCLUSION_PHRASES,
        _RECRUITING_PHRASES,
        AMBIGUOUS_UNKNOWN_PHRASES,
        _ENGINEERING_PHRASES,
        NON_ENGINEERING_DEVELOPER_PHRASES,
    ):
        for phrase in phrases:
            if _contains_phrase(norm, phrase):
                return True
    return False


def _segment_qualifier_mismatch_general(
    segment: str, company_name: str
) -> bool:
    """True when the segment's role qualifier names a different company.

    Generalizes the founder/exec gate to any role: 'CTO of Company A'
    is not current-CTO evidence for 'Company B'; 'Founder of Company A'
    is not founder evidence for 'Company B'. Segments without an
    explicit company qualifier never mismatch.
    """
    if not (company_name or "").strip() or not (segment or "").strip():
        return False
    # Find the earliest role-token match; its qualifier decides.
    earliest: tuple[int, re.Pattern] | None = None
    for pat in (_FOUNDER_TOKEN_RE, _CEO_RE, _CTO_TOKEN_RE):
        m = pat.search(segment)
        if m is not None and (earliest is None or m.start() < earliest[0]):
            earliest = (m.start(), pat)
    if earliest is not None:
        m = earliest[1].search(segment)
        assert m is not None
        qual = _extract_qualifier(segment, m.end())
        if qual:
            return not _qualifier_matches_target(qual, company_name)
        return False
    # Fallback: generic 'at/of/for/@ Company' after any engineering phrase.
    # Role-internal qualifiers ('of Engineering', 'of Software Engineering')
    # are part of the role phrase, not a company mention, and never mismatch.
    m = re.search(
        r"\b(?:at|of|for)\s+([^|,;•·\n]+)|@\s*([^|,;•·\n]+)",
        segment,
        re.IGNORECASE,
    )
    if m is not None:
        qual = m.group(1) or m.group(2) or ""
        # Only treat as mismatch when the qualifier looks like a company
        # mention AND the segment actually carries role evidence.
        if qual and _segment_has_role_evidence(segment):
            if _is_role_internal_qualifier(qual):
                return False
            return not _qualifier_matches_target(qual, company_name)
    return False


_ROLE_INTERNAL_QUALIFIER_TOKENS: frozenset[str] = frozenset(
    {
        "engineering",
        "technology",
        "technologies",
        "software",
        "product",
        "data",
        "platform",
        "infrastructure",
        "devops",
        "security",
        "research",
        "development",
        "design",
        "operations",
        "technical",
        "systems",
        "system",
        "cloud",
        "mobile",
        "web",
        "front",
        "back",
        "end",
        "full",
        "stack",
        "ai",
        "ml",
        "qa",
        "sre",
    }
)


def _is_role_internal_qualifier(qualifier: str) -> bool:
    """True when an 'of/at' qualifier is role wording, not a company."""
    toks = [t for t in _normalize(qualifier).split() if t]
    if not toks:
        return True
    return all(t in _ROLE_INTERNAL_QUALIFIER_TOKENS for t in toks)


def extract_current_role(
    title: str, headline: str = "", company_name: str = ""
) -> dict[str, object]:
    """Return the most likely CURRENT role segment (deterministic).

    Rules:
      - The parsed ``title`` is the best current-role evidence; the full
        ``headline`` may mention prior employers / side ventures.
      - Split on ``|`` / bullets / ``//`` / newlines (NOT on single ``/``,
        ``&``, ``+`` which join joint titles like ``Founder / CTO``).
      - Drop historical segments (former/previously/ex-...).
      - Prefer role-bearing company-consistent segments over mere brand
        mentions (so 'Building Stork | CTO' yields 'CTO', not
        'Building Stork'), then current-marker, then first consistent
        role-bearing segment. Segments whose role qualifier names a
        different company are deprioritized and never treated as
        company_match for the target.
    """
    primary = (title or "").strip()
    fallback = (headline or "").strip()
    raw = primary if primary else fallback
    segments = _split_segments(raw)
    if not segments and fallback and fallback != primary:
        segments = _split_segments(fallback)
    if not segments:
        return {
            "current": "",
            "normalized": "",
            "segments": [],
            "historical": [],
            "method": "empty",
        }

    historical = [s for s in segments if _is_historical_segment(s)]
    candidates = [s for s in segments if not _is_historical_segment(s)]
    if not candidates:
        return {
            "current": "",
            "normalized": "",
            "segments": segments,
            "historical": historical,
            "method": "all_historical",
        }

    def _consistent(seg: str) -> bool:
        return not _segment_qualifier_mismatch_general(seg, company_name)

    consistent = [s for s in candidates if _consistent(s)]
    # If every candidate explicitly names a different company, fall back to
    # UNKNOWN-safe behavior elsewhere; keep first candidate for evidence.
    pool = consistent if consistent else candidates

    # 1) Role-bearing + mentions target + consistent.
    for seg in pool:
        if _segment_has_role_evidence(seg) and _segment_mentions_company(
            seg, company_name
        ):
            return {
                "current": seg,
                "normalized": _normalize(seg),
                "segments": segments,
                "historical": historical,
                "method": "company_match",
            }
    # 2) Role-bearing + current-marker + consistent.
    for seg in pool:
        if _segment_has_role_evidence(seg) and _has_current_marker(seg):
            return {
                "current": seg,
                "normalized": _normalize(seg),
                "segments": segments,
                "historical": historical,
                "method": "current_marker",
            }
    # 3) First consistent role-bearing segment (covers 'Building Stork | CTO'
    #    -> 'CTO' when only one segment carries role evidence).
    for seg in pool:
        if _segment_has_role_evidence(seg):
            return {
                "current": seg,
                "normalized": _normalize(seg),
                "segments": segments,
                "historical": historical,
                "method": "role_evidence",
            }

    # 4) Legacy fallbacks for role-free segments.
    brand = _brand_token(company_name)
    if brand:
        for seg in pool:
            if re.search(rf"\b{re.escape(brand)}\b", seg, re.IGNORECASE):
                return {
                    "current": seg,
                    "normalized": _normalize(seg),
                    "segments": segments,
                    "historical": historical,
                    "method": "company_match",
                }
    for seg in pool:
        if _has_current_marker(seg):
            return {
                "current": seg,
                "normalized": _normalize(seg),
                "segments": segments,
                "historical": historical,
                "method": "current_marker",
            }
    current = pool[0]
    return {
        "current": current,
        "normalized": _normalize(current),
        "segments": segments,
        "historical": historical,
        "method": "first_non_historical",
    }


def _company_qualifier_mismatch(
    segment: str, pattern: re.Pattern, company_name: str
) -> bool:
    """True when the segment names a DIFFERENT company than the target.

    Founder/exec/CTO signals must occur in the current role FOR the target
    company. ``Co-Founder of Black Crow AI`` is not a founder signal for
    ``zest-co``; ``CTO of Company A`` is not CTO evidence for ``Company B``.
    Uses distinctive company tokens (not just the first word) so generic
    names like 'Company A' vs 'Company B' correctly mismatch.
    """
    m = pattern.search(segment or "")
    if m is None or not (company_name or "").strip():
        return False
    qual = _extract_qualifier(segment, m.end())
    if not qual:
        return False
    return not _qualifier_matches_target(qual, company_name)


# ---------------------------------------------------------------------------
# Deterministic signals on the CURRENT segment only.
# ---------------------------------------------------------------------------


def _detect_non_engineering_developer(norm: str) -> str | None:
    """Return matched non-engineering developer phrase, if any."""
    if not norm:
        return None
    return _find_first_phrase(norm, NON_ENGINEERING_DEVELOPER_PHRASES)


def _detect_founding_engineer(norm: str, raw_current: str) -> str | None:
    """Return founding-engineer evidence or None (token-aware)."""
    if not norm:
        return None
    hit = _find_first_phrase(norm, FOUNDING_ENGINEERING_PHRASES)
    if hit:
        return hit
    # Generic "Founding <Engineering Role>" guard for obvious variants
    # (e.g. Founding Platform/Infrastructure Engineer) without inventing
    # new parsing: require word 'founding' plus an engineering role token.
    if re.search(r"\bfounding\b", norm) and re.search(
        r"\b(engineer|engineers|developer|developers|programmer|sre)\b", norm
    ):
        # Never promote non-engineering developer vetoes or bare founder typos.
        if _detect_non_engineering_developer(norm):
            return None
        eng_hit = _find_first_phrase(norm, _ENGINEERING_PHRASES)
        if eng_hit:
            return eng_hit
        return "founding engineer"
    return None


def _detect_cto(raw_current: str, norm: str) -> str | None:
    """Token-aware CTO detection (word boundaries, no substring collisions)."""
    if not raw_current or not norm:
        return None
    m = _CTO_TOKEN_RE.search(raw_current)
    if m is None:
        return None
    # Prefer the canonical evidence string actually present.
    if _contains_phrase(norm, "chief technology officer"):
        return "chief technology officer"
    if _contains_phrase(norm, "chief technical officer"):
        return "chief technical officer"
    return "cto"


def _signals(current: str) -> dict[str, str | None]:
    norm = normalize_role_text(current)
    out: dict[str, str | None] = {
        "student": None,
        "founder": None,
        "ceo": None,
        "exclusion": None,
        "recruiting": None,
        "ambiguous": None,
        "engineering": None,
        "leadership": None,
        "cto": None,
        "founding": None,
        "non_eng_dev": None,
        "vague": None,
    }
    if not norm:
        return out

    # spaCy hits (accelerator; regex below is authoritative).
    _spacy_phrase_hit("student", current)
    _spacy_phrase_hit("engineering", current)

    hit = _find_first_phrase(norm, STUDENT_INTERN_MARKERS)
    if hit:
        out["student"] = hit
    # Founder token (excludes "founding engineer" which has no bare founder).
    if _FOUNDER_TOKEN_RE.search(current):
        # Longest founder phrase actually present, for evidence.
        out["founder"] = _find_first_phrase(norm, _FOUNDER_PHRASES) or "founder"
    if _CEO_RE.search(current):
        out["ceo"] = "ceo" if _contains_phrase(norm, "ceo") else "chief executive"
    hit = _find_first_phrase(norm, _EXCLUSION_PHRASES)
    if hit:
        out["exclusion"] = hit
    hit = _find_first_phrase(norm, _RECRUITING_PHRASES)
    if hit:
        out["recruiting"] = hit
    hit = _find_first_phrase(norm, AMBIGUOUS_UNKNOWN_PHRASES)
    if hit:
        out["ambiguous"] = hit
    # Non-engineering developer veto (checked before generic engineering).
    hit = _detect_non_engineering_developer(norm)
    if hit:
        out["non_eng_dev"] = hit
    hit = _find_first_phrase(norm, _ENGINEERING_PHRASES)
    if hit:
        out["engineering"] = hit
        if _find_first_phrase(norm, ENGINEERING_LEADERSHIP_PHRASES):
            out["leadership"] = _find_first_phrase(
                norm, ENGINEERING_LEADERSHIP_PHRASES
            )
    # Explicit CTO token (subset of leadership, kept separate for signals).
    cto_hit = _detect_cto(current, norm)
    if cto_hit:
        out["cto"] = cto_hit
        # CTO implies leadership even if phrase matcher missed a variant.
        if out["leadership"] is None:
            out["leadership"] = cto_hit
        if out["engineering"] is None:
            out["engineering"] = cto_hit
    # Founding-engineer (subset of engineering, elevated ranking).
    founding_hit = _detect_founding_engineer(norm, current)
    if founding_hit and out["non_eng_dev"] is None:
        out["founding"] = founding_hit
        if out["engineering"] is None:
            out["engineering"] = founding_hit
    for vague in VAGUE_PHRASES:
        if _contains_phrase(norm, vague):
            out["vague"] = vague
            break
    return out


def _build_signals(
    sig: dict[str, str | None], category: RoleCategory
) -> tuple[str, ...]:
    """Deterministic signal tuple for a classification (immutable order)."""
    ordered: list[str] = []
    if sig.get("cto"):
        ordered.append(SIGNAL_CTO)
    # Technical founder: founder + CTO/technical evidence in same segment.
    if sig.get("founder") and (
        sig.get("cto") or sig.get("leadership") or sig.get("founding")
    ):
        # Only for FOUNDER category; engineering CTOs get CTO signal alone.
        if category is RoleCategory.FOUNDER:
            ordered.append(SIGNAL_TECHNICAL_FOUNDER)
    if sig.get("founding"):
        ordered.append(SIGNAL_FOUNDING_ENGINEER)
    if sig.get("leadership"):
        # CTO already implies leadership; keep both for explicitness except
        # when CTO alone is the leadership evidence (avoid duplicate noise?
        # keep both per spec: CTO + ENGINEERING_LEADERSHIP).
        if SIGNAL_ENGINEERING_LEADERSHIP not in ordered:
            ordered.append(SIGNAL_ENGINEERING_LEADERSHIP)
    # Seniority signals (for ranking splits) when engineering matched.
    _normalize(str(sig.get("engineering") or ""))
    # Check full current norm instead: caller passes sig only; re-derive from
    # engineering evidence plus leadership/founding is insufficient for
    # senior/staff. Use evidence text: senior/staff/principal tokens.
    # Handled by caller via _seniority_signals; kept here for completeness.
    if sig.get("recruiting"):
        rec = str(sig.get("recruiting") or "").lower()
        if any(
            k in rec
            for k in (
                "technical recruiter",
                "engineering recruiter",
                "talent acquisition",
                "technical talent",
            )
        ) or rec in ("recruiter", "recruiting", "talent partner"):
            # Technical vs generic decided in ranking; emit base signal.
            ordered.append(SIGNAL_TECHNICAL_RECRUITER)
    if sig.get("non_eng_dev"):
        ordered.append(SIGNAL_NON_ENGINEERING_DEVELOPER)
    if sig.get("exclusion"):
        ordered.append(SIGNAL_EXPLICIT_NON_TARGET_DEPARTMENT)
    # Generic engineering signal last (when engineering matched but no
    # finer signal already captures it).
    if sig.get("engineering") and not any(
        s
        in ordered
        for s in (
            SIGNAL_CTO,
            SIGNAL_ENGINEERING_LEADERSHIP,
            SIGNAL_FOUNDING_ENGINEER,
        )
    ):
        # Seniority splits are added by _seniority_signals below.
        ordered.append(SIGNAL_ENGINEER)
    # Deduplicate preserving order.
    seen: set[str] = set()
    dedup: list[str] = []
    for s in ordered:
        if s not in seen:
            seen.add(s)
            dedup.append(s)
    return tuple(dedup)


def _seniority_signals(normalized_current: str) -> tuple[str, ...]:
    """Staff/Principal/Senior/Engineer sub-signals (deterministic)."""
    out: list[str] = []
    if re.search(r"\bstaff\b", normalized_current):
        out.append(SIGNAL_STAFF_ENGINEER)
    if re.search(r"\bprincipal\b", normalized_current):
        out.append(SIGNAL_PRINCIPAL_ENGINEER)
    if re.search(r"\bsenior\b", normalized_current):
        out.append(SIGNAL_SENIOR_ENGINEER)
    return tuple(out)


# ---------------------------------------------------------------------------
# RapidFuzz fallback (only when deterministic matching is insufficient).
# ---------------------------------------------------------------------------

_FUZZY_THRESHOLD = 90

_FUZZY_CHOICES: tuple[str, ...] = tuple(
    sorted(
        set(_ENGINEERING_PHRASES)
        | set(_FOUNDER_PHRASES)
        | set(_RECRUITING_PHRASES)
        | set(_EXCLUSION_PHRASES)
    )
)

_FUZZY_CATEGORY: dict[str, str] = {}
for _p in _ENGINEERING_PHRASES:
    _FUZZY_CATEGORY.setdefault(_normalize(_p), "ENGINEERING")
for _p in _FOUNDER_PHRASES:
    _FUZZY_CATEGORY.setdefault(_normalize(_p), "FOUNDER")
for _p in _RECRUITING_PHRASES:
    _FUZZY_CATEGORY.setdefault(_normalize(_p), "RECRUITING")
for _p in _EXCLUSION_PHRASES:
    _FUZZY_CATEGORY.setdefault(_normalize(_p), "EXCLUDED")

# Normalized choice list for deterministic fuzzy lookup.
_FUZZY_NORM_CHOICES: tuple[str, ...] = tuple(
    sorted(set(_normalize(p) for p in _FUZZY_CHOICES))
)


def _fuzzy_fallback(
    normalized_current: str, raw_current: str
) -> tuple[str | None, str, int] | None:
    """Return (category, matched_phrase, score) or None.

    Guards: short strings, ambiguous qualifiers, and weak-only text never
    fuzzy-match into a positive. Threshold is deliberately high.
    """
    if not _RAPIDFUZZ_AVAILABLE:
        return None
    query = (normalized_current or "").strip()
    if len(query) < 4:
        return None
    # Ambiguous qualifiers block engineering fuzzy elevation.
    if re.search(
        r"\b(solutions?|product|advocate|relations|devrel)\b", query
    ):
        # Still allow fuzzy EXCLUDED (e.g. typo'd "custmer success")? Keep it
        # simple and conservative: no fuzzy elevation at all here.
        pass
        # Fall through to a guarded lookup that only permits EXCLUDED below.
        result = process.extractOne(
            query, _FUZZY_NORM_CHOICES, scorer=fuzz.WRatio
        )
        if result is None:
            return None
        best, score, _ = result[0], int(result[1]), result[2:]
        # Guard: very short exclusion phrases ('pr', 'hr') must never fuzzy-
        # match longer queries ('product kepler' vs 'pr'); exact matching
        # already handles them deterministically.
        if len(str(best or "")) < 4:
            return None
        if score >= _FUZZY_THRESHOLD and _FUZZY_CATEGORY.get(best) == "EXCLUDED":
            return ("EXCLUDED", best, score)
        return None
    try:
        result = process.extractOne(
            query, _FUZZY_NORM_CHOICES, scorer=fuzz.WRatio
        )
    except Exception:
        return None
    if result is None:
        return None
    best, score = result[0], int(result[1])
    if score < _FUZZY_THRESHOLD:
        return None
    # Guard: short phrases must match exactly (handled above), never via fuzzy.
    if len(str(best or "")) < 4:
        return None
    category = _FUZZY_CATEGORY.get(best)
    if category is None:
        return None
    return (category, best, score)


# ---------------------------------------------------------------------------
# Optional local-model fallback (rules first, deterministic vetoes win).
#
# Pipeline: deterministic rules first -> local Ollama model ONLY when
# deterministic rules yield UNKNOWN for lack of evidence
# (vague/insufficient) and the campaign opts into ``rules_then_local_model``
# mode. The model is never consulted for hard vetoes (historical-only,
# founder/ceo evidence, non-engineering developer, exclusion, recruiting,
# ambiguous, or any already-resolved category), and never for profiles
# already resolved by reliable rules. A configurable confidence threshold
# gates weak predictions back to UNKNOWN. Company-qualifier gates apply to
# model founder/leadership outcomes exactly as they do to deterministic
# ones.
#
# The default campaign mode is ``rules_only``: no model client is created,
# no connection is opened, and nothing is downloaded. The fallback module
# (``apps.outreach.local_model``) is imported lazily inside the fallback
# path, so ``rules_only`` campaigns pay no import or init cost.
#
# Application-level determinism: same input -> same output (reused client,
# temperature 0, fixed prompt/thresholds). The model confidence is stored
# as model_score; application confidence stays below strong deterministic
# confidence (0.95) while clearing the eligibility cut (0.75) only for
# firm predictions.
# ---------------------------------------------------------------------------

try:
    from apps.outreach.local_model import (  # type: ignore
        DEFAULT_LOCAL_MODEL_MIN_CONFIDENCE as _DEFAULT_MIN_CONFIDENCE,
    )
except Exception:  # pragma: no cover - local_model module always present
    _DEFAULT_MIN_CONFIDENCE = 0.70  # type: ignore

try:
    from apps.outreach.local_model import (  # type: ignore
        LocalModelPrediction,
    )
    from apps.outreach.local_model import (  # type: ignore
        get_local_model_classifier as _get_local_model_classifier,
    )
    from apps.outreach.local_model import (  # type: ignore
        local_model_min_confidence as _local_model_min_confidence,
    )
except Exception:  # pragma: no cover - exercised via mock tests
    LocalModelPrediction = None  # type: ignore
    _get_local_model_classifier = None  # type: ignore
    _local_model_min_confidence = lambda: _DEFAULT_MIN_CONFIDENCE  # noqa: E731


def _classifier_mode_default() -> str:
    """Resolve the effective classifier mode (default: rules_only).

    Precedence: PEOPLE_CLASSIFIER_MODE, then the legacy
    PEOPLE_ZERO_SHOT_ENABLED flag (true opts INTO the model fallback),
    then the safe offline default ``rules_only``.
    """
    raw = os.getenv("PEOPLE_CLASSIFIER_MODE")
    if raw is not None and raw.strip():
        mode = raw.strip().lower()
        if mode not in CLASSIFIER_MODES:
            logger.warning(
                "CLASSIFIER_INVALID_MODE %s=%r; using %r",
                "PEOPLE_CLASSIFIER_MODE",
                raw,
                CLASSIFIER_MODE_RULES_ONLY,
            )
            return CLASSIFIER_MODE_RULES_ONLY
        return mode
    legacy = os.getenv("PEOPLE_ZERO_SHOT_ENABLED")
    if legacy is not None and legacy.strip():
        normalized = legacy.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL
        if normalized in {"0", "false", "no", "off"}:
            return CLASSIFIER_MODE_RULES_ONLY
        logger.warning(
            "CLASSIFIER_INVALID_MODE %s=%r; using %r",
            "PEOPLE_ZERO_SHOT_ENABLED",
            legacy,
            CLASSIFIER_MODE_RULES_ONLY,
        )
    return CLASSIFIER_MODE_RULES_ONLY


def _resolve_classifier_mode(
    use_zero_shot: bool | None,
    classifier_mode: str | None,
) -> str:
    """Resolve the effective classifier mode from args and environment."""
    if classifier_mode is not None and str(classifier_mode).strip():
        mode = str(classifier_mode).strip().lower()
        if mode not in CLASSIFIER_MODES:
            raise ValueError(
                f"invalid classifier_mode {classifier_mode!r}; "
                f"expected one of {list(CLASSIFIER_MODES)}"
            )
        return mode
    if use_zero_shot is not None:
        return (
            CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL
            if use_zero_shot
            else CLASSIFIER_MODE_RULES_ONLY
        )
    return _classifier_mode_default()


# ---------------------------------------------------------------------------
# Classification metrics: counters + timing for observability.
# ---------------------------------------------------------------------------


@dataclass
class ClassificationMetrics:
    """Process-wide classification counters (observability)."""

    rule_hits: int = 0
    model_fallbacks: int = 0
    unknown_results: int = 0
    model_failures: int = 0
    cache_hits: int = 0
    total_classifications: int = 0
    total_duration_ns: int = 0

    def snapshot(self) -> dict[str, int | float]:
        avg_ms = (
            round(self.total_duration_ns / self.total_classifications / 1e6, 4)
            if self.total_classifications
            else 0.0
        )
        return {
            "rule_hits": self.rule_hits,
            "model_fallbacks": self.model_fallbacks,
            "unknown_results": self.unknown_results,
            "model_failures": self.model_failures,
            "cache_hits": self.cache_hits,
            "total_classifications": self.total_classifications,
            "total_duration_ms": round(self.total_duration_ns / 1e6, 2),
            "avg_duration_ms": avg_ms,
        }


_metrics = ClassificationMetrics()
_metrics_lock = threading.Lock()


def get_classification_metrics() -> ClassificationMetrics:
    """Return a snapshot of the process-wide classification counters."""
    with _metrics_lock:
        return ClassificationMetrics(
            rule_hits=_metrics.rule_hits,
            model_fallbacks=_metrics.model_fallbacks,
            unknown_results=_metrics.unknown_results,
            model_failures=_metrics.model_failures,
            cache_hits=_metrics.cache_hits,
            total_classifications=_metrics.total_classifications,
            total_duration_ns=_metrics.total_duration_ns,
        )


def reset_classification_metrics() -> None:
    """Reset the process-wide classification counters (for tests/runs)."""
    with _metrics_lock:
        _metrics.rule_hits = 0
        _metrics.model_fallbacks = 0
        _metrics.unknown_results = 0
        _metrics.model_failures = 0
        _metrics.cache_hits = 0
        _metrics.total_classifications = 0
        _metrics.total_duration_ns = 0


def _metrics_record(*, duration_ns: int) -> None:
    with _metrics_lock:
        _metrics.total_duration_ns += duration_ns
        _metrics.total_classifications += 1


def _model_confidence(raw_confidence: float) -> float:
    """Conservative application confidence from a model confidence."""
    try:
        conf = 0.50 + 0.40 * float(raw_confidence)
    except Exception:
        return 0.5
    return round(min(0.90, max(0.5, conf)), 2)


def build_classification_text(
    title: str = "",
    headline: str = "",
    company_name: str = "",
    max_chars: int = 1000,
) -> str:
    """Build one controlled classification text (current-role dominant).

    Only includes fields that actually exist; never invents information.
    """
    parts: list[str] = []
    current = (title or "").strip()
    head = (headline or "").strip()
    company = (company_name or "").strip()
    if current:
        parts.append(f"Title: {current}")
    if head and head != current:
        parts.append(f"Headline: {head}")
    if company:
        parts.append(f"Company: {company}")
    text = "\n".join(parts).strip()
    if max_chars and len(text) > max_chars:
        text = text[:max_chars].strip()
    return text


def evidence_hash_for(title: str, headline: str, company_name: str) -> str:
    """Stable hash of the profile evidence used for classification.

    Used to detect changed evidence: when the hash differs from the
    persisted one the profile must be reclassified.
    """
    normalized = "\x1f".join(
        _normalize(part) for part in (title, headline, company_name)
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _map_local_model_prediction(
    pred: LocalModelPrediction,
    *,
    current: str,
    norm: str,
    company_name: str,
    min_confidence: float,
) -> RoleClassification | None:
    """Map a validated local-model prediction to a Classification or None.

    Returns None when the confidence is below the configurable threshold or
    a deterministic veto blocks promotion; the caller then keeps the
    original deterministic UNKNOWN result. Deterministic vetoes always
    win over model output.
    """
    try:
        category = RoleCategory(str(pred.category).strip().upper())
    except Exception:
        logger.info("LOCAL_MODEL_CLASSIFIED category=UNKNOWN reason=invalid-category")
        return None
    try:
        raw_conf = float(pred.confidence)
    except Exception:
        return None
    if not 0.0 <= raw_conf <= 1.0:
        return None
    if raw_conf < min_confidence:
        logger.info(
            "LOCAL_MODEL_CLASSIFIED category=%s conf=%.3f threshold=%.3f "
            "category=UNKNOWN reason=low-confidence",
            category.value,
            raw_conf,
            min_confidence,
        )
        return None

    # Different-company evidence blocks model promotion (same gate as
    # deterministic rules).
    if company_name and _segment_qualifier_mismatch_general(current, company_name):
        logger.info(
            "LOCAL_MODEL_CLASSIFIED category=%s conf=%.3f category=UNKNOWN "
            "reason=company-qualifier-mismatch",
            category.value,
            raw_conf,
        )
        return None
    if category is RoleCategory.FOUNDER and _company_qualifier_mismatch(
        current, _FOUNDER_TOKEN_RE, company_name
    ):
        logger.info(
            "LOCAL_MODEL_CLASSIFIED category=%s conf=%.3f category=UNKNOWN "
            "reason=company-qualifier-mismatch",
            category.value,
            raw_conf,
        )
        return None
    if category is RoleCategory.ENGINEERING and _detect_non_engineering_developer(
        norm
    ):
        logger.info(
            "LOCAL_MODEL_CLASSIFIED category=%s conf=%.3f category=UNKNOWN "
            "reason=non-engineering-developer-veto",
            category.value,
            raw_conf,
        )
        return None

    conf = _model_confidence(raw_conf)
    evidence = str(getattr(pred, "evidence", "") or "") or current
    reason = str(getattr(pred, "reason", "") or "") or (
        f"Local-model {category.value.lower()} role"
    )
    if category is RoleCategory.ENGINEERING:
        score = 75
        source = "local_model_engineering"
        ordered = [SIGNAL_ENGINEER, *_seniority_signals(norm)]
        signals: tuple[str, ...] = tuple(ordered)
    elif category is RoleCategory.RECRUITING:
        score = 70
        source = "local_model_recruiting"
        signals = ()
    elif category is RoleCategory.FOUNDER:
        score = 92
        source = "local_model_founder"
        cto_hit = _detect_cto(current, norm)
        signals = (
            (SIGNAL_TECHNICAL_FOUNDER, SIGNAL_CTO) if cto_hit else ()
        )
    else:
        score = 0
        source = "local_model_non_target"
        signals = ()
    logger.info(
        "LOCAL_MODEL_CLASSIFIED category=%s conf=%.3f model_conf=%.3f",
        category.value,
        conf,
        raw_conf,
    )
    return RoleClassification(
        category,
        score,
        reason,
        conf,
        evidence=evidence,
        source=source,
        current_role=current,
        signals=signals,
        model_score=round(raw_conf, 4),
        model_label=category.value,
        method=ClassificationMethod.LOCAL_MODEL.value,
    )


def _map_legacy_zs_prediction(
    pred,
    *,
    current: str,
    norm: str,
    company_name: str,
    min_score: float,
    min_margin: float,
) -> RoleClassification | None:
    """Map a legacy zero-shot-style prediction (label/key/score/margin).

    Retained for backward compatibility with injected test doubles that
    still produce the removed HF-style prediction objects.
    """
    try:
        top_score = float(pred.score)
    except Exception:
        return None
    try:
        margin = float(pred.margin)
    except Exception:
        margin = 0.0
    key = str(getattr(pred, "key", "") or "")
    model_label = str(getattr(pred, "label", "") or "")

    def _base_unknown() -> None:
        logger.info(
            "ZERO_SHOT_CLASSIFIED top=%s score=%.3f margin=%.3f category=UNKNOWN",
            key or model_label,
            top_score,
            margin,
        )
        return None

    if top_score < min_score or margin < min_margin:
        return _base_unknown()

    # Different-company evidence blocks model promotion (same gate as
    # deterministic rules).
    if company_name and _segment_qualifier_mismatch_general(current, company_name):
        logger.info(
            "ZERO_SHOT_CLASSIFIED top=%s score=%.3f margin=%.3f category=UNKNOWN "
            "reason=company-qualifier-mismatch",
            key or model_label,
            top_score,
            margin,
        )
        return None

    conf = _model_confidence(top_score)
    def log_and_make(category, reason, evidence, source, signals):
        return ((
                logger.info(
                    "ZERO_SHOT_CLASSIFIED top=%s score=%.3f margin=%.3f category=%s",
                    key or model_label,
                    top_score,
                    margin,
                    category.value,
                ),
                RoleClassification(
                    category,
                    75 if category is RoleCategory.ENGINEERING
                    else (70 if category is RoleCategory.RECRUITING else 92),
                    reason,
                    conf,
                    evidence=evidence,
                    source=source,
                    current_role=current,
                    signals=signals,
                    model_score=round(top_score, 4),
                    model_label=model_label,
                ),
            )[1])

    if key == "founder_or_cofounder":
        if _company_qualifier_mismatch(current, _FOUNDER_TOKEN_RE, company_name):
            return _base_unknown()
        cto_hit = _detect_cto(current, norm)
        signals: tuple[str, ...] = (
            (SIGNAL_TECHNICAL_FOUNDER, SIGNAL_CTO)
            if cto_hit
            else ()
        )
        return log_and_make(
            RoleCategory.FOUNDER,
            "Zero-shot founder role",
            current,
            "zero_shot_founder",
            signals,
        )
    if key in ("technical_leadership", "engineering_management"):
        if _segment_qualifier_mismatch_general(current, company_name):
            return _base_unknown()
        cto_hit = _detect_cto(current, norm)
        if cto_hit:
            return log_and_make(
                RoleCategory.ENGINEERING,
                "Zero-shot CTO / technical leadership role",
                cto_hit,
                "zero_shot_technical_leadership",
                (SIGNAL_CTO, SIGNAL_ENGINEERING_LEADERSHIP),
            )
        return log_and_make(
            RoleCategory.ENGINEERING,
            "Zero-shot engineering leadership role",
            current,
            "zero_shot_technical_leadership",
            (SIGNAL_ENGINEERING_LEADERSHIP,),
        )
    if key == "engineering":
        if _segment_qualifier_mismatch_general(current, company_name):
            return _base_unknown()
        if _detect_non_engineering_developer(norm):
            return _base_unknown()
        ordered = [SIGNAL_ENGINEER, *_seniority_signals(norm)]
        return log_and_make(
            RoleCategory.ENGINEERING,
            "Zero-shot engineering role",
            current,
            "zero_shot_engineering",
            tuple(ordered),
        )
    if key == "recruiting_or_talent_acquisition":
        text_norm = _normalize(f"{current} {norm}")
        technical = bool(
            re.search(
                r"\b(technical|engineering|talent\s+acquisition|talent\s+partner)\b",
                text_norm,
            )
        )
        return log_and_make(
            RoleCategory.RECRUITING,
            "Zero-shot recruiting role",
            current,
            "zero_shot_recruiting",
            (SIGNAL_TECHNICAL_RECRUITER,) if technical else (),
        )
    if key == "education_content_training":
        # Hard application rule: never an engineering target.
        return _base_unknown()
    # nonengineering_business / insufficient_current_role_evidence -> UNKNOWN.
    return _base_unknown()


def _map_fallback_prediction(
    pred,
    *,
    current: str,
    norm: str,
    company_name: str,
    min_confidence: float | None,
    min_score: float,
    min_margin: float,
) -> RoleClassification | None:
    """Map any fallback prediction to a Classification (or None -> UNKNOWN).

    Handles both local-model predictions (category/confidence/evidence/
    reason) and legacy zero-shot-style predictions (label/key/score/
    margin). Returns None when the prediction is too weak or a
    deterministic veto blocks it; the caller keeps the UNKNOWN fallback.
    """
    if isinstance(pred, LocalModelPrediction) or hasattr(pred, "category"):
        return _map_local_model_prediction(
            pred,  # type: ignore[arg-type]
            current=current,
            norm=norm,
            company_name=company_name,
            min_confidence=(
                _DEFAULT_MIN_CONFIDENCE if min_confidence is None else min_confidence
            ),
        )
    return _map_legacy_zs_prediction(
        pred,  # type: ignore[arg-type]
        current=current,
        norm=norm,
        company_name=company_name,
        min_score=min_score,
        min_margin=min_margin,
    )


def _maybe_fallback_classify(
    *,
    current: str,
    norm: str,
    headline: str,
    company_name: str,
    fallback: RoleClassification,
    mode: str,
    local_model_classifier=None,
    min_confidence: float | None = None,
    min_score: float = 0.60,
    min_margin: float = 0.10,
) -> RoleClassification:
    """Consult the optional fallback model, else return ``fallback``.

    Never invoked in ``rules_only`` mode. Never raises; every
    unavailable/weak/vetoed outcome keeps the deterministic ``fallback``
    result unchanged.
    """
    if mode != CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL:
        return fallback
    text = build_classification_text(current, headline, company_name)
    if not text:
        return fallback
    try:
        clf = local_model_classifier or _get_local_model_classifier()
    except Exception:
        logger.warning("LOCAL_MODEL_UNAVAILABLE classifier-init-failed")
        _bump_model_failures()
        return fallback
    try:
        pred = clf.classify(text)
    except Exception:
        logger.warning("LOCAL_MODEL_INFERENCE_FAILED")
        _bump_model_failures()
        return fallback
    if pred is None:
        logger.info("LOCAL_MODEL_FALLBACK_DETERMINISTIC no-prediction")
        return fallback
    _bump_model_fallbacks()
    mapped = _map_fallback_prediction(
        pred,
        current=current,
        norm=norm,
        company_name=company_name,
        min_confidence=min_confidence,
        min_score=min_score,
        min_margin=min_margin,
    )
    return mapped if mapped is not None else fallback


def _bump_model_fallbacks() -> None:
    with _metrics_lock:
        _metrics.model_fallbacks += 1


def _bump_model_failures() -> None:
    with _metrics_lock:
        _metrics.model_failures += 1


def _bump_rule_hit() -> None:
    with _metrics_lock:
        _metrics.rule_hits += 1


def _bump_unknown() -> None:
    with _metrics_lock:
        _metrics.unknown_results += 1


# ---------------------------------------------------------------------------
# Public API (signature preserved for people_workflow / ranking / tests).
# ---------------------------------------------------------------------------


def classify_role(
    title: str,
    headline: str = "",
    company_name: str = "",
    *,
    use_zero_shot: bool | None = None,
    zero_shot_classifier=None,
    zero_shot_min_score: float | None = None,
    zero_shot_min_margin: float | None = None,
    classifier_mode: str | None = None,
    local_model_classifier=None,
    min_confidence: float | None = None,
) -> RoleClassification:
    """Classify a person's CURRENT role (deterministic rules first).

    Only the extracted current-role segment is used as positive evidence.
    Historical mentions (former/previously/ex-) elsewhere never promote.

    Deterministic rules are authoritative. The optional fallback model
    (local Ollama service) is consulted ONLY when deterministic matching
    yields UNKNOWN for lack of evidence, and only in
    ``rules_then_local_model`` mode. The default mode is ``rules_only``:
    no model client is created and nothing is downloaded. The legacy
    ``use_zero_shot`` flag still works (True opts into the fallback).
    Hard vetoes (historical-only, founder/exec evidence, non-engineering
    developer, exclusion, recruiting, ambiguous, resolved categories)
    never reach the model. Same input always yields the same output.
    """
    mode = _resolve_classifier_mode(use_zero_shot, classifier_mode)
    started = time.perf_counter_ns()
    result = _classify_role_impl(
        title,
        headline,
        company_name,
        mode=mode,
        zero_shot_classifier=zero_shot_classifier,
        zero_shot_min_score=zero_shot_min_score,
        zero_shot_min_margin=zero_shot_min_margin,
        local_model_classifier=local_model_classifier,
        min_confidence=min_confidence,
    )
    duration_ns = time.perf_counter_ns() - started
    _metrics_record(duration_ns=duration_ns)
    if result.method != ClassificationMethod.LOCAL_MODEL.value:
        _bump_rule_hit()
    if result.category is RoleCategory.UNKNOWN:
        _bump_unknown()
    return result


def _classify_role_impl(
    title: str,
    headline: str,
    company_name: str,
    *,
    mode: str,
    zero_shot_classifier=None,
    zero_shot_min_score: float | None = None,
    zero_shot_min_margin: float | None = None,
    local_model_classifier=None,
    min_confidence: float | None = None,
) -> RoleClassification:
    """Implementation of :func:`classify_role` (mode already resolved)."""
    raw_title = (title or "").strip()
    raw_headline = (headline or "").strip()
    if not raw_title and not raw_headline:
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "No title/headline",
            0.3,
            evidence="",
            source="no_input",
            current_role="",
        )
    # The parsed title is the current-role field. A headline alone (without a
    # current-role title) is not sufficient positive evidence: historical or
    # side-venture mentions in a headline must never promote on their own.
    # This preserves the legacy contract where an empty title => UNKNOWN.
    if not raw_title:
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "No current-role title",
            0.4,
            evidence="",
            source="no_current_role",
            current_role="",
        )

    extracted = extract_current_role(raw_title, raw_headline, company_name)
    current = str(extracted["current"] or "")
    norm = str(extracted["normalized"] or "")
    method = str(extracted["method"] or "")

    if not current:
        if method == "all_historical":
            return RoleClassification(
                RoleCategory.UNKNOWN,
                0,
                "Historical role only; no current-role evidence",
                0.55,
                evidence="|".join(str(s) for s in extracted["historical"]),  # type: ignore[arg-type]
                source="historical_role_rule",
                current_role="",
            )
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "Insufficient current-role evidence",
            0.5,
            evidence="",
            source="current_role_extraction",
            current_role="",
        )

    sig = _signals(current)

    def _has_positive(s: dict[str, str | None]) -> bool:
        return any(
            s.get(k)
            for k in (
                "student",
                "founder",
                "ceo",
                "exclusion",
                "recruiting",
                "ambiguous",
                "engineering",
                "leadership",
                "cto",
                "founding",
                "non_eng_dev",
            )
        )

    # Headline fallback for truncated titles (e.g. parser yields
    # 'Building Stork' while the full headline 'Building Stork | CTO'
    # carries the strong CTO signal). Only when the title-derived segment
    # has no positive role evidence, the headline is present and distinct,
    # and the headline's best segment is a consistent current-role signal.
    # Empty-title contract preserved: headline alone never promotes.
    if not _has_positive(sig) and raw_headline and raw_headline != raw_title:
        try:
            h_ext = extract_current_role(raw_headline, "", company_name)
        except Exception:
            h_ext = {}
        h_current = str((h_ext or {}).get("current") or "")
        h_method = str((h_ext or {}).get("method") or "")
        if h_current and h_method != "all_historical":
            h_sig = _signals(h_current)
            if _has_positive(h_sig) and not _segment_qualifier_mismatch_general(
                h_current, company_name
            ):
                # Strong-signal gate: headline fallback only for CTO /
                # leadership / founding / engineering / founder / ceo.
                if any(
                    h_sig.get(k)
                    for k in (
                        "cto",
                        "leadership",
                        "founding",
                        "engineering",
                        "founder",
                        "ceo",
                    )
                ):
                    current = h_current
                    norm = str((h_ext or {}).get("normalized") or _normalize(current))
                    sig = h_sig

    # 1) Student/intern/apprentice: strong exclusion even with tech words,
    #    unless the CURRENT segment is also a founder (pathological override).
    if sig["student"] and not sig["founder"]:
        return RoleClassification(
            RoleCategory.EXCLUDED,
            0,
            "Intern/student/trainee role",
            0.98,
            evidence=str(sig["student"]),
            source="student_marker",
            current_role=current,
            signals=(SIGNAL_EXPLICIT_NON_TARGET_DEPARTMENT,),
        )

    # 2) Founder (current segment only; must match target company when named).
    founder_hit = sig["founder"]
    if founder_hit:
        if _company_qualifier_mismatch(current, _FOUNDER_TOKEN_RE, company_name):
            return RoleClassification(
                RoleCategory.UNKNOWN,
                0,
                "Founder signal names a different company",
                0.55,
                evidence=current,
                source="company_qualifier_rule",
                current_role=current,
            )
        # Technical founder (founder + CTO/leadership/founding in same
        # current segment) carries explicit CTO/technical-founder signals
        # for ranking while staying in the FOUNDER category.
        if sig["cto"]:
            return RoleClassification(
                RoleCategory.FOUNDER,
                92,
                "Founder",
                0.95,
                evidence=str(founder_hit),
                source="founder_title_ontology",
                current_role=current,
                signals=(SIGNAL_TECHNICAL_FOUNDER, SIGNAL_CTO),
            )
        # Founder + sales/exclusion in the same current segment still FOUNDER.
        if sig["ceo"]:
            return RoleClassification(
                RoleCategory.FOUNDER,
                95,
                "Founder + executive title",
                0.95,
                evidence=current,
                source="founder_title_ontology",
                current_role=current,
            )
        return RoleClassification(
            RoleCategory.FOUNDER,
            92,
            "Founder",
            0.95,
            evidence=str(founder_hit),
            source="founder_title_ontology",
            current_role=current,
        )
    if sig["ceo"]:
        if _company_qualifier_mismatch(current, _CEO_RE, company_name):
            return RoleClassification(
                RoleCategory.UNKNOWN,
                0,
                "Executive signal names a different company",
                0.55,
                evidence=current,
                source="company_qualifier_rule",
                current_role=current,
            )
        return RoleClassification(
            RoleCategory.FOUNDER,
            88,
            "Executive title (CEO)",
            0.92,
            evidence=str(sig["ceo"]),
            source="founder_title_ontology",
            current_role=current,
        )

    # 3) Non-engineering developer veto: 'Curriculum Developer' etc. must
    #    never become ENGINEERING via generic 'developer'. Prefer UNKNOWN
    #    (safe) over hard EXCLUDED unless clearly a non-target department.
    if sig["non_eng_dev"]:
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "Non-engineering developer title",
            0.8,
            evidence=str(sig["non_eng_dev"]),
            source="non_engineering_developer_rule",
            current_role=current,
            signals=(SIGNAL_NON_ENGINEERING_DEVELOPER,),
        )

    # 4) Explicit non-target departments win over weak positives.
    if sig["exclusion"]:
        return RoleClassification(
            RoleCategory.EXCLUDED,
            0,
            "Matched non-target department",
            0.96,
            evidence=str(sig["exclusion"]),
            source="exclusion_ontology",
            current_role=current,
            signals=(SIGNAL_EXPLICIT_NON_TARGET_DEPARTMENT,),
        )

    # 5) Recruiting (technical vs generic distinguished via signals).
    if sig["recruiting"]:
        rec_evidence = str(sig["recruiting"])
        rec_norm = _normalize(rec_evidence)
        is_technical = bool(
            re.search(
                r"\b(technical|engineering)\b.*\b(recruiter|recruiting)\b"
                r"|\btalent\s+acquisition\b|\btechnical\s+talent\b"
                r"|\b(head\s+of\s+(talent|recruiting)|recruiting\s+manager"
                r"|talent\s+(lead|partner|manager))\b",
                _normalize(current),
            )
            or rec_norm
            in (
                "technical recruiter",
                "engineering recruiter",
                "talent acquisition",
            )
        )
        signals: tuple[str, ...] = (
            (SIGNAL_TECHNICAL_RECRUITER,) if is_technical else ()
        )
        return RoleClassification(
            RoleCategory.RECRUITING,
            70,
            "HR/recruiting role",
            0.93,
            evidence=rec_evidence,
            source="recruiting_title_ontology",
            current_role=current,
            signals=signals,
        )

    # 6) Ambiguous titles: explicit UNKNOWN, never forced into ENGINEERING.
    if sig["ambiguous"]:
        # Sales-adjacent "sales engineer" is already EXCLUDED above; the rest
        # of the ambiguous list stays UNKNOWN here.
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "Ambiguous title; insufficient engineering evidence",
            0.6,
            evidence=str(sig["ambiguous"]),
            source="ambiguous_title_rule",
            current_role=current,
        )

    # 7) Engineering: CTO > leadership > founding > seniority > generic.
    #    Historical-only CTO/founder never reach here (filtered at extraction);
    #    different-company CTO/leadership qualifiers are rejected to UNKNOWN.
    if sig["engineering"]:
        eng = str(sig["engineering"])
        # CTO / technical leadership (token-aware, company-gated).
        if sig["cto"] or sig["leadership"]:
            if sig["cto"] and _company_qualifier_mismatch(
                current, _CTO_TOKEN_RE, company_name
            ):
                return RoleClassification(
                    RoleCategory.UNKNOWN,
                    0,
                    "Technical leadership signal names a different company",
                    0.55,
                    evidence=current,
                    source="company_qualifier_rule",
                    current_role=current,
                )
            if sig["leadership"] and _segment_qualifier_mismatch_general(
                current, company_name
            ):
                return RoleClassification(
                    RoleCategory.UNKNOWN,
                    0,
                    "Technical leadership signal names a different company",
                    0.55,
                    evidence=current,
                    source="company_qualifier_rule",
                    current_role=current,
                )
            leadership_evidence = str(sig["leadership"] or sig["cto"])
            base = _build_signals(sig, RoleCategory.ENGINEERING)
            senior_extra = _seniority_signals(norm)
            ordered: list[str] = list(base)
            for s in senior_extra:
                if s not in ordered:
                    ordered.append(s)
            # Ensure CTO + leadership both present for CTO cases.
            if sig["cto"]:
                if SIGNAL_CTO not in ordered:
                    ordered.insert(0, SIGNAL_CTO)
                if SIGNAL_ENGINEERING_LEADERSHIP not in ordered:
                    ordered.append(SIGNAL_ENGINEERING_LEADERSHIP)
            if sig["cto"]:
                return RoleClassification(
                    RoleCategory.ENGINEERING,
                    85,
                    "Current CTO / technical leadership role",
                    0.95,
                    evidence=leadership_evidence,
                    source="engineering_title_ontology",
                    current_role=current,
                    signals=tuple(ordered),
                )
            return RoleClassification(
                RoleCategory.ENGINEERING,
                85,
                "Engineering leadership role",
                0.95,
                evidence=leadership_evidence,
                source="engineering_title_ontology",
                current_role=current,
                signals=tuple(ordered),
            )
        # Founding engineer (elevated, still ENGINEERING).
        if sig["founding"]:
            if _segment_qualifier_mismatch_general(current, company_name):
                return RoleClassification(
                    RoleCategory.UNKNOWN,
                    0,
                    "Founding signal names a different company",
                    0.55,
                    evidence=current,
                    source="company_qualifier_rule",
                    current_role=current,
                )
            base = _build_signals(sig, RoleCategory.ENGINEERING)
            senior_extra = _seniority_signals(norm)
            ordered = list(base)
            for s in senior_extra:
                if s not in ordered:
                    ordered.append(s)
            return RoleClassification(
                RoleCategory.ENGINEERING,
                75,
                "Founding engineering role",
                0.95,
                evidence=str(sig["founding"]),
                source="engineering_title_ontology",
                current_role=current,
                signals=tuple(ordered),
            )
        # Generic engineering (with seniority sub-signals for ranking).
        base = _build_signals(sig, RoleCategory.ENGINEERING)
        senior_extra = _seniority_signals(norm)
        ordered = list(base)
        for s in senior_extra:
            if s not in ordered:
                ordered.append(s)
        if not ordered:
            ordered = [SIGNAL_ENGINEER]
        # Senior/staff/principal nuance: keep ENGINEERING category; ranking
        # distinguishes via signals/title while preserving 58-tier order.
        return RoleClassification(
            RoleCategory.ENGINEERING,
            75,
            "Matched canonical engineering title",
            0.95,
            evidence=eng,
            source="engineering_title_ontology",
            current_role=current,
            signals=tuple(ordered),
        )

    # 8) Vague wording without role evidence. The fallback model may
    #    resolve genuinely semantic cases; otherwise the vague UNKNOWN stays.
    if sig["vague"]:
        vague_fallback = RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "Vague tech-adjacent wording",
            0.65,
            evidence=str(sig["vague"]),
            source="vague_wording_rule",
            current_role=current,
        )
        return _maybe_fallback_classify(
            current=current,
            norm=norm,
            headline=raw_headline,
            company_name=company_name,
            fallback=vague_fallback,
            mode=mode,
            local_model_classifier=local_model_classifier,
            min_confidence=min_confidence,
            min_score=0.60 if zero_shot_min_score is None else zero_shot_min_score,
            min_margin=0.10 if zero_shot_min_margin is None else zero_shot_min_margin,
        )

    # 9) RapidFuzz fallback only (high threshold, deterministic).
    #    Never promote non-engineering-developer text via fuzzy 'developer'.
    if _detect_non_engineering_developer(norm):
        return RoleClassification(
            RoleCategory.UNKNOWN,
            0,
            "Non-engineering developer title",
            0.8,
            evidence=str(_detect_non_engineering_developer(norm)),
            source="non_engineering_developer_rule",
            current_role=current,
            signals=(SIGNAL_NON_ENGINEERING_DEVELOPER,),
        )
    fuzzy = _fuzzy_fallback(norm, current)
    if fuzzy is not None:
        category_name, matched, fscore = fuzzy
        if category_name == "ENGINEERING":
            return RoleClassification(
                RoleCategory.ENGINEERING,
                75,
                f"Fuzzy-matched engineering title ({fscore})",
                0.78,
                evidence=matched,
                source="fuzzy_engineering_ontology",
                current_role=current,
                signals=(SIGNAL_ENGINEER,),
            )
        if category_name == "FOUNDER":
            # Re-apply company-qualifier gate for fuzzy founder hits.
            if _company_qualifier_mismatch(
                current, _FOUNDER_TOKEN_RE, company_name
            ):
                return RoleClassification(
                    RoleCategory.UNKNOWN,
                    0,
                    "Founder signal names a different company",
                    0.55,
                    evidence=current,
                    source="company_qualifier_rule",
                    current_role=current,
                )
            return RoleClassification(
                RoleCategory.FOUNDER,
                92,
                f"Fuzzy-matched founder title ({fscore})",
                0.78,
                evidence=matched,
                source="fuzzy_founder_ontology",
                current_role=current,
            )
        if category_name == "RECRUITING":
            return RoleClassification(
                RoleCategory.RECRUITING,
                70,
                f"Fuzzy-matched recruiting title ({fscore})",
                0.78,
                evidence=matched,
                source="fuzzy_recruiting_ontology",
                current_role=current,
            )
        if category_name == "EXCLUDED":
            return RoleClassification(
                RoleCategory.EXCLUDED,
                0,
                f"Fuzzy-matched non-target department ({fscore})",
                0.8,
                evidence=matched,
                source="fuzzy_exclusion_ontology",
                current_role=current,
                signals=(SIGNAL_EXPLICIT_NON_TARGET_DEPARTMENT,),
            )

    insufficient_fallback = RoleClassification(
        RoleCategory.UNKNOWN,
        0,
        "Insufficient current-role evidence",
        0.5,
        evidence="",
        source="insufficient_evidence",
        current_role=current,
    )
    # 10) Optional local-model semantic fallback (vetoed/weak -> UNKNOWN).
    return _maybe_fallback_classify(
        current=current,
        norm=norm,
        headline=raw_headline,
        company_name=company_name,
        fallback=insufficient_fallback,
        mode=mode,
        local_model_classifier=local_model_classifier,
        min_confidence=min_confidence,
        min_score=0.60 if zero_shot_min_score is None else zero_shot_min_score,
        min_margin=0.10 if zero_shot_min_margin is None else zero_shot_min_margin,
    )


def classify_title(title: str) -> RoleClassification:
    return classify_role(title, "")


# ---------------------------------------------------------------------------
# Cache-aware classification: reuse persisted results when the profile
# evidence and the classifier version are unchanged.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProfileClassificationResult:
    """Outcome of a cache-aware :func:`classify_profile` call."""

    classification: RoleClassification
    method: str
    used_cache: bool
    evidence_hash: str
    classifier_version: str


def classification_from_stored(stored: dict) -> RoleClassification | None:
    """Rebuild a RoleClassification from a stored candidate row.

    Returns None when the row has no usable classification. Never
    invents evidence: missing fields stay empty.
    """
    if not stored:
        return None
    raw_category = str(stored.get("category") or "").strip()
    if not raw_category:
        return None
    try:
        category = RoleCategory(raw_category)
    except Exception:
        return None
    try:
        confidence = float(stored.get("confidence") or 0.0)
    except Exception:
        confidence = 0.0
    return RoleClassification(
        category=category,
        score=int(stored.get("score") or 0),
        reason=str(stored.get("reason") or ""),
        confidence=confidence,
        evidence=str(stored.get("evidence") or ""),
        source=f"stored_{stored.get('classification_method') or 'unknown'}",
        method=str(stored.get("classification_method") or ClassificationMethod.RULE.value),
    )


def should_reuse_stored_classification(
    stored: dict | None,
    *,
    evidence_hash: str,
    classifier_version: str,
    mode: str,
) -> bool:
    """True when a persisted classification may be reused as-is.

    Reuse requires: a stored result, an unchanged evidence hash, a
    matching classifier version, and a compatible method. MANUAL results
    always win; RULE results are reused in both modes; LOCAL_MODEL
    results are reused only when the fallback is still enabled (otherwise
    the deterministic rules re-evaluate the profile).
    """
    if not stored:
        return False
    if not str(stored.get("category") or "").strip():
        return False
    if not evidence_hash or stored.get("evidence_hash") != evidence_hash:
        return False
    if stored.get("classifier_version") != classifier_version:
        return False
    method = str(stored.get("classification_method") or "").strip().upper()
    if method == ClassificationMethod.MANUAL.value:
        return True
    if method == ClassificationMethod.RULE.value:
        return True
    if method == ClassificationMethod.LOCAL_MODEL.value:
        return mode == CLASSIFIER_MODE_RULES_THEN_LOCAL_MODEL
    return False


def classify_profile(
    title: str,
    headline: str = "",
    company_name: str = "",
    *,
    stored: dict | None = None,
    classifier_version: str | None = None,
    classifier_mode: str | None = None,
    local_model_classifier=None,
    min_confidence: float | None = None,
) -> ProfileClassificationResult:
    """Cache-aware classification for one profile.

    Reuses the persisted classification (``stored``) when the evidence
    hash and classifier version are unchanged; otherwise runs
    :func:`classify_role`. The caller persists the returned method,
    evidence, evidence hash, and classifier version alongside the
    category. Never raises; falls back to UNKNOWN on empty input.
    """
    version = classifier_version or CLASSIFIER_VERSION
    ev_hash = evidence_hash_for(title, headline, company_name)
    mode = (
        classifier_mode.strip().lower()
        if classifier_mode and str(classifier_mode).strip()
        else _classifier_mode_default()
    )
    if (
        mode in CLASSIFIER_MODES
        and should_reuse_stored_classification(
            stored, evidence_hash=ev_hash, classifier_version=version, mode=mode
        )
    ):
        cached = classification_from_stored(stored)
        if cached is not None:
            with _metrics_lock:
                _metrics.cache_hits += 1
            return ProfileClassificationResult(
                classification=cached,
                method=cached.method,
                used_cache=True,
                evidence_hash=ev_hash,
                classifier_version=version,
            )
    classification = classify_role(
        title,
        headline,
        company_name,
        classifier_mode=mode,
        local_model_classifier=local_model_classifier,
        min_confidence=min_confidence,
    )
    return ProfileClassificationResult(
        classification=classification,
        method=classification.method,
        used_cache=False,
        evidence_hash=ev_hash,
        classifier_version=version,
    )
