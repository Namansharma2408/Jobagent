from __future__ import annotations

import logging
import math
import re
from typing import Any
from .models import (
    FieldKind,
    FormField,
    Resolution,
    ResolutionSource,
)
from apps.knowledge.store import KnowledgeStore
from .validator import FormValidator
from pathlib import Path

logger = logging.getLogger(__name__)

# Minimum knowledge score accepted. Anything below is a weak match and
# must go to HITL rather than being filled. Exact (100), normalized (90)
# and alias (80) matches pass; bare field_kind (40) never passes.
MIN_KNOWLEDGE_SCORE = 60.0
MIN_KNOWLEDGE_SCORE_REQUIRED = 75.0

try:
    from apps.applications.timing import (
        TimingContext,
        create_timing_context,
    )
except Exception:  # pragma: no cover - timing is observability only
    TimingContext = Any  # type: ignore[assignment,misc]
    def create_timing_context(**kwargs):
        return None  # type: ignore[assignment]

# Precompiled alias patterns: avoids re.compile via re.search on every
# field x alias comparison in deterministic_answer hot path.
_ALIAS_PATTERNS: dict[str, re.Pattern[str]] = {}


def _unrecorded_technologies(text: str, skill_exp) -> list[str]:
    """Technologies named in ``text`` with no recorded years (> 0)."""
    try:
        from apps.application_intelligence.resume.jd_skills import canonical_skill, skills_in
    except Exception:
        return []
    mentioned = skills_in(text or "")
    if not mentioned:
        return []
    known = set()
    if isinstance(skill_exp, dict):
        for name, years in skill_exp.items():
            try:
                if name and float(years) > 0:
                    known.add(canonical_skill(str(name)).lower())
            except (TypeError, ValueError):
                continue
    return sorted(m for m in mentioned if m.lower() not in known)


