from __future__ import annotations

import re
from typing import Any

from apps.applications.form_parser import FormField
from apps.applications.form_validator import validate_answer
from apps.knowledge.store import KnowledgeStore
from apps.knowledge.knowledge import KnowledgeBase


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

    "linkedin_url": (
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
        "candidate email address",
        "applicant email",
        "applicant email address",
        "work email",
        "professional email",
    ),
}
def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _matches(text: str, alias: str) -> bool:
    return re.search(
        rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])",
        text,
    ) is not None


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

    result = str(value).strip()

    return result or None

def deterministic_answer(
    field: FormField,
    profile: dict[str, Any],
) -> str | None:
    """
    Resolve a form field using only trusted deterministic data.

    Resolution priority:

        1. Highly specific semantic cases
        2. Explicit knowledge/profile aliases
        3. Generic alias mapping
        4. default_answers
        5. None

    This function must never invent an answer.
    """

    text = normalize(
        f"{field.question} {field.context}"
    )

    first = _profile_value(
        "first_name",
        profile,
    )

    last = _profile_value(
        "last_name",
        profile,
    )

    # ========================================================
    # MOST SPECIFIC CASES FIRST
    # ========================================================

    # --------------------------------------------------------
    # Phone country code
    #
    # Must come BEFORE generic "country" matching.
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["phone_country_code"]
    ):
        return _profile_value(
            "phone_country_code",
            profile,
        )

    # --------------------------------------------------------
    # Email
    #
    # Must be resolved before generic fallback.
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["email"]
    ):
        return _profile_value(
            "email",
            profile,
        )

    # --------------------------------------------------------
    # Work authorization
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["work_authorization"]
    ):
        return _profile_value(
            "work_authorization",
            profile,
        )

    # --------------------------------------------------------
    # Sponsorship
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["sponsorship_required"]
    ):
        return _profile_value(
            "sponsorship_required",
            profile,
        )

    # --------------------------------------------------------
    # Relocation
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["willing_to_relocate"]
    ):
        return _profile_value(
            "willing_to_relocate",
            profile,
        )

    # --------------------------------------------------------
    # Remote / work mode
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["remote_work"]
    ):
        return _profile_value(
            "remote_work",
            profile,
        )

    # --------------------------------------------------------
    # Availability
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["availability"]
    ):
        return _profile_value(
            "availability",
            profile,
        )

    # --------------------------------------------------------
    # Current CTC
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["current_ctc"]
    ):
        return _profile_value(
            "current_ctc",
            profile,
        )

    # --------------------------------------------------------
    # Expected CTC
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["expected_ctc"]
    ):
        return _profile_value(
            "expected_ctc",
            profile,
        )

    # --------------------------------------------------------
    # Notice period
    # --------------------------------------------------------

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["notice_period_days"]
    ):
        return _profile_value(
            "notice_period_days",
            profile,
        )

    # ========================================================
    # NAME
    # ========================================================

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["first_name"]
    ):
        return first or None

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["last_name"]
    ):
        return last or None

    if any(
        _matches(
            text,
            alias,
        )
        for alias in ALIASES["name"]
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

    # ========================================================
    # GENERIC ALIAS MATCHING
    # ========================================================
    #
    # Skip aliases we already handled explicitly.
    #
    # ========================================================

    explicit_keys = {
        "phone_country_code",
        "email",
        "work_authorization",
        "sponsorship_required",
        "willing_to_relocate",
        "remote_work",
        "availability",
        "current_ctc",
        "expected_ctc",
        "notice_period_days",
        "first_name",
        "last_name",
        "name",
    }

    for key, aliases in ALIASES.items():

        if key in explicit_keys:
            continue

        if any(
            _matches(
                text,
                alias,
            )
            for alias in aliases
        ):

            return _profile_value(
                key,
                profile,
            )

    # ========================================================
    # EXACT DEFAULT ANSWER
    # ========================================================

    defaults = profile.get(
        "default_answers",
        {},
    )

    if isinstance(
        defaults,
        dict,
    ):

        canonical = re.sub(
            r"[^a-z0-9]+",
            "_",
            text,
        ).strip("_")

        # Exact canonical match.
        value = defaults.get(
            canonical
        )

        if value is not None:

            value = str(
                value
            ).strip()

            if value:
                return value

        # Also try individual canonical aliases.
        for key, value in defaults.items():

            if not isinstance(
                key,
                str,
            ):
                continue

            key_normalized = re.sub(
                r"[^a-z0-9]+",
                "_",
                key.lower(),
            ).strip("_")

            if (
                key_normalized
                == canonical
            ):

                value = str(
                    value
                ).strip()

                if value:
                    return value

    # ========================================================
    # NO TRUSTED DETERMINISTIC ANSWER
    # ========================================================

    return None

class FormResolver:
    def __init__(
        self,
        profile: dict[str, Any],
        knowledge: KnowledgeStore,
    ) -> None:

        if isinstance(
            profile,
            dict,
        ):
            self.profile = profile

        else:
            print(
                "[resolver] WARNING: profile is not a dict. "
                f"Received {type(profile).__name__}: "
                f"{profile!r}"
            )

            self.profile = {}

        self.knowledge = knowledge
    def resolve(
        self,
        field: FormField,
    ) -> tuple[str | None, str, float, str]:

        # ========================================================
        # 1. HUMAN / STORED KNOWLEDGE
        # ========================================================

        known = self.knowledge.get_answer(
            field.question
        )

        if known is not None:

            ok, reason = validate_answer(
                field,
                known,
            )

            if ok:

                return (
                    known,
                    "knowledge",
                    1.0,
                    "stored knowledge answer",
                )

        # ========================================================
        # 2. DETERMINISTIC PROFILE
        # ========================================================

        deterministic = (
            deterministic_answer(
                field,
                self.profile,
            )
        )

        if deterministic is not None:

            ok, reason = validate_answer(
                field,
                deterministic,
            )

            if ok:

                return (
                    deterministic,
                    "profile",
                    1.0,
                    "deterministic profile mapping",
                )

        # ========================================================
        # 3. UNKNOWN
        # ========================================================

        return (
            None,
            "unknown",
            0.0,
            "No trusted deterministic answer.",
        )