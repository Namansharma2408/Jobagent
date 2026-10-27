"""Role classification for hiring decision-maker discovery.

The taxonomy is deliberately **rule based** and **configurable**: every
category, phrase and weight lives in data (``DEFAULT_RULES``) and can be
overridden from the configuration file (``config/discovery.yaml``).

Three positive categories, following the discovery brief:

``recruiter_hr`` (Priority A)
    Recruiters and HR professionals: technical recruiter, talent
    acquisition, recruiting leadership, HR business partner, head of
    people, CHRO.
``founder_executive`` (Priority B)
    Founders and business leaders: founder, CEO, owner, managing
    director, CTO, president, managing partner.
``decision_maker`` (Priority C)
    Other decision-makers: workforce planning, recruitment operations,
    university / early-careers recruiting, staffing agency owners and
    directors, delivery directors of a recruitment or staffing firm.

Two negative categories:

``individual_contributor``
    Ordinary engineering roles (software engineer, backend engineer,
    QA engineer, ...) - excluded *unless* a positive rule matched.
``junior``
    Students, interns and junior roles - excluded even when a positive
    phrase is present ("Technical Recruiter Intern").

Guard rails (the brief is explicit about them):

* a technical term in a headline never suppresses an eligible person -
  a CTO, a technical recruiting manager, an engineering director and a
  technical founder all stay eligible;
* the exclusion rules only apply when **no** positive rule matched;
* a rule that needs context (a delivery director only counts at a
  recruitment or staffing firm) stays unmatched when the context is
  missing - the record is then unclassified instead of mislabelled.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field, replace


# ---------------------------------------------------------------------------
# Vocabulary
# ---------------------------------------------------------------------------

CATEGORY_RECRUITER = "recruiter_hr"
CATEGORY_FOUNDER = "founder_executive"
CATEGORY_DECISION_MAKER = "decision_maker"
CATEGORY_EXCLUDED = "excluded"
CATEGORY_UNCLASSIFIED = "unclassified"

QUALIFIED_CATEGORIES = (CATEGORY_RECRUITER, CATEGORY_FOUNDER, CATEGORY_DECISION_MAKER)

CATEGORY_LABELS: dict[str, str] = {
    CATEGORY_RECRUITER: "Priority A - recruiters and HR",
    CATEGORY_FOUNDER: "Priority B - founders and business leaders",
    CATEGORY_DECISION_MAKER: "Priority C - other decision-makers",
    CATEGORY_EXCLUDED: "Excluded - ordinary individual contributor",
    CATEGORY_UNCLASSIFIED: "Unclassified - needs review",
}

#: Scoring families.  A family contributes **once** per profile: the
#: highest matching rule inside a family wins.  This is what keeps
#: synonymous titles ("Head of Talent Acquisition" / "Talent Acquisition
#: Head") from being counted twice.
FAMILY_RECRUITER = "recruiter"
FAMILY_HR_PEOPLE = "hr_people"
FAMILY_EXECUTIVE = "executive"
FAMILY_HIRING_MANAGER = "hiring_manager"
FAMILY_LEADERSHIP = "leadership"
FAMILY_INDIVIDUAL_CONTRIBUTOR = "individual_contributor"
FAMILY_JUNIOR = "junior"

#: The weight of every family, used by :mod:`apps.outreach.discovery.scoring`.
FAMILY_WEIGHTS: dict[str, int] = {
    FAMILY_RECRUITER: 40,
    FAMILY_HR_PEOPLE: 30,
    FAMILY_EXECUTIVE: 30,
    FAMILY_HIRING_MANAGER: 25,
    FAMILY_LEADERSHIP: 20,
    FAMILY_INDIVIDUAL_CONTRIBUTOR: -40,
    FAMILY_JUNIOR: -30,
}


#: Context requirement: the rule only applies when the employer's name
#: shows that it is a recruitment / staffing business.
CONTEXT_RECRUITMENT_FIRM = "recruitment_firm"

_RECRUITMENT_FIRM_RE = re.compile(
    r"\b(staffing|staffing agency|recruitment|recruiting agency|recruitment agency|"
    r"recruitment consultancy|staffing firm|talent solutions|job agency|"
    r"people consultancy|hr consultancy|executive search|headhunting)\b",
    re.IGNORECASE,
)

#: Titles that contain a positive phrase but are not a role at all.
_PHRASE_GUARDS: tuple[str, ...] = (
    "founder mode",
    "founder s letter",
    "founder letter",
    "co founder s",
    "founder s story",
    "owner of a",
)

#: Action labels that are never a title.
_NON_TITLE_TEXT: frozenset[str] = frozenset(
    {
        "connect",
        "follow",
        "following",
        "message",
        "view",
        "view profile",
        "pending",
        "more",
        "see more",
        "saved",
        "save",
        "share",
    }
)


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RoleRule:
    """One classification rule.

    ``phrases``
        the title phrases that trigger the rule (normalized comparison);
    ``category``
        the positive category the rule assigns;
    ``family``
        the scoring family - one family contributes once per profile;
    ``requires_context``
        an optional context key; when the context is not present the rule
        does not match at all.
    """

    label: str
    category: str
    family: str
    phrases: tuple[str, ...] = ()
    requires_context: str = ""
    confidence: float = 0.95

    def matches(self, text: str) -> str | None:
        """Return the matched phrase, or ``None``."""
        for phrase in self.phrases:
            if phrase_match(text, phrase):
                return phrase
        return None


def _rule(
    label: str,
    category: str,
    family: str,
    phrases: tuple[str, ...],
    *,
    requires_context: str = "",
    confidence: float = 0.95,
) -> RoleRule:
    return RoleRule(
        label=label,
        category=category,
        family=family,
        phrases=tuple(phrases),
        requires_context=requires_context,
        confidence=confidence,
    )


# -- Priority A: recruiters and HR ------------------------------------------
RECRUITER_RULES: tuple[RoleRule, ...] = (
    _rule(
        "technical_recruiter",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        (
            "technical recruiter",
            "senior technical recruiter",
            "it recruiter",
            "engineering recruiter",
            "tech recruiter",
        ),
    ),
    _rule(
        "corporate_recruiter",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        ("corporate recruiter", "corporate recruitment"),
    ),
    _rule(
        "recruiting_manager",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        (
            "recruiting manager",
            "recruitment manager",
            "technical recruiting manager",
            "technical recruitment manager",
            "manager of recruiting",
        ),
    ),
    _rule(
        "talent_acquisition",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        (
            "talent acquisition",
            "talent acquisition specialist",
            "talent acquisition partner",
            "senior talent acquisition partner",
            "talent acquisition manager",
            "senior talent acquisition manager",
            "talent acquisition lead",
            "head of talent acquisition",
            "director of talent acquisition",
        ),
    ),
    _rule(
        "recruiting_lead",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        (
            "recruiting lead",
            "recruitment lead",
            "head of recruitment",
            "head of recruiting",
        ),
    ),
    _rule(
        "hr_business_partner",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        ("hr business partner", "human resources business partner"),
    ),
    _rule(
        "hr_manager",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        ("hr manager", "human resources manager"),
    ),
    _rule(
        "people_operations",
        CATEGORY_RECRUITER,
        FAMILY_RECRUITER,
        ("people operations manager", "people operations lead"),
    ),
    _rule(
        "hr_leadership",
        CATEGORY_RECRUITER,
        FAMILY_HR_PEOPLE,
        (
            "human resources director",
            "head of people",
            "vp of people",
            "vp people",
            "vice president of people",
            "chief human resources officer",
            "chief people officer",
        ),
    ),
)

# -- Priority B: founders and business leaders -------------------------------
FOUNDER_RULES: tuple[RoleRule, ...] = (
    _rule(
        "founder",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("founder", "co founder", "cofounder", "startup founder", "co startup founder"),
    ),
    _rule(
        "chief_executive",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("ceo", "chief executive officer"),
    ),
    _rule(
        "managing_director",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("managing director", "managing partner"),
    ),
    _rule(
        "owner",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("owner", "co owner", "business owner"),
    ),
    _rule(
        "president",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("president", "co president"),
    ),
    _rule(
        "cto",
        CATEGORY_FOUNDER,
        FAMILY_EXECUTIVE,
        ("cto", "chief technology officer", "chief technical officer"),
    ),
    _rule(
        "vp_engineering",
        CATEGORY_FOUNDER,
        FAMILY_LEADERSHIP,
        (
            "vp engineering",
            "vp of engineering",
            "vice president of engineering",
            "engineering director",
            "director of engineering",
            "head of engineering",
            "technical director",
            "director of technology",
        ),
    ),
    _rule(
        "hiring_manager",
        CATEGORY_FOUNDER,
        FAMILY_HIRING_MANAGER,
        ("hiring manager", "department head", "business unit head"),
    ),
)

# -- Priority C: other decision-makers --------------------------------------
DECISION_MAKER_RULES: tuple[RoleRule, ...] = (
    _rule(
        "workforce_planning",
        CATEGORY_DECISION_MAKER,
        FAMILY_HIRING_MANAGER,
        ("workforce planning manager", "workforce planning director", "workforce planning"),
    ),
    _rule(
        "recruitment_operations",
        CATEGORY_DECISION_MAKER,
        FAMILY_RECRUITER,
        (
            "recruitment operations manager",
            "recruiting operations manager",
            "recruitment operations",
            "recruiting operations",
        ),
    ),
    _rule(
        "university_recruiting",
        CATEGORY_DECISION_MAKER,
        FAMILY_RECRUITER,
        (
            "university recruiting manager",
            "university recruiter",
            "campus recruiting manager",
            "early careers recruiting manager",
            "early careers recruiter",
            "early career recruiter",
        ),
    ),
    _rule(
        "staffing_leadership",
        CATEGORY_DECISION_MAKER,
        FAMILY_EXECUTIVE,
        ("staffing agency owner", "staffing agency founder", "staffing director"),
    ),
    _rule(
        "people_and_culture",
        CATEGORY_DECISION_MAKER,
        FAMILY_HR_PEOPLE,
        (
            "people and culture",
            "people & culture",
            "culture and people",
        ),
    ),
    _rule(
        "delivery_director",
        CATEGORY_DECISION_MAKER,
        FAMILY_LEADERSHIP,
        ("delivery director",),
        requires_context=CONTEXT_RECRUITMENT_FIRM,
        confidence=0.85,
    ),
)

# -- Negative rules ----------------------------------------------------------
INDIVIDUAL_CONTRIBUTOR_RULES: tuple[RoleRule, ...] = (
    _rule(
        "software_engineer",
        CATEGORY_EXCLUDED,
        FAMILY_INDIVIDUAL_CONTRIBUTOR,
        (
            "software engineer",
            "software developer",
            "senior software engineer",
            "backend engineer",
            "backend developer",
            "frontend engineer",
            "front end engineer",
            "full stack developer",
            "full stack engineer",
            "fullstack developer",
            "data engineer",
            "qa engineer",
            "quality assurance engineer",
            "test engineer",
            "devops engineer",
            "site reliability engineer",
            "platform engineer",
            "mobile developer",
            "web developer",
            "individual contributor",
        ),
    ),
)

JUNIOR_RULES: tuple[RoleRule, ...] = (
    _rule(
        "student_or_intern",
        CATEGORY_EXCLUDED,
        FAMILY_JUNIOR,
        (
            "intern",
            "internship",
            "student",
            "trainee",
            "apprentice",
            "junior",
            "graduate",
            "working student",
        ),
    ),
)

DEFAULT_RULES: tuple[RoleRule, ...] = (
    RECRUITER_RULES + FOUNDER_RULES + DECISION_MAKER_RULES
    + INDIVIDUAL_CONTRIBUTOR_RULES + JUNIOR_RULES
)


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------


def normalize_title(text: str | None) -> str:
    """Normalize a title for phrase matching (case/accents/punctuation)."""
    raw = unicodedata.normalize("NFKD", text or "")
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
    raw = raw.casefold()
    raw = raw.replace("&", " and ")
    raw = re.sub(r"[^a-z0-9]+", " ", raw)
    return " ".join(raw.split())


def phrase_match(text: str, phrase: str) -> bool:
    """True when ``phrase`` occurs in ``text`` on word boundaries."""
    if not text or not phrase:
        return False
    padded = f" {text} "
    return f" {phrase} " in padded


def looks_like_a_title(text: str | None) -> bool:
    """Reject link labels and phrases that are not job titles."""
    normalized = normalize_title(text)
    if not normalized:
        return False
    if normalized in _NON_TITLE_TEXT:
        return False
    if len(normalized.split()) > 12:
        return False
    return True


def is_recruitment_firm(company_name: str | None) -> bool:
    """Whether the employer name shows a recruitment / staffing business."""
    return bool(_RECRUITMENT_FIRM_RE.search(company_name or ""))


def _context_satisfied(rule: RoleRule, context: dict | None) -> bool:
    context = context or {}
    if not rule.requires_context:
        return True
    if rule.requires_context == CONTEXT_RECRUITMENT_FIRM:
        return is_recruitment_firm(context.get("company_name"))
    return bool(context.get(rule.requires_context))


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


@dataclass
class RoleClassification:
    """The outcome of the role classifier."""

    category: str = CATEGORY_UNCLASSIFIED
    label: str = ""
    family: str = ""
    matched_keywords: list[str] = field(default_factory=list)
    rejection_reasons: list[str] = field(default_factory=list)
    confidence: float = 0.0
    evidence: dict = field(default_factory=dict)

    @property
    def is_qualified(self) -> bool:
        """A qualified decision-maker (Priority A, B or C)."""
        return self.category in QUALIFIED_CATEGORIES

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, self.category)

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "category_label": self.category_label,
            "label": self.label,
            "family": self.family,
            "matched_keywords": list(self.matched_keywords),
            "rejection_reasons": list(self.rejection_reasons),
            "confidence": round(self.confidence, 3),
            "evidence": dict(self.evidence),
        }


def classify_role(
    title: str | None,
    *,
    headline: str = "",
    company_name: str = "",
    context: dict | None = None,
    rules: tuple[RoleRule, ...] | None = None,
) -> RoleClassification:
    """Classify a profile into a discovery role category.

    The classification is deterministic: the same title and context always
    produce the same result, and every decision is explained.
    """
    rule_set = tuple(rules) if rules is not None else DEFAULT_RULES
    ctx = dict(context or {})
    if company_name:
        ctx.setdefault("company_name", company_name)

    raw_title = (title or "").strip()
    normalized = normalize_title(raw_title)
    evidence_text = normalized
    if headline:
        evidence_text = f"{normalized} {normalize_title(headline)}"

    if not normalized:
        return RoleClassification(
            category=CATEGORY_UNCLASSIFIED,
            rejection_reasons=["missing_title"],
            confidence=0.0,
            evidence={"method": "rules", "title": raw_title},
        )
    if not looks_like_a_title(raw_title):
        return RoleClassification(
            category=CATEGORY_UNCLASSIFIED,
            rejection_reasons=["not_a_title"],
            confidence=0.0,
            evidence={"method": "rules", "title": raw_title},
        )

    positive: list[tuple[RoleRule, str, float]] = []
    negatives: list[tuple[RoleRule, str]] = []
    for rule in rule_set:
        if rule.family in (FAMILY_INDIVIDUAL_CONTRIBUTOR, FAMILY_JUNIOR):
            matched = rule.matches(evidence_text)
            if matched:
                negatives.append((rule, matched))
            continue
        if not _context_satisfied(rule, ctx):
            continue
        matched = rule.matches(evidence_text)
        if matched:
            positive.append((rule, matched, rule.confidence))

    # A junior/student role is excluded even when a positive phrase is
    # present ("Technical Recruiter Intern" is not a decision-maker).
    junior = [(rule, matched) for rule, matched in negatives if rule.family == FAMILY_JUNIOR]
    if junior:
        rule, matched = junior[0]
        return RoleClassification(
            category=CATEGORY_EXCLUDED,
            label=rule.label,
            family=rule.family,
            matched_keywords=[matched],
            rejection_reasons=[f"junior_or_student_role:{matched}"],
            confidence=0.9,
            evidence={
                "method": "rules",
                "title": raw_title,
                "matched": matched,
                "rule": rule.label,
            },
        )

    if not positive:
        # Only negative rules matched: an ordinary individual contributor.
        if negatives:
            rule, matched = negatives[0]
            return RoleClassification(
                category=CATEGORY_EXCLUDED,
                label=rule.label,
                family=rule.family,
                matched_keywords=[matched],
                rejection_reasons=[f"individual_contributor:{matched}"],
                confidence=0.85,
                evidence={
                    "method": "rules",
                    "title": raw_title,
                    "matched": matched,
                    "rule": rule.label,
                },
            )
        return RoleClassification(
            category=CATEGORY_UNCLASSIFIED,
            rejection_reasons=["no_role_match"],
            confidence=0.3,
            evidence={"method": "rules", "title": raw_title},
        )

    # The longest match wins; ties are broken by the rule order (the
    # rules are ordered from the most specific to the most general).
    best_rule, best_phrase, best_confidence = max(
        positive,
        key=lambda item: (len(item[1]), -rule_set.index(item[0])),
    )
    if any(guard in normalized for guard in _PHRASE_GUARDS):
        return RoleClassification(
            category=CATEGORY_UNCLASSIFIED,
            rejection_reasons=["phrase_not_a_role"],
            confidence=0.3,
            evidence={"method": "rules", "title": raw_title},
        )

    matched_keywords = sorted({phrase for _, phrase, _ in positive})
    families = {rule.family for rule, _, _ in positive}
    return RoleClassification(
        category=best_rule.category,
        label=best_rule.label,
        family=best_rule.family,
        matched_keywords=matched_keywords,
        rejection_reasons=[],
        confidence=best_confidence,
        evidence={
            "method": "rules",
            "title": raw_title,
            "matched": best_phrase,
            "rule": best_rule.label,
            "families": sorted(families),
            "company_name": company_name,
        },
    )


def rules_from_config(payload: dict | None) -> tuple[RoleRule, ...]:
    """Build the rule set from the configuration file.

    The configuration format is a list of rule mappings::

        rules:
          - label: technical_recruiter
            category: recruiter_hr
            family: recruiter
            phrases: ["technical recruiter"]

    A malformed entry is skipped (and reported by the caller) rather than
    breaking the whole taxonomy.
    """
    if not payload:
        return DEFAULT_RULES
    rules: list[RoleRule] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        label = str(entry.get("label") or "").strip()
        category = str(entry.get("category") or CATEGORY_UNCLASSIFIED).strip()
        family = str(entry.get("family") or "").strip()
        phrases = entry.get("phrases") or []
        if isinstance(phrases, str):
            phrases = [phrases]
        normalized_phrases = tuple(
            normalize_title(str(phrase)) for phrase in phrases if str(phrase).strip()
        )
        if not label or not family or not normalized_phrases:
            continue
        rules.append(
            RoleRule(
                label=label,
                category=category,
                family=family,
                phrases=normalized_phrases,
                requires_context=str(entry.get("requires_context") or ""),
                confidence=float(entry.get("confidence", 0.95) or 0.95),
            )
        )
    return tuple(rules) or DEFAULT_RULES


def with_rules(rules: tuple[RoleRule, ...], **changes) -> RoleRule:
    """Return a copy of a rule with the given changes (helper for tests)."""
    return replace(rules[0], **changes) if rules else RoleRule("", "", "", ())