def _whole_years(value, text: str, field) -> str:
    """Years as a floored whole number unless the question asks for decimals."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if re.search(r"\bdecimal\b|e\.g\.?\s*\d+\.\d", text or "", re.I):
        return f"{number:g}"
    if 0 < number < 1:
        return "1"  # operator rule: half a year is answered as 1 when a whole number is required
    return str(int(math.floor(number + 1e-9)))


def _alias_pattern(alias: str) -> re.Pattern[str]:
    pattern = _ALIAS_PATTERNS.get(alias)
    if pattern is None:
        pattern = re.compile(
            rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])"
        )
        _ALIAS_PATTERNS[alias] = pattern
    return pattern


# Kinds with a direct profile mapping: resolved without scanning the
# full generic alias table when the kind alone determines the answer.
_DIRECT_KIND_KEYS: dict[str, str] = {}


class _null_stage:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *args: Any) -> None:
        return None


ALIASES: dict[str, tuple[str, ...]] = {

    # ============================================================
    # NAME
    # ============================================================

    "first_name": (
        "first name",
        "first-name",
        "given name",
        "given-name",
        "firstname",
        # Phase 4 item 24: bare "first" removed — it matched any
        # question containing the common word ("First day available?",
        # "first job") and returned the first name (wrong answer).
        "forename",
        "fore name",
        "personal name",
        "candidate first name",
        "applicant first name",
        "legal first name",
        "preferred first name",
        "preferred given name",
    ),

    "last_name": (
        "last name",
        "last-name",
        "family name",
        "family-name",
        "surname",
        "lastname",
        # Phase 4 item 24: bare "last"/"family" removed — "last"
        # matched "last company"/"last drawn salary" (salary question
        # answered with a surname); "family" matched "Family home
        # address?" (address question answered with a surname).
        "candidate last name",
        "applicant last name",
        "legal last name",
        "preferred last name",
        "preferred family name",
    ),

    "name": (
        "full name",
        "full-name",
        "candidate name",
        "applicant name",
        "your name",
        "name",
        "complete name",
        "legal name",
        "display name",
        "preferred name",
        "full legal name",
        "candidate full name",
        "applicant full name",
    ),

    # ============================================================
    # CONTACT
    # ============================================================

    "email": (
        "email",
        "e-mail",
        "email address",
        "e-mail address",
        "email id",
        "e-mail id",
        "mail id",
        "mail address",
        "electronic mail",
        "contact email",
        "contact e-mail",
        "personal email",
        "personal email address",
        "primary email",
        "primary email address",
        "candidate email",
        "applicant email",
        "candidate email address",
        "applicant email address",
        "work email",
        "professional email",
    ),

    "phone": (
        "phone",
        "phone number",
        "phone no",
        "phone no.",
        "telephone",
        "telephone number",
        "telephone no",
        "telephone no.",
        "mobile",
        "mobile number",
        "mobile no",
        "mobile no.",
        "mobile phone",
        "mobile phone number",
        "cell phone",
        "cell phone number",
        "contact number",
        "contact no",
        "contact no.",
        "contact phone",
        "contact phone number",
        "primary phone",
        "primary phone number",
        "personal phone",
        "personal phone number",
        "candidate phone",
        "candidate phone number",
        "applicant phone",
        "applicant phone number",
        "phone contact",
        "mobile contact",
    ),

    # ============================================================
    # LOCATION
    # ============================================================

    "address": (
        "address",
        "current address",
        "present address",
        "residential address",
        "home address",
        "permanent address",
        "mailing address",
        "postal address",
        "street address",
        "current residence",
        "residential location",
    ),

    "city": (
        "city",
        "current city",
        "present city",
        "residing city",
        "resident city",
        "city of residence",
        "current location city",
        "present location city",
        "home city",
        "native city",
        # Phase 4 item 24: bare "location" removed — it matched ANY
        # location question (country/state/COLLEGE location) and
        # returned the city. Keep the anchored variants below.
        "current location",
        "present location",
        "base location",
        "based in",
        "where are you located",
        "where do you live",
        "place of residence",
    ),

    "state": (
        "state",
        "state/province",
        "state or province",
        "province",
        "region",
        "state of residence",
        "current state",
        "present state",
        "residential state",
    ),

    "country": (
        "country",
        "country/region",
        "country or region",
        "country of residence",
        "current country",
        "present country",
        "residing country",
        "country of citizenship",
        "citizenship country",
        "country of domicile",
        "home country",
        "nationality country",
    ),

    "postal_code": (
        "postal code",
        "postal-code",
        "zip code",
        "zip-code",
        "zipcode",
        "zip",
        "pin code",
        "pin-code",
        "pincode",
        "pin",
        "postcode",
        "post code",
        "postal",
        "zip/postal code",
    ),

    # ============================================================
    # SOCIAL / ONLINE PROFILES
    # ============================================================

    "linkedin": (
        "linkedin",
        "linkedin profile",
        "linkedin url",
        "linkedin profile url",
        "linkedin link",
        "linkedin address",
        "linkedin profile link",
        "linkedin username",
        "linkedin handle",
        "professional profile",
        "professional networking profile",
    ),

    "github": (
        "github",
        "github profile",
        "github url",
        "github profile url",
        "github link",
        "github address",
        "github profile link",
        "github username",
        "github handle",
        "github account",
        "code repository profile",
    ),

    "portfolio": (
        "portfolio",
        "portfolio website",
        "portfolio url",
        "portfolio link",
        "portfolio address",
        "personal website",
        "personal site",
        "personal webpage",
        "personal web site",
        "developer portfolio",
        "professional portfolio",
        "online portfolio",
        "personal url",
    ),

    # ============================================================
    # LANGUAGE
    # ============================================================

    "language": (
        "language",
        "select language",
        "preferred language",
        "primary language",
        "spoken language",
        "communication language",
        "application language",
        "form language",
        "preferred spoken language",
        "language preference",
        "language proficiency",
        "native language",
    ),

    # ============================================================
    # EXPERIENCE
    # ============================================================

    "experience_years": (
        "years of experience",
        "years experience",
        "experience in years",
        "total experience",
        "total years experience",
        "total years of experience",
        "overall experience",
        "overall years of experience",
        "professional experience",
        "professional experience in years",
        "relevant experience",
        "relevant experience in years",
        "work experience",
        "work experience in years",
        "industry experience",
        "industry experience in years",
        "years in the industry",
        "number of years of experience",
        "how many years of experience",
        "how many years experience",
        "experience duration",
        # Domain-qualified phrasings. "How many years of Software
        # Development experience do you currently have?" does not
        # contain the bare phrase "years of experience", so it used to
        # miss every alias and always cost an LLM round-trip.
        "software development experience",
        "software development",
        "development experience",
        "industry experience you have",
        "professional experience you have",
        "work experience you have",
        "total professional experience",
    ),

    # ============================================================
    # CURRENT EMPLOYMENT
    # ============================================================

    "current_company": (
        "current company",
        "current employer",
        "present company",
        "present employer",
        "current organization",
        "current organisation",
        "present organization",
        "present organisation",
        "employer",
        "organization",
        "organisation",
        "company currently working for",
        "current workplace",
    ),

    "current_job_title": (
        "current job title",
        "current designation",
        "current role",
        "present job title",
        "present designation",
        "present role",
        "job title",
        "designation",
        "professional title",
        "current position",
        "present position",
    ),

    # ============================================================
    # SALARY / COMPENSATION
    # ============================================================

    "current_ctc": (
        "current ctc",
        "current salary",
        "current compensation",
        "current annual salary",
        "current annual compensation",
        "current annual ctc",
        "current package",
        "current annual package",
        "current pay",
        "current remuneration",
        "present salary",
        "present ctc",
        "present compensation",
        "current gross salary",
        "current fixed salary",
        "current total compensation",
        "current total pay",
    ),

    "expected_ctc": (
        "expected ctc",
        "expected salary",
        "expected compensation",
        "salary expectation",
        "expected salary package",
        "expected annual salary",
        "expected annual compensation",
        "desired salary",
        "desired compensation",
        "desired ctc",
        "expected package",
        "expected annual package",
        "salary requirement",
        "compensation expectation",
        "expected pay",
        "salary expectations",
        "desired annual salary",
    ),

    "salary_currency": (
        "salary currency",
        "currency",
        "compensation currency",
        "currency of salary",
        "salary denomination",
    ),

    # ============================================================
    # NOTICE / AVAILABILITY
    # ============================================================

    "notice_period_days": (
        "notice period",
        "notice period in days",
        "days of notice",
        "notice duration",
        "notice period duration",
        "number of days notice",
        "notice required",
        "notice requirement",
        "joining notice",
        "employment notice period",
        "current notice period",
        "notice period length",
        "how many days notice",
        "np in days",
    ),
    "serving_notice_period": (
        "are you currently serving your notice period",
        "are you serving your notice period",
        "currently serving notice period",
        "currently serving your notice",
        "serving notice period",
        "serving your notice period",
        "on notice period",
        "currently on notice",
        "are you on notice",
        "is your notice period active",
        "notice period currently active",
    ),
    "availability": (
        "available to start",
        "when can you start",
        "start date",
        "joining date",
        "date available",
        "availability",
        "availability date",
        "earliest start date",
        "earliest joining date",
        "when are you available",
        "when can you join",
        "joining availability",
        "available for joining",
        "availability to join",
        "notice completion date",
    ),

    # ============================================================
    # EDUCATION
    # ============================================================

    "degree": (
        "degree",
        "degree name",
        "qualification",
        "educational qualification",
        "highest qualification",
        "highest educational qualification",
        "academic qualification",
        "qualification type",
        "education level",
        "level of education",
        # Phase 4 items 24/25: bare "program"/"programme"/"course"
        # removed — "What program did you use for tracking?" was
        # answered with the degree. Keep the anchored "course name".
        "course name",
        "academic degree",
    ),

    "university": (
        "university",
        "university name",
        "college",
        "college name",
        "institution",
        "institution name",
        "educational institution",
        # Phase 4 item 24: bare "school" removed ("High school
        # location?" was answered with the university). Keep the
        # anchored "school name".
        "school name",
        "college/university",
        "university/college",
        "alma mater",
        "institute",
        "institute name",
        "academic institution",
    ),

    "major": (
        "major",
        "field of study",
        "field of specialization",
        "specialization",
        "specialisation",
        "discipline",
        "area of study",
        "course specialization",
        "program specialization",
        "programme specialization",
        "subject",
        "academic discipline",
        "concentration",
    ),

    "graduation_year": (
        "graduation year",
        "graduating year",
        "expected graduation",
        "expected graduation year",
        "graduation date",
        "expected graduation date",
        "completion year",
        "expected completion year",
        "degree completion date",
        "degree completion year",
        "year of graduation",
        "year graduating",
        "anticipated graduation",
        "anticipated graduation date",
    ),

    "cgpa": (
        "cgpa",
        "cgpa score",
        "cumulative gpa",
        "cumulative grade point average",
        "grade point average",
        "gpa",
        "academic score",
        "academic percentage",
        "overall gpa",
        "overall cgpa",
    ),
    "degree_completed": (
        "degree completed",
        "have you completed your degree",
        "have you completed your bachelor's degree",
        "have you completed your bachelor degree",
        "bachelor's degree completed",
        "bachelors degree completed",
        "degree completion",
        "have you graduated",
        "graduated",
        "did you graduate",
    ),
    # ============================================================
    # WORK AUTHORIZATION / VISA
    # ============================================================

    "work_authorization": (
        "legally authorized",
        "legally authorised",
        "authorized to work",
        "authorised to work",
        "work authorization",
        "work authorisation",
        "legal authorization to work",
        "legal authorisation to work",
        "employment authorization",
        "employment authorisation",
        "right to work",
        "right to work in",
        "eligible to work",
        "eligible for employment",
        "work eligibility",
        "employment eligibility",
        "authorized for employment",
        "authorised for employment",
        "permission to work",
        "legal right to work",
    ),

    "sponsorship_required": (
        "sponsorship",
        "visa sponsorship",
        "visa sponsor",
        "require sponsorship",
        "requires sponsorship",
        "need sponsorship",
        "need visa sponsorship",
        "require visa sponsorship",
        "requires visa sponsorship",
        "employer sponsorship",
        "employment sponsorship",
        "work visa sponsorship",
        "work permit sponsorship",
        "future sponsorship",
        "will you require sponsorship",
        "do you require sponsorship",
        "do you need sponsorship",
        "will you need sponsorship",
        "require an employment visa",
        "require a work visa",
    ),

    "citizenship": (
        "citizenship",
        "citizenship status",
        "nationality",
        "nationality status",
        "country of citizenship",
        "citizen of",
        "nationality country",
    ),

    # ============================================================
    # RELOCATION / WORK MODE
    # ============================================================

    "willing_to_relocate": (
        "willing to relocate",
        "willingness to relocate",
        "relocate",
        "relocation",
        "open to relocation",
        "available for relocation",
        "willing to move",
        "open to moving",
        "relocation preference",
        "relocation flexibility",
        "can you relocate",
        "would you relocate",
        "are you willing to relocate",
        "willing to relocate to",
    ),

    "remote_work": (
        "remote work",
        "work remotely",
        "remote position",
        "remote role",
        "work from home",
        "working remotely",
        "remote opportunity",
        "remote job",
        "remote employment",
        # Phase 4 item 24: hybrid entries removed — a hybrid question
        # answered with the remote-work preference is a wrong answer.
        # Hybrid questions fall through to HITL/knowledge.
        "onsite preference",
        "on-site preference",
        "work arrangement",
        "work model",
        "preferred work mode",
        "work location preference",
    ),

    # ============================================================
    # TRAVEL / WORK SCHEDULE
    # ============================================================

    "willing_to_travel": (
        "willing to travel",
        "travel",
        "travel requirement",
        "open to travel",
        "available to travel",
        "can you travel",
        "travel frequently",
        "frequent travel",
        "business travel",
        "travel percentage",
        "travel expectations",
    ),

    "shift_preference": (
        "shift",
        "shift preference",
        "work shift",
        "preferred shift",
        "night shift",
        "rotational shift",
        "rotational shifts",
        "shift flexibility",
        "comfortable with shifts",
        "comfortable working nights",
        "work schedule",
        "working hours",
        "preferred working hours",
    ),

    # ============================================================
    # SKILLS / TECHNOLOGY
    # ============================================================

    "primary_skill": (
        "primary skill",
        "primary skills",
        "main skill",
        "main skills",
        "key skill",
        "key skills",
        "core skill",
        "core skills",
        "technical skill",
        "technical skills",
        "top skill",
        "strongest skill",
        "area of expertise",
        "technical expertise",
        "expertise",
    ),

    "skills": (
        "skills",
        "skill set",
        "skillset",
        "technical skills",
        "technical skillset",
        "technologies",
        "technology skills",
        "technical expertise",
        "areas of expertise",
        "programming skills",
        "software skills",
        "tools",
        "technologies known",
        "skills known",
    ),

    # ============================================================
    # REFERENCES / PERSONAL
    # ============================================================

    "reference_name": (
        "reference name",
        "referee name",
        "professional reference",
        "reference person",
        "reference contact",
    ),

    "reference_email": (
        "reference email",
        "referee email",
        "reference email address",
        "professional reference email",
    ),

    "reference_phone": (
        "reference phone",
        "referee phone",
        "reference phone number",
        "professional reference phone",
    ),

    # ============================================================
    # RESUME / DOCUMENTS
    # ============================================================

    "resume_path": (
        "resume",
        "resume/cv",
        "cv",
        "curriculum vitae",
        "upload resume",
        "upload cv",
        "attach resume",
        "attach cv",
        "resume document",
        "cv document",
        "resume file",
        "cv file",
    ),

    "cover_letter": (
        "cover letter",
        "coverletter",
        "motivation letter",
        "letter of motivation",
        "application letter",
        "personal statement",
        "statement of interest",
    ),

    # ============================================================
    # APPLICATION / ROLE PREFERENCES
    # ============================================================

    "role_type": (
        "employment type",
        "job type",
        "position type",
        "role type",
        "work type",
        "employment category",
        "job category",
        "engagement type",
    ),

    "internship_type": (
        "internship type",
        "internship preference",
        "internship duration",
        "internship availability",
        "internship category",
    ),

    "reason_for_applying": (
        "why are you applying",
        "why do you want this role",
        "why this role",
        "why do you want to work here",
        "why join us",
        "why this company",
        "reason for applying",
        "motivation for applying",
        "motivation",
        "interest in this role",
    ),

    "referral_source": (
        "how did you hear about us",
        "how did you hear about this role",
        "how did you hear about this job",
        "how did you hear about this position",
        "source",
        "referral source",
        "where did you hear about us",
        "where did you find this job",
        "how did you find this opportunity",
        "application source",
    ),

    # ============================================================
    # DEMOGRAPHIC / OPTIONAL
    # ============================================================

    "gender": (
        "gender",
        "sex",
        "gender identity",
        "sex identity",
    ),

    "date_of_birth": (
        "date of birth",
        "dob",
        "birth date",
        "birthday",
        "birthdate",
    ),

    "pronouns": (
        "pronouns",
        "preferred pronouns",
        "gender pronouns",
    ),

    # ============================================================
    # OTHER COMMON APPLICATION QUESTIONS
    # ============================================================

    "years_with_skill": (
        "years using",
        "years of experience with",
        "experience with",
        "years working with",
        "years in",
        "experience in",
    ),

    "management_experience": (
        "management experience",
        "people management",
        "team management",
        "managerial experience",
        "leadership experience",
        "team lead experience",
    ),

    "notice_period": (
        "notice period",
        "notice duration",
        "notice length",
        "how soon can you join",
        "when can you join",
    ),

    "availability_date": (
        "available date",
        "availability date",
        "earliest available date",
        "start availability",
        "joining availability",
    ),

    "phone_country_code": (
        "phone country code",
        "country code",
        "phone country",
        "mobile country code",
        "mobile phone country code",
        "telephone country code",
        "telephone code",
        "country calling code",
        "calling code",
        "international dialing code",
        "international dialling code",
        "dialing code",
        "dialling code",
        "isd code",
        "isd",
        "isd country code",
        "international code",
    ),
}


def normalize(value: object) -> str:
    from .normalizer import normalize as _normalize

    return _normalize(value)


def _matches(
    text: str,
    alias: str,
) -> bool:

    return _alias_pattern(alias).search(text) is not None


# Phase 5: EEO concepts eligible for decline-to-answer, and the
# option-label pattern that counts as a decline choice. Optional
# fields only; demographic answers are never inferred.
_EEO_CONCEPTS = (
    "gender",
    "sex",
    "race",
    "ethnicity",
    "ethnic",
    "veteran",
    "disability",
    "disabled",
    "sexual orientation",
    "religion",
    "pronoun",
)

_DECLINE_OPTION_RE = re.compile(
    r"decline|prefer\s+not|do\s+not\s+wish|do\s+not\s+want\s+to\s+answer"
    r"|choose\s+not|i\s+decline",
    re.IGNORECASE,
)


def _db_fact_value(key: str) -> str | None:
    """Canonical DB-first lookup. Returns None when unavailable/unresolved.

    Never raises: resolver must fail open to the next source during
    migrations, tests without DB, or legacy call sites.
    """
    try:
        from apps.profile.aliases import canonicalize as _canon
        from apps.profile.services import get_fact as _get_fact
    except Exception:
        return None
    try:
        fact = _get_fact("default", _canon(key))
        if fact is None or fact.status != "active":
            return None
        val = fact.python_value()
        if val is None or isinstance(val, (dict, list, tuple)):
            return None
        text = str(val).strip()
        return text or None
    except Exception:
        return None


def _profile_value(
    key: str,
    profile: dict[str, Any],
) -> str | None:
    # Database-first single source of truth. Canonical DB wins over the
    # legacy profile dict. When the DB layer is reachable, a missing fact
    # stays unresolved (no stale-file fallback). Set
    # JOBAGENT_PROFILE_LEGACY_FALLBACK=1 only for rollback diagnosis.
    import os as _os

    _db_reachable = True
    try:
        from apps.profile.models import ApplicantFact as _AF

        _AF.objects.exists()
    except Exception:
        _db_reachable = False
    db_val = _db_fact_value(key)
    if db_val is not None:
        return db_val
    if _db_reachable and _os.environ.get("JOBAGENT_PROFILE_LEGACY_FALLBACK") != "1":
        return None
    if not isinstance(profile, dict):
        return None

    value = profile.get(key)

    if value is None:
        defaults = profile.get(
            "default_answers",
            {},
        )

        if isinstance(
            defaults,
            dict,
        ):
            value = defaults.get(key)

    if value is None:
        return None

    # Handle nested structures safely.
    if isinstance(
        value,
        (dict, list, tuple),
    ):
        return None

    result = str(
        value
    ).strip()

    return result or None


def _yes_no(
    value: str | None,
) -> str | None:
    """Map configured booleans to yes/no answers.

    Profile booleans surface as "True"/"False" strings. LinkedIn
    yes/no controls (radios/selects/checkboxes/text) expect literal
    yes/no — answering "False" would fail option matching and push a
    perfectly answerable question into the unknown bucket.

    Phase 4 item 27: accept the full boolean vocabulary (yes/no,
    y/n, true/false, 1/0, agree/disagree). Callers invoke this only
    for boolean-concept fields (authorization, sponsorship, ...), so
    numeric notice-period/salary answers never reach it.
    """
    if value is None:
        return None
    normed = normalize(value)
    # Phase 4 item 27: boolean vocabulary WITHOUT bare numerics.
    # "1"/"0" are legitimate numeric answers (experience years,
    # notice-period days) and must pass through untouched — mapping
    # them turned notice "0" into "no" and experience "1" into "yes".
    if normed in {"true", "yes", "y", "agree", "i agree", "checked", "on"}:
        return "yes"
    if normed in {"false", "no", "n", "disagree", "unchecked", "off"}:
        return "no"
    return None


def _canonical(
    value: str,
) -> str:
    from .normalizer import canonicalize

    return canonicalize(value)


def _default_answer(
    field: FormField,
    profile: dict[str, Any],
) -> str | None:

    defaults = profile.get(
        "default_answers",
        {},
    )

    if not isinstance(
        defaults,
        dict,
    ):
        return None

    text = normalize(
        f"{field.question} {field.context}"
    )

    canonical = _canonical(
        text
    )

    value = defaults.get(
        canonical
    )

    if value is not None:
        result = str(
            value
        ).strip()

        if result:
            return result

    for key, candidate in defaults.items():

        if not isinstance(
            key,
            str,
        ):
            continue

        if (
            _canonical(key)
            == canonical
        ):
            result = str(
                candidate
            ).strip()

            if result:
                return result

    return None


def deterministic_answer(
    field: FormField,
    profile: dict[str, Any],
    timing_ctx: TimingContext | None = None,
) -> str | None:
    """
    Resolve only from trusted deterministic profile data.

    Never invent an answer.
    """

    ctx = timing_ctx or create_timing_context()
    stage = ctx.stage("resolver.deterministic") if ctx is not None else None
    if stage is None:
        return _deterministic_inner(field, profile)
    with stage:
        result = _deterministic_inner(field, profile)
        ctx.count(
            "resolver.deterministic_hit" if result else "resolver.deterministic_miss"
        )
        return result


def _normalize_phone_country_code(value: str | None) -> str | None:
    """Normalize phone country code: strip '+' and return digits only.

    Ensures exact matching: +91 -> 91, +591 -> 591.
    Never matches +591 when looking for +91.
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    # Strip leading '+' if present
    if s.startswith("+"):
        s = s[1:]
    # Keep only digit characters
    digits = "".join(ch for ch in s if ch.isdigit())
    return digits or None

