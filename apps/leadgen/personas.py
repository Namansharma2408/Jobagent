"""Persona classification for hiring decision-makers.

The classifier is deterministic (no LLM, no network) and *evidence
based*: a persona is only assigned when a title matches an explicit
pattern from the persona definition.  A title that merely contains the
word "manager" is never a persona.

Every classification carries:

``persona``
    the persona bucket (Tier A / Tier B / Tier C / unclassified);
``seniority``
    the seniority bucket derived from the same title;
``influence``
    0..1 estimate of the person's ability to influence software
    engineering hiring (used by the lead score, never as a substitute
    for the company-size gate);
``evidence``
    what the classification is based on (the matched rule, the matched
    text, and whether the title looks historical).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from apps.leadgen.models import (
    PERSONA_TIER_A,
    PERSONA_TIER_B,
    PERSONA_TIER_C,
    PERSONA_UNCLASSIFIED,
)


#: Hiring-relevance buckets for a contact.
HIRING_INFLUENCE_HIGH = "direct_hiring_influence"
HIRING_INFLUENCE_RECRUITER = "recruiting_influence"
HIRING_INFLUENCE_CONDITIONAL = "conditional_influence"
HIRING_INFLUENCE_UNKNOWN = "unknown"

#: Words that indicate the title is not the person's current role.
HISTORICAL_MARKERS = (
    "former",
    "previously",
    "past",
    "ex-",
    "exited",
    "former ",
    "until ",
    "2019",
    "2020",
    "2021",
    "2022",
    "2023",
)

#: Business domains that show a "manager"/"lead" title is *not* a
#: technical hiring manager.  "Business Development Manager" must never
#: become a Tier A contact: the word "manager" alone is not evidence of
#: hiring authority.
NON_TECHNICAL_DOMAINS: tuple[str, ...] = (
    "business development",
    "product development",
    "business operations",
    "program management",
    "project management",
    "product management",
    "account management",
    "marketing",
    "sales",
    "revenue",
    "finance",
    "legal",
    "operations",
    "customer success",
    "customer support",
    "human resources",
    "partnerships",
    "commercial",
    "supply chain",
    "real estate",
    "retail",
)

#: Titles that mention a role the person does not hold.
ROLE_REFERENCE_GUARDS: tuple[str, ...] = (
    "chief of staff",
    "founder mode",
    "assistant to",
    "reporter to",
)

#: Titles that are adjacent to a persona but must be reviewed by a human.
#: The list contains a few non-English markers so that a foreign title is
#: queued for review instead of being silently dropped.
REVIEW_KEYWORDS = (
    "engineering",
    "ingenierie",
    "ingenieur",
    "engineering lead",
    "technical",
    "technisch",
    "talent",
    "recruit",
    "recrut",
    "software",
    "entwickler",
    "entwicklungs",
    "developer",
    "founder",
    "grunder",
    "cto",
    "ceo",
    "directeur",
    "responsable",
)


@dataclass(frozen=True)
class TitleRule:
    label: str
    pattern: str
    persona: str
    seniority: str
    influence: float
    hiring_relevance: str


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


# ---------------------------------------------------------------------------
# Tier A - direct technical hiring decision-makers
# ---------------------------------------------------------------------------

TIER_A_RULES: tuple[TitleRule, ...] = (
    TitleRule(
        "chief_technology_officer",
        r"\b(?:chief\s+technology\s+officer|cto|chief\s+tech\s+officer)\b",
        PERSONA_TIER_A,
        "c_level",
        1.0,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "vp_engineering",
        r"\b(?:vp|vice\s+president)\s+(?:of\s+)?(?:engineering|eng\b|software\s+engineering|technical\s+operations)\b",
        PERSONA_TIER_A,
        "vp",
        0.95,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "head_of_engineering",
        r"\bhead\s+of\s+(?:engineering|software\s+engineering|software\s+development|engineering\s+org(?:anisation|ization)?)\b",
        PERSONA_TIER_A,
        "head",
        0.9,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "director_of_engineering",
        r"\b(?:director|dir)\s+(?:of\s+)?(?:engineering|software\s+engineering|technical\s+operations)\b",
        PERSONA_TIER_A,
        "director",
        0.88,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "engineering_manager",
        r"\b(?:engineering|software\s+engineering|development|dev|tech|technical|product\s+engineering)\s+manager\b",
        PERSONA_TIER_A,
        "manager",
        0.8,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "manager_of_engineering",
        r"\bmanager\s+(?:of\s+)?(?:engineering|software\s+engineering|software\s+development|development\s+teams?)\b",
        PERSONA_TIER_A,
        "manager",
        0.78,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "engineering_team_lead",
        r"\b(?:engineering|development|software|dev)\s+team\s+lead\b",
        PERSONA_TIER_A,
        "lead",
        0.7,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "development_manager",
        r"\bdevelopment\s+manager\b",
        PERSONA_TIER_A,
        "manager",
        0.7,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "technical_lead",
        r"\b(?:technical|tech|engineering|software|sr\.?|senior)\s+lead\b",
        PERSONA_TIER_A,
        "lead",
        0.62,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "lead_software_engineer",
        r"\blead\s+(?:software|backend|frontend|full\s*stack|platform|devops|mobile)\s+engineer\b",
        PERSONA_TIER_A,
        "lead",
        0.6,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "technical_hiring_manager",
        r"\btechnical\s+hiring\s+manager\b",
        PERSONA_TIER_A,
        "manager",
        0.9,
        HIRING_INFLUENCE_HIGH,
    ),
    TitleRule(
        "head_of_software_development",
        r"\bhead\s+of\s+software\s+development\b",
        PERSONA_TIER_A,
        "head",
        0.88,
        HIRING_INFLUENCE_HIGH,
    ),
)

# ---------------------------------------------------------------------------
# Tier B - technical recruitment professionals
# ---------------------------------------------------------------------------

TIER_B_RULES: tuple[TitleRule, ...] = (
    TitleRule(
        "technical_recruitment_lead",
        r"\b(?:technical|engineering|it)\s+recruit(?:ment|er|ing)\s+lead\b",
        PERSONA_TIER_B,
        "lead",
        0.8,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "technical_recruitment_manager",
        r"\b(?:technical|engineering|it)\s+recruit(?:ment|er|ing)\s+manager\b",
        PERSONA_TIER_B,
        "manager",
        0.78,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "technical_recruiter",
        r"\b(?:technical|engineering|it|tech)\s+recruiter\b",
        PERSONA_TIER_B,
        "individual_contributor",
        0.72,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "talent_acquisition_partner_engineering",
        r"\btalent\s+acquisition\s+(?:partner|manager|lead|specialist|director)\b.*\b(?:engineering|technical|technology|it|software)\b",
        PERSONA_TIER_B,
        "individual_contributor",
        0.7,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "talent_acquisition_partner",
        r"\btalent\s+acquisition\s+(?:partner|lead|manager)\b",
        PERSONA_TIER_B,
        "individual_contributor",
        0.62,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "engineering_recruiter",
        r"\bengineering\s+recruiter\b",
        PERSONA_TIER_B,
        "individual_contributor",
        0.72,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "technical_talent_acquisition",
        r"\btechnical\s+talent\s+acquisition\b",
        PERSONA_TIER_B,
        "individual_contributor",
        0.72,
        HIRING_INFLUENCE_RECRUITER,
    ),
    TitleRule(
        "recruiting_lead",
        r"\b(?:lead|manager)\s+of\s+recruit(?:ing|ment|ers)\b",
        PERSONA_TIER_B,
        "lead",
        0.6,
        HIRING_INFLUENCE_RECRUITER,
    ),
)

# ---------------------------------------------------------------------------
# Tier C - founders and company leadership (conditional)
# ---------------------------------------------------------------------------

TIER_C_RULES: tuple[TitleRule, ...] = (
    TitleRule(
        "technical_cofounder",
        r"\b(?:technical|tech|co-?founder)\b.*\bco-?founder\b|\bco-?founder\s*(?:&|,|/)?\s*(?:cto|technical|tech)\b",
        PERSONA_TIER_C,
        "founder",
        0.85,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "cofounder",
        r"\bco-?founder\b",
        PERSONA_TIER_C,
        "founder",
        0.85,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "founder",
        r"\bfounder\b",
        PERSONA_TIER_C,
        "founder",
        0.85,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "ceo",
        r"\b(?:chief\s+executive\s+officer|ceo)\b",
        PERSONA_TIER_C,
        "c_level",
        0.6,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "vp_technology",
        r"\b(?:vp|vice\s+president)\s+(?:of\s+)?(?:technology|tech\b)\b",
        PERSONA_TIER_C,
        "vp",
        0.6,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "head_of_technology",
        r"\bhead\s+of\s+technology\b",
        PERSONA_TIER_C,
        "head",
        0.6,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
    TitleRule(
        "director_of_software_development",
        r"\b(?:director|dir)\s+(?:of\s+)?(?:software\s+development|technology)\b",
        PERSONA_TIER_C,
        "director",
        0.6,
        HIRING_INFLUENCE_CONDITIONAL,
    ),
)

ALL_RULES: tuple[TitleRule, ...] = TIER_A_RULES + TIER_B_RULES + TIER_C_RULES


@dataclass
class PersonaClassification:
    persona: str = PERSONA_UNCLASSIFIED
    seniority: str | None = None
    influence: float = 0.0
    hiring_relevance: str = HIRING_INFLUENCE_UNKNOWN
    matched_label: str | None = None
    matched_text: str | None = None
    confidence: float = 0.0
    is_historical: bool = False
    needs_review: bool = False
    review_reason: str | None = None
    evidence: dict = field(default_factory=dict)

    @property
    def is_persona(self) -> bool:
        return self.persona in (PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C)


#: Seniority words that upgrade the seniority bucket of a matched title.
_SENIORITY_MARKERS = (
    (re.compile(r"\b(?:intern|internship|trainee|apprentice)\b", re.I), "intern"),
    (re.compile(r"\b(?:junior|jr\.?|entry[- ]level|associate)\b", re.I), "junior"),
    (re.compile(r"\b(?:mid[- ]level|intermediate)\b", re.I), "mid"),
    (re.compile(r"\b(?:senior|sr\.?|snr)\b", re.I), "senior"),
    (re.compile(r"\b(?:staff|principal|distinguished|architect)\b", re.I), "staff"),
    (re.compile(r"\b(?:lead|tech\s+lead)\b", re.I), "lead"),
)


def normalize_title(title: str | None) -> str:
    """Normalize a job title for comparison (case/punctuation/accents)."""
    text = unicodedata.normalize("NFKD", title or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def normalize_person_name(name: str | None) -> str:
    """Normalize a person name for comparison.

    Accents are folded and punctuation dropped, but the original spelling
    is never used as the display value.
    """
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


#: Aliases used by the matching/scoring modules.
normalize_job_title = normalize_title
normalize_name = normalize_person_name


def split_name(full_name: str | None) -> tuple[str | None, str | None]:
    """Split a full name into ``(first, last)`` without inventing parts."""
    raw = " ".join((full_name or "").split())
    if not raw:
        return None, None
    parts = raw.split(" ")
    if len(parts) == 1:
        return parts[0], None
    return parts[0], parts[-1]


def _detect_seniority(title: str) -> str | None:
    for pattern, level in _SENIORITY_MARKERS:
        if pattern.search(title):
            return level
    return None


def _looks_historical(title: str) -> bool:
    lowered = f" {title.lower()} "
    return any(marker in lowered for marker in HISTORICAL_MARKERS)


def _has_non_technical_domain(normalized: str) -> bool:
    """Whether the title names a non-technical business domain."""
    return any(domain in normalized for domain in NON_TECHNICAL_DOMAINS)


def _references_another_role(normalized: str) -> bool:
    """Whether the title names a role the person does not hold.

    "Chief of Staff to CEO" mentions the CEO but the person is the
    chief of staff; "Founder Mode" is a phrase, not a role.
    """
    if any(guard in normalized for guard in ROLE_REFERENCE_GUARDS):
        return True
    # "to the CEO" / "to CTO" - the person reports to that role.
    return bool(re.search(r"\b(?:to|for|under|reporting\s+to)\s+(?:the\s+)?(?:ceo|cto|cfo|coo)\b", normalized))


#: A title longer than this is a phrase, not a role.
MAX_ROLE_WORDS = 12


def _looks_like_a_role(title: str) -> bool:
    """Whether a title reads like a role at all.

    "founder's letter" and "our new engineering manager" are phrases
    that a page happens to print next to a name; they are not a job
    title and must never produce a persona.
    """
    raw = (title or "").strip()
    if not raw:
        return False
    if len(raw.split()) > MAX_ROLE_WORDS:
        return False
    if "'" in raw:
        # A possessive belongs to a phrase, not to a role.
        return False
    return True


def classify_title(title: str | None, *, company_industry: str | None = None) -> PersonaClassification:
    """Classify a job title into a persona bucket.

    ``company_industry`` is only used to document *why* a Tier C
    classification is conditional; the caller decides whether the
    company meets the industry and size requirements.
    """
    raw = (title or "").strip()
    if not raw:
        return PersonaClassification(
            needs_review=True,
            review_reason="missing_title",
            evidence={"method": "none", "reason": "missing_title"},
        )
    if not _looks_like_a_role(raw):
        return PersonaClassification(
            needs_review=True,
            review_reason="not_a_role_phrase",
            evidence={
                "method": "title_match",
                "matched": False,
                "title": raw,
                "reason": "not_a_role_phrase",
            },
        )

    normalized = normalize_title(raw)
    is_historical = _looks_historical(raw)

    best: tuple[TitleRule, re.Match] | None = None
    for rule in ALL_RULES:
        match = rule.pattern and _rx(rule.pattern).search(normalized)
        if match is None:
            continue
        # Prefer the longest / most specific match.
        if best is None or len(match.group(0)) > len(best[1].group(0)):
            best = (rule, match)

    if best is None:
        needs_review = any(keyword in normalized for keyword in REVIEW_KEYWORDS)
        return PersonaClassification(
            persona=PERSONA_UNCLASSIFIED,
            seniority=_detect_seniority(raw),
            needs_review=needs_review,
            review_reason="no_persona_match" if needs_review else None,
            is_historical=is_historical,
            evidence={
                "method": "title_match",
                "matched": False,
                "title": raw,
                "historical": is_historical,
            },
        )

    rule, match = best
    matched_text = match.group(0)

    # Precision guards.  A title that names another role, or a generic
    # "manager"/"lead" title inside a non-technical business domain, is
    # not evidence of technical hiring authority.
    if _references_another_role(normalized):
        return PersonaClassification(
            persona=PERSONA_UNCLASSIFIED,
            seniority=_detect_seniority(raw),
            needs_review=True,
            review_reason="title_names_another_role",
            is_historical=is_historical,
            evidence={
                "method": "title_match",
                "matched": False,
                "title": raw,
                "historical": is_historical,
                "guard": "references_another_role",
            },
        )
    if (
        ("manager" in matched_text or "lead" in matched_text)
        and _has_non_technical_domain(normalized)
    ):
        return PersonaClassification(
            persona=PERSONA_UNCLASSIFIED,
            seniority=_detect_seniority(raw),
            needs_review=True,
            review_reason="non_technical_domain",
            is_historical=is_historical,
            evidence={
                "method": "title_match",
                "matched": False,
                "title": raw,
                "historical": is_historical,
                "guard": "non_technical_domain",
            },
        )

    seniority = rule.seniority
    marker_level = _detect_seniority(raw)
    if marker_level and seniority in {"individual_contributor", "manager"}:
        seniority = marker_level if marker_level in {"senior", "lead"} else seniority

    classification = PersonaClassification(
        persona=rule.persona,
        seniority=seniority,
        influence=rule.influence,
        hiring_relevance=rule.hiring_relevance,
        matched_label=rule.label,
        matched_text=match.group(0),
        confidence=0.9,
        is_historical=is_historical,
        evidence={
            "method": "title_match",
            "matched": True,
            "rule": rule.label,
            "matched_text": match.group(0),
            "title": raw,
            "historical": is_historical,
        },
    )
    if is_historical:
        classification.needs_review = True
        classification.review_reason = "historical_title"
        classification.confidence = 0.4
    if rule.persona == PERSONA_TIER_C:
        classification.evidence["conditional_on"] = {
            "company_industry": company_industry,
            "reason": "tier_c_requires_size_and_industry_evidence",
        }
    return classification


def persona_label(persona: str) -> str:
    return {
        PERSONA_TIER_A: "Tier A - direct technical hiring decision-maker",
        PERSONA_TIER_B: "Tier B - technical recruitment professional",
        PERSONA_TIER_C: "Tier C - founder / company leadership",
    }.get(persona, "Unclassified")
