from __future__ import annotations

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

try:
    from apps.applications.timing import (
        TimingContext,
        create_timing_context,
    )
except Exception:  # pragma: no cover - timing is observability only
    TimingContext = Any  # type: ignore[assignment,misc]
    create_timing_context = lambda **kwargs: None  # type: ignore[assignment]

# Precompiled alias patterns: avoids re.compile via re.search on every
# field x alias comparison in deterministic_answer hot path.
_ALIAS_PATTERNS: dict[str, re.Pattern[str]] = {}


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
        "first",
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
        "last",
        "family",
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
        "location",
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
        "website",
        "website url",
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
        "what is your np",
        "what is your np?",
        "your np",
        "np",
        "notice period",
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
        "program",
        "programme",
        "course",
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
        "school",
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
        "hybrid work",
        "hybrid position",
        "hybrid role",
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
    "current_ctc": (
        "current ctc",
        "current salary",
        "current compensation",
        "current annual compensation",
        "current annual salary",
        "present ctc",
        "present salary",
        "current package",
        "current annual package",
    ),

    "expected_ctc": (
        "expected ctc",
        "expected salary",
        "expected compensation",
        "expected annual compensation",
        "expected annual salary",
        "expected package",
        "desired ctc",
        "desired salary",
        "salary expectation",
    ),
}


def normalize(
    value: object,
) -> str:
    return re.sub(
        r"\s+",
        " ",
        str(value or "")
        .strip()
        .lower(),
    )


def _matches(
    text: str,
    alias: str,
) -> bool:

    return _alias_pattern(alias).search(text) is not None