def _normalize_phone_number(
    value: str | None,
    country_code: str | None = None,
) -> str | None:
    if value is None:
        return None

    digits = "".join(
        ch
        for ch in str(value)
        if ch.isdigit()
    )

    if not digits:
        return None

    code_digits = "".join(
        ch
        for ch in str(country_code or "")
        if ch.isdigit()
    )

    if (
        code_digits
        and digits.startswith(code_digits)
        and len(digits) > len(code_digits)
    ):
        digits = digits[len(code_digits):]

    # Your configured profile is an Indian number.
    if code_digits == "91":
        if len(digits) != 10:
            return None

    return digits

def _deterministic_inner(
    field: FormField,
    profile: dict[str, Any],
) -> str | None:

    text = normalize(
        f"{field.question} {field.context}"
    )

    # Container-text bleed guard: the scanner occasionally surfaces a
    # descriptive blob (e.g. job-description prose picked up as a
    # question). Real application questions are short and (almost
    # always) interrogative. Refusing to alias-match blobs prevents
    # incidental word hits ("GPA" -> cgpa) from becoming answers.
    # Curated knowledge answers are unaffected (separate lookup).
    if (
        len(field.question or "") > 150
        and "?" not in f"{field.question} {field.context}"
    ):
        return None

    # Identity guard: this profile has no middle name (full name is
    # first + last only). Any question about a middle name/initial must
    # stay unresolved — never the full name, never an LLM invention.
    # Must run BEFORE first/last/full alias matching: "middle name"
    # contains the word "name" and would otherwise hit the FULL NAME
    # branch below and return "Naman Sharma" for a middle-name field.
    if re.search(r"\bmiddle\b", text):
        return None

    first = _profile_value(
        "first_name",
        profile,
    )

    last = _profile_value(
        "last_name",
        profile,
    )

    # ================================================================
    # FILE / RESUME
    # ================================================================

    if field.kind == FieldKind.FILE:

        resume = _profile_value(
            "resume_path",
            profile,
        )

        if resume:
            return resume

        return None

    # ================================================================
    # PHONE COUNTRY CODE
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "phone_country_code",
            (),
        )
    ):

        raw = _profile_value(
            "phone_country_code",
            profile,
        )
        normalized = _normalize_phone_country_code(raw)
        if normalized:
            return normalized
        # Fall through if profile has no usable country code

    # ================================================================
    # EMAIL
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "email",
            (),
        )
    ):

        return _profile_value(
            "email",
            profile,
        )

    # ================================================================
    # PHONE
    # ================================================================

    if field.kind == FieldKind.PHONE:
        return _normalize_phone_number(
            _profile_value("phone", profile),
        )
    
    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "phone",
            (),
        )
    ):

        return _profile_value(
            "phone",
            profile,
        )

    # ================================================================
    # FIRST NAME
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "first_name",
            (),
        )
    ):

        return first

    # ================================================================
    # LAST NAME
    # ================================================================

    # Guard: "Name (first and surname)" style questions contain the
    # alias word but ask for the full name, not the surname alone.
    wants_full = any(
        marker in text
        for marker in (
            "first and surname",
            "first & surname",
            "first / surname",
            "full name",
            "complete name",
        )
    )

    if not wants_full and any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "last_name",
            (),
        )
    ):

        return last

    # ================================================================
    # FULL NAME
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "name",
            (),
        )
    ):

        full = _profile_value(
            "name",
            profile,
        )

        if full:
            return full

        combined = " ".join(
            part
            for part in (
                first,
                last,
            )
            if part
        )

        return combined or None
    
    
    # ================================================================
    # EDUCATION / HIGHEST QUALIFICATION
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in (
            "highest qualification",
            "highest degree",
            "highest education",
            "qualification",
            "degree",
        )
    ):
        education = profile.get(
            "education",
            ""
        )

        # Your profile currently stores:
        #
        # "education": "B.Tech in Computer Science and Engineering"
        #
        # so education can be either a string or a dict.

        if isinstance(
            education,
            dict,
        ):
            degree = str(
                education.get(
                    "degree",
                    "",
                )
            ).strip()

            if not degree:
                degree = str(
                    education.get(
                        "qualification",
                        "",
                    )
                ).strip()
        else:
            degree = str(
                education or ""
            ).strip()

        if not degree:
            degree = str(
                _profile_value(
                    "degree",
                    profile,
                )
                or ""
            ).strip()

        degree_normalized = normalize(
            degree
        )

        print(
            "[resolver] education qualification:"
            f" raw={degree!r}"
            f" normalized={degree_normalized!r}"
        )

        if (
            "b.tech" in degree_normalized
            or "btech" in degree_normalized
            or "bachelor of technology"
            in degree_normalized
        ):
            return "btech"

        if (
            "m.tech" in degree_normalized
            or "mtech" in degree_normalized
            or "master of technology"
            in degree_normalized
        ):
            return "mtech"

        if (
            "b.e." in degree_normalized
            or degree_normalized == "be"
            or "bachelor of engineering"
            in degree_normalized
        ):
            return "be"

        if (
            "m.e." in degree_normalized
            or degree_normalized == "me"
            or "master of engineering"
            in degree_normalized
        ):
            return "me"

    # ================================================================
    # LINKEDIN
    # ================================================================

    if any(
        _matches(text, alias)
        for alias in ALIASES.get(
            "linkedin",
            (),
        )
    ):
        return _profile_value(
            "linkedin",
            profile,
        )


    # ================================================================
    # GITHUB
    # ================================================================

    if any(
        _matches(text, alias)
        for alias in ALIASES.get(
            "github",
            (),
        )
    ):
        return _profile_value(
            "github",
            profile,
        )  
    # ================================================================
    # USER PREFERENCES
    # ================================================================

    preferences = profile.get(
        "application_preferences",
        {},
    )

    if not isinstance(
        preferences,
        dict,
    ):
        preferences = {}

    if (
        "confirm" in text
        and "information" in text
        and (
            "accurate" in text
            or "correct" in text
            or "truthful" in text
        )
    ):

        value = preferences.get(
            "confirm_information_accuracy"
        )

        if value is not None:
            return (
                "yes"
                if bool(value)
                else "no"
            )

    if (
        (
            "marketing" in text
            or "communications" in text
        )
        and (
            "receive" in text
            or "contact" in text
            or "communication" in text
        )
    ):

        value = preferences.get(
            "marketing_communications"
        )

        if value is not None:
            return (
                "yes"
                if bool(value)
                else "no"
            )

    # ================================================================
    # NOTICE PERIOD / AVAILABILITY
    #
    # ALIASES already defines notice_period_days, serving_notice_period,
    # notice_period and availability_date, but nothing read them, so
    # these high-frequency questions ("how soon can you join", "are you
    # serving notice") always fell through to the LLM. They are all
    # determinable from the stored profile.
    # ================================================================

    _notice_days = _profile_value("notice_period_days", profile)

    if any(
        _matches(text, alias)
        for alias in ALIASES.get("serving_notice_period", ())
    ):
        # Yes/no question: a bare "0" is not a valid answer and used to
        # be rejected downstream, costing a full LLM round-trip.
        _serving = _profile_value("serving_notice_period", profile)
        if _serving:
            return str(_serving)
        try:
            return "Yes" if int(float(_notice_days or 0)) > 0 else "No"
        except (TypeError, ValueError):
            pass

    if any(
        _matches(text, alias)
        for alias in (
            ALIASES.get("notice_period_days", ())
            + ALIASES.get("notice_period", ())
        )
    ):
        if _notice_days is not None:
            # Joining-time / "how soon can you join (in days)" questions
            # want the number, not the yes/no answer.
            return str(_notice_days)

    if any(
        _matches(text, alias)
        for alias in ALIASES.get("availability_date", ())
    ):
        _avail = profile.get("availability", {})
        if isinstance(_avail, dict):
            _start = _avail.get("earliest_start")
            if _start:
                return str(_start)

    # ================================================================
    # SKILL-SPECIFIC EXPERIENCE YEARS
    # ================================================================
    # Matches questions like:
    # "How many years of experience do you have with Python?"
    # "Years of work experience with React?"
    # "How many years of Python experience?"
    #
    # Narrative TEXTAREA questions ("Describe your experience with
    # AWS") must NOT match here: injecting a bare number as a
    # description is fabricated content, not a resolved answer.

    skill_exp = profile.get("skill_experience_years", {})
    if isinstance(skill_exp, dict) and skill_exp:
        # Check if question asks about years of experience with a specific skill
        # (uses the module-level `re`; no local import here — a local
        # `import re` would shadow the module binding for the whole
        # function and break the middle-name guard above.)
        # Pattern: "years.*experience.*with <skill>" or "experience.*with <skill>" or "<skill>.*experience"
        quantity_shaped = any(
            term in text
            for term in ("year", "how many", "number of", "how much")
        )
        unknown_tech = _unrecorded_technologies(text, skill_exp)
        if unknown_tech and quantity_shaped:
            # "Years with .NET in Azure": answering with another skill's
            # years or the overall total would claim experience the
            # profile does not record. Leave it for the plan gate/HITL.
            print(f"[resolver] years asked for unrecorded skill(s) {unknown_tech}; not answering")
            return None
        for skill, years in skill_exp.items():
            if not skill or not years:
                continue
            skill_lower = skill.lower()
            # Phase 4 item 26: word-boundary match, not substring.
            # `skill in text` matched skill "go" inside "going" and
            # "r" inside every word containing r.
            if not _alias_pattern(skill_lower).search(text):
                continue
            if field.kind == FieldKind.TEXTAREA and not quantity_shaped:
                continue
            # Additional check: question should be about years/experience
            # (dedented to loop level — this return was previously
            # stranded after `continue` as dead code, so skill-specific
            # years never resolved and fell through to generic/wrong
            # answers).
            if any(term in text for term in ("year", "experience", "exp")):
                print(f"[resolver] skill experience match: {skill} -> {years} years")
                return _whole_years(years, text, field)

    # ================================================================
    # TOTAL YEARS OF EXPERIENCE
    #
    # Placed AFTER the skill-specific block on purpose: "How many years
    # of experience do you have with Python?" must use the per-skill
    # value (Python -> 2), not the generic total.
    #
    # The experience_years alias group was defined but never read, so
    # "How many years of Software Development experience do you
    # currently have?" — near-universal on LinkedIn Easy Apply — always
    # hit the LLM fallback.
    # ================================================================

    if any(
        _matches(text, alias)
        for alias in ALIASES.get("experience_years", ())
    ):
        _years = _profile_value("experience_years", profile)
        if _years is not None:
            if _unrecorded_technologies(text, profile.get("skill_experience_years") or {}):
                return None
            return _whole_years(_years, text, field)

    # ================================================================
    # WORK AUTHORIZATION (explicit yes/no from configured booleans)
    #
    # The profile stores this as `work_authorized` (bool), while the
    # alias table is keyed `work_authorization` — without this block
    # every authorization question falls through to the LLM fallback
    # despite the answer being configured.
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "work_authorization",
            (),
        )
    ):

        for key in (
            "work_authorized",
            "work_authorization",
            "authorized_to_work",
        ):
            authorized = _profile_value(
                key,
                profile,
            )

            if authorized is None:
                continue

            mapped = _yes_no(authorized)

            return mapped if mapped is not None else authorized

    # ================================================================
    # SPONSORSHIP (explicit yes/no from configured booleans)
    #
    # Falls back to application_preferences.requires_sponsorship.
    # ================================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES.get(
            "sponsorship_required",
            (),
        )
    ):

        sponsorship = _profile_value(
            "sponsorship_required",
            profile,
        )

        if sponsorship is None:
            preferences = profile.get(
                "application_preferences",
                {},
            )
            if isinstance(preferences, dict):
                nested = preferences.get("requires_sponsorship")
                if nested is not None:
                    sponsorship = str(nested).strip() or None

        if sponsorship is not None:
            mapped = _yes_no(sponsorship)

            return mapped if mapped is not None else sponsorship

    # ================================================================
    # EEO / DEMOGRAPHIC DECLINE-TO-ANSWER (Phase 5)
    #
    # Optional demographic fields follow the applicant's configured
    # preference: when ``application_preferences.
    # decline_demographic_questions`` is true and the control offers a
    # decline-style option, answer with that option's label. Never
    # infer demographic answers; when the preference is off (or no
    # decline option exists) leave the field unanswered. Required
    # demographic fields without a valid answer stay unresolved and
    # block readiness downstream.
    # ================================================================

    if not field.required:
        try:
            _prefs = profile.get("application_preferences", {})
            _decline = bool(
                _prefs.get("decline_demographic_questions", False))
        except Exception:
            _decline = False
        if _decline and any(
            concept in text
            for concept in _EEO_CONCEPTS
        ):
            for _opt in (field.options or []):
                _label = str(
                    getattr(_opt, "label", "") or "") or str(
                    getattr(_opt, "value", "") or "")
                if _label and _DECLINE_OPTION_RE.search(_label):
                    return _label

    # ================================================================
    # CONSENT / ATTESTATION POLICIES (Phase 5)
    #
    # Legal declarations are answered ONLY from explicit per-question
    # entries in ``profile["consent_policies"]`` keyed by the field's
    # canonical question. Anything without an approved policy stays
    # unresolved (never guessed, never LLM-filled).
    # ================================================================

    try:
        _policies = profile.get("consent_policies", {})
    except Exception:
        _policies = None
    if isinstance(_policies, dict) and _policies:
        _policy_answer = _policies.get(field.canonical or "")
        if isinstance(_policy_answer, str) and _policy_answer.strip():
            return _policy_answer.strip()
        if isinstance(_policy_answer, bool):
            return "yes" if _policy_answer else "no"

    # ================================================================
    # REFERRAL SOURCE FALLBACK (Phase 5)
    #
    # "How did you hear about this job?" maps to the applicant's
    # stated source preference (application_preferences.job_source).
    # The answer still passes option validation downstream — if the
    # form does not offer that source, it is rejected to unresolved
    # rather than forced. Never invents a per-application claim.
    # ================================================================

    if any(
        _matches(text, alias)
        for alias in ALIASES.get("referral_source", ())
    ):
        _explicit_source = _profile_value("referral_source", profile)
        if _explicit_source:
            return _explicit_source
        try:
            _prefs2 = profile.get("application_preferences", {})
            _job_source = (_prefs2.get("job_source", "") or "").strip()
        except Exception:
            _job_source = ""
        if _job_source:
            return _job_source

    # ================================================================
    # GENERIC PROFILE ALIASES
    # ================================================================

    explicit = {
        "phone_country_code",
        "email",
        "phone",
        "first_name",
        "last_name",
        "name",
        "resume_path",
        "language",  # too broad, matches "Language" in "Programming Language"
    }

    for key, aliases in ALIASES.items():

        if key in explicit:
            continue

        if any(
            _matches(
                text,
                alias,
            )
            for alias in aliases
        ):

            value = _profile_value(
                key,
                profile,
            )

            if value is not None:
                # Configured booleans ("True"/"False") are yes/no
                # answers, never literal option text.
                mapped = _yes_no(value)

                if mapped is not None:
                    return mapped

                return value

    # ================================================================
    # DEFAULT ANSWERS
    # ================================================================

    return _default_answer(
        field,
        profile,
    )