def _profile_value(
    key: str,
    profile: dict[str, Any],
) -> str | None:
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
    Only exact boolean spellings are mapped; numeric strings such as
    "0" (notice period) or "0.0" (salary) pass through untouched.
    """
    if value is None:
        return None
    normed = normalize(value)
    if normed == "true":
        return "yes"
    if normed == "false":
        return "no"
    return None


def _canonical(
    value: str,
) -> str:

    return re.sub(
        r"[^a-z0-9]+",
        "_",
        normalize(value),
    ).strip("_")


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

        return _profile_value(
            "phone_country_code",
            profile,
        )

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

        return _profile_value(
            "phone",
            profile,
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

    if any(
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
        import re
        # Pattern: "years.*experience.*with <skill>" or "experience.*with <skill>" or "<skill>.*experience"
        quantity_shaped = any(
            term in text
            for term in ("year", "how many", "number of", "how much")
        )
        for skill, years in skill_exp.items():
            if not skill or not years:
                continue
            skill_lower = skill.lower()
            # Match skill name in question context
            if skill_lower in text:
                if field.kind == FieldKind.TEXTAREA and not quantity_shaped:
                    continue
                # Additional check: question should be about years/experience
                if any(term in text for term in ("year", "experience", "exp")):
                    print(f"[resolver] skill experience match: {skill} -> {years} years")
                    return str(years)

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
        #
        # Never let knowledge/Ollama invent file paths.
        # ============================================================

        if field.kind == FieldKind.FILE:

            resume_path = _profile_value(
                "resume_path",
                self.profile,
            )

            if resume_path:
                path = Path(
                    resume_path
                ).expanduser()

                if path.is_file():
                    if ctx is not None:
                        ctx.count("resolver.file_hit")
                    return Resolution(
                        answer=str(
                            path.resolve()
                        ),
                        source=ResolutionSource.PROFILE,
                        confidence=1.0,
                        reason="valid resume path from profile",
                    )

            if ctx is not None:
                ctx.count("resolver.file_miss")
            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason="no valid file path available",
            )

        # ============================================================
        # 1b. DETERMINISTIC FAST PATH (contact kinds)
        #
        # Phone/email have a direct profile mapping. Try them before
        # the knowledge file lookups so the common case skips IO.
        # Knowledge still wins for other kinds (order preserved).
        # ============================================================

        if field.kind in {FieldKind.PHONE, FieldKind.EMAIL}:
            with ctx.stage("resolver.fast_path") if ctx is not None else _null_stage():
                fast = _deterministic_inner(field, self.profile)
            if fast is not None:
                valid, _ = self.validator.validate(field, fast)
                if valid:
                    if ctx is not None:
                        ctx.count("resolver.fast_path_hit")
                    return Resolution(
                        answer=fast,
                        source=ResolutionSource.PROFILE,
                        confidence=1.0,
                        reason="deterministic fast path",
                    )

        # ============================================================
        # 2. TRUSTED KNOWLEDGE
        #
        # First try the exact question.
        # Then try the field canonical name.
        # Then try known aliases.
        #
        # This is especially important for open-ended questions.
        # ============================================================

        known = None

        # ------------------------------------------------------------
        # 2a. Exact question lookup
        # ------------------------------------------------------------

        try:
            if ctx is not None:
                with ctx.stage("resolver.knowledge_lookup"):
                    known = self.knowledge.get_answer(
                        field.question
                    )
            else:
                known = self.knowledge.get_answer(
                    field.question
                )
        except Exception as exc:
            print(
                "[resolver] exact knowledge lookup failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # ------------------------------------------------------------
        # 2b. Canonical aliases
        #
        # The field scanner may produce:
        #
        #   why_are_you_interested_in_this_role
        #
        # while knowledge.json contains:
        #
        #   why_interested_in_role
        # ------------------------------------------------------------

        if known is None:

            knowledge_aliases = {
                # Motivation
                "why_are_you_interested_in_this_role":
                    "why_interested_in_role",

                "why_are_you_interested_in_this_position":
                    "why_interested_in_role",

                "why_do_you_want_this_role":
                    "why_interested_in_role",

                "why_do_you_want_this_position":
                    "why_interested_in_role",

                "what_interests_you_about_this_role":
                    "why_interested_in_role",

                "what_interests_you_about_this_position":
                    "why_interested_in_role",

                # Company motivation
                "why_do_you_want_to_work_with_us":
                    "why_company",

                "why_do_you_want_to_work_here":
                    "why_company",

                "why_this_company":
                    "why_company",

                "why_do_you_want_to_join_us":
                    "why_company",

                # Fit
                "why_are_you_a_good_fit":
                    "why_good_fit",

                "why_are_you_good_fit":
                    "why_good_fit",

                "why_should_we_hire_you":
                    "why_hire_you",

                "why_should_we_choose_you":
                    "why_hire_you",

                # Experience
                "describe_your_relevant_experience":
                    "relevant_experience",

                "tell_us_about_your_relevant_experience":
                    "relevant_experience",

                "relevant_experience":
                    "relevant_experience",

                # Projects
                "describe_a_relevant_project":
                    "relevant_project",

                "describe_your_relevant_project":
                    "relevant_project",

                "describe_a_challenging_project_you_worked_on":
                    "challenging_project",

                "tell_us_about_a_challenging_project":
                    "challenging_project",

                # Contribution
                "what_can_you_contribute_to_our_team":
                    "contribution",

                "what_would_you_contribute_to_our_team":
                    "contribution",

                # Career
                "what_are_your_career_goals":
                    "career_goals",

                "where_do_you_see_yourself_in_five_years":
                    "five_year_goals",

                "where_do_you_see_yourself_in_5_years":
                    "five_year_goals",

                # General
                "tell_me_about_yourself":
                    "tell_me_about_yourself",

                "tell_us_about_yourself":
                    "tell_me_about_yourself",

                "what_are_your_strengths":
                    "strengths",

                "what_are_your_weaknesses":
                    "weaknesses",

                "what_motivates_you":
                    "motivation",

                # Cover letter
                "cover_letter":
                    "cover_letter",

                "write_a_cover_letter":
                    "cover_letter",

                # Additional information
                "additional_information":
                    "additional_information",

                "is_there_anything_else_you_would_like_us_to_know":
                    "additional_information",
            }

            alias = knowledge_aliases.get(
                field.canonical
            )

            if alias:
                print(
                    "[resolver] knowledge alias: "
                    f"{field.canonical!r} -> {alias!r}"
                )

                try:
                    if ctx is not None:
                        with ctx.stage("resolver.knowledge_alias_lookup"):
                            known = self.knowledge.get_answer(
                                alias
                            )
                    else:
                        known = self.knowledge.get_answer(
                            alias
                        )
                except Exception as exc:
                    print(
                        "[resolver] alias knowledge lookup failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

        # ------------------------------------------------------------
        # 2c. Validate knowledge answer
        # ------------------------------------------------------------

        if known is not None:

            # Empty strings should behave like no answer.
            if str(known).strip():

                valid, reason = (
                    self.validator.validate(
                        field,
                        known,
                    )
                )

                if valid:
                    print(
                        "[resolver] using knowledge answer"
                    )

                    if ctx is not None:
                        ctx.count("resolver.knowledge_hit")
                    return Resolution(
                        answer=known,
                        source=ResolutionSource.KNOWLEDGE,
                        confidence=1.0,
                        reason="stored knowledge answer",
                    )

                print(
                    "[resolver] knowledge rejected: "
                    f"{reason}"
                )

        # ============================================================
        # 3. DETERMINISTIC PROFILE
        # ============================================================

        deterministic = (
            self.deterministic(
                field,
                ctx,
            )
        )

        if deterministic is not None:

            valid, reason = (
                self.validator.validate(
                    field,
                    deterministic,
                )
            )

            if valid:
                if ctx is not None:
                    ctx.count("resolver.deterministic_resolve_hit")
                return Resolution(
                    answer=deterministic,
                    source=ResolutionSource.PROFILE,
                    confidence=1.0,
                    reason="deterministic profile mapping",
                )

            print(
                "[resolver] deterministic answer rejected: "
                f"{reason}"
            )

        # ============================================================
        # 4. NO TRUSTED ANSWER
        #
        # DynamicFormRunner will call Ollama.
        # ============================================================

        if is_generative_question(
            field
        ):
            reason = (
                "open-ended application question; "
                "use Ollama fallback"
            )
        else:
            reason = (
                "no trusted deterministic answer; "
                "use Ollama fallback if safe"
            )

        return Resolution(
            answer=None,
            source=ResolutionSource.NONE,
            confidence=0.0,
            reason=reason,
        )