GENERATIVE_QUESTION_PATTERNS = (
    "why do you want",
    "why are you interested",
    "why this role",
    "why this company",
    "why work with us",
    "why join us",
    "why should we hire you",
    "why should we select you",
    "why are you a good fit",
    "why are you the right fit",
    "tell me about yourself",
    "tell us about yourself",
    "introduce yourself",
    "what motivates you",
    "what is your motivation",
    "what are your strengths",
    "what are your weaknesses",
    "where do you see yourself",
    "career goals",
    "career objective",
    "what can you contribute",
    "what would you contribute",
    "describe your experience",
    "describe your project",
    "describe a project",
    "describe a challenging project",
    "relevant experience",
    "relevant project",
    "additional information",
    "anything else",
    "cover letter",
    "motivation letter",
    "personal statement",
    "statement of interest",
    "letter of motivation",
)


def is_generative_question(
    field: FormField,
) -> bool:

    if field.kind in {
        FieldKind.FILE,
    }:
        return False

    text = normalize(
        f"{field.question} {field.context}"
    )

    return any(
        pattern in text
        for pattern in GENERATIVE_QUESTION_PATTERNS
    )
    
    
class FormResolver:

    def __init__(
        self,
        profile: dict[str, Any],
        knowledge: KnowledgeStore,
    ) -> None:

        if not isinstance(
            profile,
            dict,
        ):
            print(
                "[resolver] WARNING: invalid profile type: "
                f"{type(profile).__name__}"
            )
            profile = {}

        self.profile = profile
        self.knowledge = knowledge
        self.validator = FormValidator()
        # Per-job resume PDF (tailored or freshly compiled master) set by
        # the application agent; falls back to profile resume_path.
        self.resume_override: str | None = None

    def deterministic(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
    ) -> str | None:

        return deterministic_answer(
            field,
            self.profile,
            timing_ctx,
        )


    def resolve(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
    ) -> Resolution:

        ctx = timing_ctx or create_timing_context()

        # ============================================================
        # 1. FILES
        # ============================================================

        if field.kind == FieldKind.FILE:
            resume_path = None
            override = getattr(self, "resume_override", None)
            if override and Path(override).expanduser().is_file():
                resume_path = override
            if resume_path is None:
                resume_path = _profile_value(
                    "resume_path",
                    self.profile,
                )
            if not resume_path or not Path(resume_path).expanduser().is_file():
                # No static PDF is kept (config/resume.pdf was removed):
                # compile the current master data/resume.tex instead.
                try:
                    from apps.application_intelligence.resume.latex_tailor import compiled_master

                    built, _pages, _msg = compiled_master()
                    if built is not None:
                        resume_path = str(built)
                except Exception:
                    pass

            if resume_path:
                path = Path(
                    resume_path
                ).expanduser()

                if path.is_file():
                    if ctx is not None:
                        ctx.count(
                            "resolver.file_hit"
                        )

                    return Resolution(
                        answer=str(
                            path.resolve()
                        ),
                        source=ResolutionSource.PROFILE,
                        confidence=1.0,
                        reason="valid resume path from profile",
                    )

            if ctx is not None:
                ctx.count(
                    "resolver.file_miss"
                )

            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason="no valid file path available",
            )

        # ============================================================
        # 2. DETERMINISTIC PROFILE FIRST
        # ============================================================

        deterministic = self.deterministic(
            field,
            ctx,
        )

        if deterministic is not None:
            valid, reason = self.validator.validate(
                field,
                deterministic,
            )

            if valid:
                if ctx is not None:
                    ctx.count(
                        "resolver.deterministic_resolve_hit"
                    )

                return Resolution(
                    answer=deterministic,
                    source=ResolutionSource.PROFILE,
                    confidence=1.0,
                    reason="deterministic profile mapping",
                )

            print(
                f"[resolver] deterministic answer rejected "
                f"for {field.question!r}: {reason}"
            )

        # ============================================================
        # 3. QUESTION-AWARE TRUSTED KNOWLEDGE
        # ============================================================

        try:
            if ctx is not None:
                with ctx.stage(
                    "resolver.knowledge_lookup"
                ):
                    candidates = self.knowledge.retrieve(
                        question=field.question,
                        context=field.context,
                        category="",
                        field_kind=(
                            field.kind.value
                            if field.kind
                            else ""
                        ),
                        options=[
                            option.label
                            for option in field.options
                        ],
                        top_k=8,
                    )
            else:
                candidates = self.knowledge.retrieve(
                    question=field.question,
                    context=field.context,
                    category="",
                    field_kind=(
                        field.kind.value
                        if field.kind
                        else ""
                    ),
                    options=[
                        option.label
                        for option in field.options
                    ],
                    top_k=8,
                )
        except Exception as exc:
            print(
                "[resolver] knowledge retrieval failed: "
                f"{type(exc).__name__}: {exc}"
            )
            candidates = []

        # ------------------------------------------------------------
        # Evaluate candidates in retrieval order.
        # Phase 0 item 5: log every candidate + selection with CODEs.
        # Phase 1 item 8: reject weak matches — never fill them.
        # ------------------------------------------------------------

        try:
            from apps.observability.field_trace import format_prefix

            _prefix = format_prefix(field_id=getattr(field, "field_id", ""))
            _trace = True
        except Exception:
            _prefix = ""
            _trace = False

        if _trace:
            _short = []
            for _c in (candidates or [])[:8]:
                _short.append(
                    f"({_c.get('question', '')!r} s={_c.get('score', 0)} "
                    f"{_c.get('retrieval_reason', '')})"
                )
            logger.debug(
                f"{_prefix} RESOLVER_CANDIDATES CODE=RESOLVER_KNOWLEDGE_MATCH "
                f"question={field.question!r} kind={getattr(field.kind, 'value', field.kind)!r} "
                f"required={field.required} candidates=[{', '.join(_short)}]"
            )

        for candidate in candidates:
            answer = candidate.get(
                "answer"
            )

            if answer is None:
                continue

            answer = str(answer).strip()

            if not answer:
                continue

            valid, reason = (
                self.validator.validate(
                    field,
                    answer,
                )
            )

            if not valid:
                print(
                    "[resolver] knowledge candidate rejected: "
                    f"{candidate.get('question', '')!r}: "
                    f"{reason}"
                )
                continue

            score = float(
                candidate.get(
                    "score",
                    0,
                )
            )

            retrieval_reason = str(candidate.get("retrieval_reason", ""))

            # Phase 1 item 8: reject weak knowledge matches.
            # Bare field_kind_match (40) with zero lexical overlap must
            # never become an answer (e.g. Search -> Math answer).
            min_score = (
                MIN_KNOWLEDGE_SCORE_REQUIRED
                if field.required
                or (field.kind in {FieldKind.RADIO, FieldKind.SELECT, FieldKind.COMBOBOX})
                else MIN_KNOWLEDGE_SCORE
            )
            if score < min_score or (
                retrieval_reason == "field_kind_match" and score < 80
            ):
                logger.warning(
                    f"{_prefix if _trace else ''} RESOLVER_WEAK_MATCH "
                    f"CODE=RESOLVER_WEAK_MATCH question={field.question!r} "
                    f"matched={candidate.get('question', '')!r} score={score:.1f} "
                    f"reason={retrieval_reason} required={field.required} "
                    f"action=reject_to_hitl"
                )
                if ctx is not None:
                    try:
                        ctx.count("resolver.weak_match_rejected")
                    except Exception:
                        pass
                continue

            source = str(
                candidate.get(
                    "source",
                    "knowledge",
                )
            ).lower()

            # Exact / high-quality trusted retrieval.
            if score >= 80:
                confidence = 1.0
            elif score >= 60:
                confidence = 0.95
            else:
                # Unreachable given min_score above, but keep a safe
                # default rather than a high-looking 0.75/0.85.
                confidence = 0.5

            # Preserve explicitly trusted stored confidence
            # when it is lower than our retrieval-derived value.
            stored_confidence = candidate.get(
                "confidence"
            )

            if stored_confidence is not None:
                try:
                    confidence = min(
                        confidence,
                        float(stored_confidence),
                    )
                except (
                    TypeError,
                    ValueError,
                ):
                    pass

            if ctx is not None:
                ctx.count(
                    "resolver.knowledge_hit"
                )

            print(
                "[resolver] using knowledge answer: "
                f"question={field.question!r} "
                f"matched={candidate.get('question', '')!r} "
                f"score={score:.1f} "
                f"reason={candidate.get('retrieval_reason', '')}"
            )
            logger.info(
                f"{_prefix if _trace else ''} RESOLVER_SELECTED "
                f"CODE=RESOLVER_KNOWLEDGE_MATCH question={field.question!r} "
                f"matched={candidate.get('question', '')!r} score={score:.1f} "
                f"confidence={confidence:.2f} reason={candidate.get('retrieval_reason', '')}"
            )

            return Resolution(
                answer=answer,
                source=(
                    ResolutionSource.KNOWLEDGE
                    if source != "profile"
                    else ResolutionSource.PROFILE
                ),
                confidence=confidence,
                reason=(
                    "question-aware knowledge match: "
                    f"{candidate.get('retrieval_reason', 'retrieval')}"
                ),
            )

        # ============================================================
        # 4. UNKNOWN → DynamicFormRunner handles Ollama fallback
        # ============================================================

        if is_generative_question(field):
            reason = (
                "open-ended application question; "
                "use Ollama fallback"
            )
        else:
            reason = (
                "no trusted deterministic/knowledge answer; "
                "use Ollama fallback if safe"
            )

        logger.info(
            f"{_prefix if _trace else ''} RESOLVER_NO_MATCH "
            f"CODE=RESOLVER_NO_MATCH question={field.question!r} "
            f"kind={getattr(field.kind, 'value', field.kind)!r} required={field.required} "
            f"action=hitl_or_llm_if_allowed"
        )
        return Resolution(
            answer=None,
            source=ResolutionSource.NONE,
            confidence=0.0,
            reason=reason,
        )

