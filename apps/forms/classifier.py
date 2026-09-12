from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any

from .models import FieldKind


class QuestionCategory(Enum):
    CONTACT_PHONE = "CONTACT_PHONE"
    CONTACT_EMAIL = "CONTACT_EMAIL"
    NAME = "NAME"
    LOCATION = "LOCATION"
    YEARS_TOTAL = "YEARS_TOTAL"
    YEARS_SKILL = "YEARS_SKILL"
    EXPERIENCE_THRESHOLD = "EXPERIENCE_THRESHOLD"
    EXPERIENCE_MONTHS = "EXPERIENCE_MONTHS"
    EXPERIENCE_DAYS = "EXPERIENCE_DAYS"
    HAS_SKILL = "HAS_SKILL"
    SKILL_PROFICIENCY = "SKILL_PROFICIENCY"
    AUTHORIZATION = "AUTHORIZATION"
    SPONSORSHIP = "SPONSORSHIP"
    SALARY = "SALARY"
    NOTICE_PERIOD = "NOTICE_PERIOD"
    WORK_PREFERENCE = "WORK_PREFERENCE"
    LOCATION_PREFERENCE = "LOCATION_PREFERENCE"
    REMOTE_HYBRID_ONSITE = "REMOTE_HYBRID_ONSITE"
    EDUCATION = "EDUCATION"
    DEGREE = "DEGREE"
    SCHOOL = "SCHOOL"
    SKILL = "SKILL"
    TECHNOLOGY = "TECHNOLOGY"
    CERTIFICATION = "CERTIFICATION"
    EXPERIENCE_DESCRIPTION = "EXPERIENCE_DESCRIPTION"
    JOB_DESCRIPTION_MATCH = "JOB_DESCRIPTION_MATCH"
    LEGAL_DECLARATION = "LEGAL_DECLARATION"
    YES_NO = "YES_NO"
    COUNTRY = "COUNTRY"
    COUNTRY_CODE = "COUNTRY_CODE"
    STATE = "STATE"
    CITY = "CITY"
    DATE = "DATE"
    SELECT = "SELECT"
    NUMERIC = "NUMERIC"
    FREE_TEXT = "FREE_TEXT"
    UNKNOWN = "UNKNOWN"


@dataclass
class ClassificationResult:
    category: QuestionCategory
    confidence: float
    matched_aliases: list[str]
    is_deterministic_candidate: bool


class QuestionClassifier:
    """
    Explicit question classification layer.
    
    Conservative: only high-confidence classifications enable deterministic paths.
    Low confidence -> LLM fallback may be needed.
    """

    # High-confidence patterns per category
    CATEGORY_PATTERNS: dict[QuestionCategory, tuple[str, ...]] = {
        QuestionCategory.CONTACT_PHONE: (
            r"\bphone\b",
            r"\btelephone\b",
            r"\bmobile\b",
            r"\bcell\b",
            r"\bcontact\s*(?:number|phone)\b",
        ),
        QuestionCategory.CONTACT_EMAIL: (
            r"\bemail\b",
            r"\be-?mail\b",
            r"\bmail\s*(?:address|id)\b",
        ),
        QuestionCategory.NAME: (
            r"\bfirst\s*name\b",
            r"\blast\s*name\b",
            r"\bgiven\s*name\b",
            r"\bfamily\s*name\b",
            r"\bfull\s*name\b",
            r"\byour\s*name\b",
            r"^name$",
        ),
        QuestionCategory.COUNTRY_CODE: (
            r"\bphone\s*country\s*code\b",
            r"\bcountry\s*code\b",
            r"\bmobile\s*country\s*code\b",
            r"\btelephone\s*code\b",
            r"\bdial(?:ing)?\s*code\b",
            r"\bcalling\s*code\b",
            r"\bis[d]?\s*code\b",
            r"\binternational\s*(?:dialing|dialling)\s*code\b",
        ),
        QuestionCategory.COUNTRY: (
            r"\bcountry\b(?!.*code)",
            r"\bcountry\s*(?:of\s*)?(?:residence|citizenship|domicile)\b",
            r"\bnationality\s*country\b",
        ),
        QuestionCategory.STATE: (
            r"\bstate\b",
            r"\bprovince\b",
            r"\bregion\b",
            r"\bstate\s*(?:of\s*)?residence\b",
        ),
        QuestionCategory.CITY: (
            r"\bcity\b",
            r"\bcurrent\s*city\b",
            r"\bpresent\s*city\b",
            r"\bcity\s*of\s*residence\b",
            r"\bhome\s*city\b",
        ),
        QuestionCategory.LOCATION: (
            r"\blocation\b",
            r"\bcurrent\s*location\b",
            r"\bpresent\s*location\b",
            r"\bwhere\s*(?:are\s*you\s*)?(?:located|based)\b",
            r"\bbase\s*location\b",
        ),
        QuestionCategory.AUTHORIZATION: (
            r"\blegally\s*authori[sz]ed\b",
            r"\bauthori[sz]ed\s*to\s*work\b",
            r"\bwork\s*authori[sz]ation\b",
            r"\bemployment\s*authori[sz]ation\b",
            r"\bright\s*to\s*work\b",
            r"\beligible\s*to\s*work\b",
            r"\bwork\s*eligibility\b",
            r"\bpermission\s*to\s*work\b",
            r"\blegal\s*right\s*to\s*work\b",
        ),
        QuestionCategory.SPONSORSHIP: (
            r"\bsponsor(?:ship)?\b",
            r"\bvisa\s*sponsor\b",
            r"\brequire\s*sponsor\b",
            r"\bneed\s*sponsor\b",
            r"\bemployer\s*sponsor\b",
            r"\bwork\s*visa\s*sponsor\b",
            r"\bfuture\s*sponsor\b",
            r"\bwill\s*you\s*require\s*sponsor\b",
            r"\bdo\s*you\s*require\s*sponsor\b",
            r"\brequire\s*(?:an\s*)?employment\s*visa\b",
        ),
        QuestionCategory.YEARS_TOTAL: (
            r"\byears?\s*of\s*experience\b",
            r"\byears?\s*experience\b",
            r"\btotal\s*experience\b",
            r"\boverall\s*experience\b",
            r"\bprofessional\s*experience\b",
            r"\bwork\s*experience\b",
            r"\bnumber\s*of\s*years\s*of\s*experience\b",
            r"\bhow\s*many\s*years\s*of\s*experience\b",
            r"\bexperience\s*duration\b",
        ),
        QuestionCategory.YEARS_SKILL: (
            r"\byears?\s*(?:using|with|of\s*experience\s*with)\b",
            r"\bexperience\s*with\b",
            r"\byears\s*in\b",
            r"\bhow\s*many\s*years\s*(?:of\s*)?\w+\s*experience\b",
            r"\byears?\s*of\s*\w+\s*experience\b",
            r"\b\w+\s*experience\s*in\s*years\b",
            r"\bhow long have you (?:been\s+)?working\s+with\b",
            r"\bhow long have you used\b",
        ),
        QuestionCategory.SALARY: (
            r"\b(?:current|expected|desired)\s*(?:ctc|salary|compensation|package|pay)\b",
            r"\bsalary\s*(?:expectation|requirement|expectations)\b",
            r"\bcompensation\s*expectation\b",
            r"\bdesired\s*(?:annual\s*)?(?:salary|compensation|ctc|package)\b",
        ),
        QuestionCategory.NOTICE_PERIOD: (
            r"\bnotice\s*period\b",
            r"\bnotice\s*(?:in\s*)?days\b",
            r"\bdays\s*of\s*notice\b",
            r"\bhow\s*many\s*days\s*notice\b",
            r"\bnp\s*(?:in\s*days)?\b",
            r"\bserving\s*(?:your\s*)?notice\b",
            r"\bcurrently\s*on\s*notice\b",
        ),
        QuestionCategory.EDUCATION: (
            r"\b(?:highest\s*)?(?:qualification|degree|education)\b",
            r"\beducation\s*level\b",
            r"\blevel\s*of\s*education\b",
        ),
        QuestionCategory.DEGREE: (
            r"\bdegree\b",
            r"\bdegree\s*name\b",
            r"\bqualification\b",
            r"\bprogram\b",
            r"\bcourse\b",
        ),
        QuestionCategory.SCHOOL: (
            r"\buniversity\b",
            r"\bcollege\b",
            r"\binstitution\b",
            r"\bschool\b",
            r"\balma\s*mater\b",
        ),
        QuestionCategory.SKILL: (
            r"\bskills?\b",
            r"\bskill\s*set\b",
            r"\btechnologies?\b",
            r"\btechnical\s*skills?\b",
            r"\bprogramming\s*skills?\b",
            r"\btools?\b",
        ),
        QuestionCategory.TECHNOLOGY: (
            r"\btechnology\b",
            r"\btech\s*stack\b",
        ),
        QuestionCategory.CERTIFICATION: (
            r"\bcertification\b",
            r"\bcertificate\b",
            r"\blicense\b",
        ),
        QuestionCategory.EXPERIENCE_DESCRIPTION: (
            r"\bdescribe\s*your\s*experience\b",
            r"\btell\s*(?:us|me)\s*about\s*your\s*experience\b",
            r"\brelevant\s*experience\b",
            r"\bdescribe\s*a\s*(?:relevant\s*)?project\b",
            r"\btell\s*us\s*about\s*a\s*project\b",
        ),
        QuestionCategory.JOB_DESCRIPTION_MATCH: (
            r"\bwhy\s*(?:do\s*you\s*)?want\s*(?:this\s*(?:role|position|job)|to\s*work\s*(?:here|with\s*us))\b",
            r"\bwhy\s*(?:this\s*company|are\s*you\s*applying|are\s*you\s*interested)\b",
            r"\bwhy\s*(?:should\s*we\s*(?:hire|choose)\s*you|are\s*you\s*(?:a\s*good\s*fit|the\s*right\s*fit))\b",
            r"\bwhat\s*(?:interests|motivates)\s*you\b",
            r"\bwhat\s*can\s*you\s*contribute\b",
            r"\bcareer\s*goals?\b",
            r"\bwhere\s*do\s*you\s*see\s*yourself\b",
            r"\btell\s*(?:me|us)\s*about\s*yourself\b",
            r"\bintroduce\s*yourself\b",
            r"\bstrengths?\b|\bweaknesses?\b",
            r"\bcover\s*letter\b",
            r"\bmotivation\s*letter\b",
            r"\bpersonal\s*statement\b",
            r"\bstatement\s*of\s*interest\b",
        ),
        QuestionCategory.LEGAL_DECLARATION: (
            r"\bconfirm\s*(?:information|that)\s*(?:is\s*)?(?:accurate|correct|truthful)\b",
            r"\bmarketing\s*communications?\b",
            r"\breceive\s*(?:marketing|communications?)\b",
        ),
        QuestionCategory.WORK_PREFERENCE: (
            r"\bemployment\s*type\b",
            r"\bjob\s*type\b",
            r"\bposition\s*type\b",
            r"\brole\s*type\b",
            r"\bwork\s*type\b",
        ),
        QuestionCategory.REMOTE_HYBRID_ONSITE: (
            r"\bremote\s*work\b",
            r"\bwork\s*remotely\b",
            r"\bremote\s*(?:position|role|job)\b",
            r"\bwork\s*from\s*home\b",
            r"\bhybrid\s*(?:work|position|role)\b",
            r"\bonsite\s*(?:preference|work)\b",
            r"\bwork\s*(?:arrangement|model|location\s*preference)\b",
        ),
        QuestionCategory.DATE: (
            r"\b(?:start|joining|available)\s*date\b",
            r"\bwhen\s*can\s*you\s*(?:start|join)\b",
            r"\bavailability\s*date\b",
            r"\bearliest\s*(?:start|joining)\s*date\b",
            r"\bgraduation\s*(?:year|date)\b",
            r"\bdate\s*of\s*birth\b",
        ),
        QuestionCategory.EXPERIENCE_THRESHOLD: (
            r"\bat least\s+\d+\s*years?",
            r"\bminimum\s+\d+\s*years?",
            r"\bmore than\s+\d+\s*years?",
            r"\bgreater than\s+\d+\s*years?",
            r"\b\d+\s*years?\s*or\s*more\b",
            r"\bat least\s+\d+\s*months?",
            r"\bminimum\s+\d+\s*months?",
        ),
        QuestionCategory.EXPERIENCE_MONTHS: (
            r"\bmonths?\s*of\s*experience\b",
            r"\bmonths?\s*experience\b",
            r"\bhow\s*many\s*months\s*of\s*experience\b",
            r"\bexperience\s*in\s*months\b",
            r"\bmonths?\s*(?:using|with|of\s*experience\s*with)\b",
            r"\bmonths?\s*of\s*\w+\s*experience\b",
            r"\bhow\s*many\s*months\s*of\s*\w+\s*experience\b",
        ),
        QuestionCategory.EXPERIENCE_DAYS: (
            r"\bdays?\s*of\s*experience\b",
            r"\bdays?\s*experience\b",
            r"\bexperience\s*in\s*days\b",
            r"\bdays?\s*of\s*\w+\s*experience\b",
            r"\bhow\s*many\s*days\s*of\s*\w+\s*experience\b",
        ),
        QuestionCategory.HAS_SKILL: (
            r"\bdo\s*you\s*(?:know|have)\b",
            r"\bhave\s*you\s*(?:worked\s*with|used)\b",
            r"\bare\s*you\s*familiar\s*with\b",
            r"\bdo\s*you\s*have\s*experience\s*(?:with|in)\b",
            r"\bknow\s*\w+\b",
        ),
        QuestionCategory.SKILL_PROFICIENCY: (
            r"\bproficiency\s*(?:in|with)\b",
            r"\blevel\s*of\s*\w+\b",
            r"\bhow\s*proficient\s*(?:are\s*you\s*)?(?:in|with)\b",
            r"\bexpertise\s*(?:in|with)\b",
        ),
    }

    # Categories that are strong deterministic candidates
    DETERMINISTIC_CATEGORIES = {
        QuestionCategory.CONTACT_PHONE,
        QuestionCategory.CONTACT_EMAIL,
        QuestionCategory.NAME,
        QuestionCategory.COUNTRY_CODE,
        QuestionCategory.COUNTRY,
        QuestionCategory.STATE,
        QuestionCategory.CITY,
        QuestionCategory.LOCATION,
        QuestionCategory.AUTHORIZATION,
        QuestionCategory.SPONSORSHIP,
        QuestionCategory.YEARS_TOTAL,
        QuestionCategory.YEARS_SKILL,
        QuestionCategory.EXPERIENCE_THRESHOLD,
        QuestionCategory.EXPERIENCE_MONTHS,
        QuestionCategory.EXPERIENCE_DAYS,
        QuestionCategory.NOTICE_PERIOD,
        QuestionCategory.WORK_PREFERENCE,
        QuestionCategory.REMOTE_HYBRID_ONSITE,
        QuestionCategory.EDUCATION,
        QuestionCategory.DEGREE,
        QuestionCategory.SCHOOL,
        QuestionCategory.SALARY,
        QuestionCategory.YES_NO,
    }

    def __init__(self) -> None:
        self._compiled: dict[QuestionCategory, tuple[re.Pattern, ...]] = {}
        for cat, patterns in self.CATEGORY_PATTERNS.items():
            self._compiled[cat] = tuple(
                re.compile(p, re.IGNORECASE) for p in patterns
            )

    def classify(
        self,
        field: Any,  # FormField - avoid circular import
        profile: dict[str, Any] | None = None,
    ) -> ClassificationResult:
        """Classify a form field into a question category."""
        question = getattr(field, "question", "") or ""
        context = getattr(field, "context", "") or ""
        kind = getattr(field, "kind", None)
        options = getattr(field, "options", []) or []

        text = f"{question} {context}".lower().strip()

        if not text:
            return ClassificationResult(
                category=QuestionCategory.UNKNOWN,
                confidence=0.0,
                matched_aliases=[],
                is_deterministic_candidate=False,
            )

        best_category = QuestionCategory.UNKNOWN
        best_confidence = 0.0
        best_matches: list[str] = []

        for category, patterns in self._compiled.items():
            matches = []
            for pattern in patterns:
                match = pattern.search(text)
                if match:
                    matches.append(match.group(0))

            if matches:
                # Base confidence from pattern match
                confidence = min(0.9, 0.5 + len(matches) * 0.1)

                # Boost for field kind alignment
                if kind and self._kind_aligned(category, kind):
                    confidence = min(0.95, confidence + 0.15)

                # Boost for option overlap (select/radio with specific options)
                if options and self._options_aligned(category, options):
                    confidence = min(0.98, confidence + 0.1)

                # Boost for profile data availability
                if profile and self._profile_has_data(category, profile):
                    confidence = min(0.99, confidence + 0.05)

                if confidence > best_confidence:
                    best_confidence = confidence
                    best_category = category
                    best_matches = matches

        # Special handling for YES_NO kind
        if kind in (FieldKind.CHECKBOX, FieldKind.RADIO) and best_category == QuestionCategory.UNKNOWN:
            # Check if it's a yes/no question
            if any(term in text for term in ("yes", "no", "agree", "confirm", "authorized", "eligible", "willing")):
                best_category = QuestionCategory.YES_NO
                best_confidence = max(best_confidence, 0.7)

        # Special handling for select with country-like options
        if kind == FieldKind.SELECT and best_category in (QuestionCategory.UNKNOWN, QuestionCategory.SELECT):
            if self._looks_like_country_selector(options):
                best_category = QuestionCategory.COUNTRY
                best_confidence = max(best_confidence, 0.85)
            elif self._looks_like_country_code_selector(options):
                best_category = QuestionCategory.COUNTRY_CODE
                best_confidence = max(best_confidence, 0.85)

        is_deterministic = (
            best_category in self.DETERMINISTIC_CATEGORIES
            and best_confidence >= 0.75
        )

        return ClassificationResult(
            category=best_category,
            confidence=best_confidence,
            matched_aliases=best_matches,
            is_deterministic_candidate=is_deterministic,
        )

    def _kind_aligned(self, category: QuestionCategory, kind: FieldKind) -> bool:
        """Check if field kind aligns with category."""
        alignments = {
            QuestionCategory.CONTACT_PHONE: {FieldKind.PHONE, FieldKind.TEXT},
            QuestionCategory.CONTACT_EMAIL: {FieldKind.EMAIL, FieldKind.TEXT},
            QuestionCategory.NAME: {FieldKind.TEXT},
            QuestionCategory.COUNTRY_CODE: {FieldKind.SELECT, FieldKind.COMBOBOX},
            QuestionCategory.COUNTRY: {FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.TEXT},
            QuestionCategory.STATE: {FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.TEXT},
            QuestionCategory.CITY: {FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.TEXT},
            QuestionCategory.LOCATION: {FieldKind.TEXT, FieldKind.SELECT, FieldKind.COMBOBOX},
            QuestionCategory.AUTHORIZATION: {FieldKind.RADIO, FieldKind.SELECT, FieldKind.CHECKBOX, FieldKind.COMBOBOX},
            QuestionCategory.SPONSORSHIP: {FieldKind.RADIO, FieldKind.SELECT, FieldKind.CHECKBOX, FieldKind.COMBOBOX},
            QuestionCategory.YEARS_TOTAL: {FieldKind.NUMBER, FieldKind.TEXT, FieldKind.SELECT},
            QuestionCategory.YEARS_SKILL: {FieldKind.NUMBER, FieldKind.TEXT, FieldKind.SELECT},
            QuestionCategory.EXPERIENCE_THRESHOLD: {FieldKind.RADIO, FieldKind.SELECT, FieldKind.CHECKBOX, FieldKind.COMBOBOX, FieldKind.NUMBER, FieldKind.TEXT},
            QuestionCategory.EXPERIENCE_MONTHS: {FieldKind.NUMBER, FieldKind.TEXT, FieldKind.SELECT},
            QuestionCategory.EXPERIENCE_DAYS: {FieldKind.NUMBER, FieldKind.TEXT, FieldKind.SELECT},
            QuestionCategory.SALARY: {FieldKind.NUMBER, FieldKind.TEXT},
            QuestionCategory.NOTICE_PERIOD: {FieldKind.NUMBER, FieldKind.TEXT, FieldKind.SELECT},
            QuestionCategory.DATE: {FieldKind.DATE, FieldKind.TEXT, FieldKind.NUMBER},
        }
        return kind in alignments.get(category, set())

    def _options_aligned(self, category: QuestionCategory, options: list[Any]) -> bool:
        """Check if options align with category (e.g., Yes/No for boolean categories)."""
        if not options:
            return False
        option_labels = [getattr(o, "label", "").lower() for o in options]
        option_values = [getattr(o, "value", "").lower() for o in options]
        all_options = option_labels + option_values

        if category in (QuestionCategory.AUTHORIZATION, QuestionCategory.SPONSORSHIP, QuestionCategory.YES_NO):
            return any(o in {"yes", "no", "true", "false", "1", "0"} for o in all_options)

        if category == QuestionCategory.COUNTRY_CODE:
            return any(o.startswith("+") or "code" in o for o in all_options)

        if category == QuestionCategory.COUNTRY:
            country_indicators = {"india", "united states", "usa", "uk", "canada", "australia", "germany", "france"}
            return any(any(c in o for c in country_indicators) for o in all_options)

        return False

    def _profile_has_data(self, category: QuestionCategory, profile: dict[str, Any]) -> bool:
        """Check if profile has relevant data for this category."""
        category_keys = {
            QuestionCategory.CONTACT_PHONE: {"phone", "phone_country_code"},
            QuestionCategory.CONTACT_EMAIL: {"email"},
            QuestionCategory.NAME: {"first_name", "last_name", "name"},
            QuestionCategory.COUNTRY_CODE: {"phone_country_code", "current_country", "nationality"},
            QuestionCategory.COUNTRY: {"current_country", "nationality", "citizenship", "permanent_country"},
            QuestionCategory.STATE: {"current_state", "permanent_state"},
            QuestionCategory.CITY: {"current_city", "permanent_city"},
            QuestionCategory.LOCATION: {"location", "current_city", "current_state", "current_country"},
            QuestionCategory.AUTHORIZATION: {"work_authorized", "work_authorization", "authorized_to_work", "legal"},
            QuestionCategory.SPONSORSHIP: {"sponsorship_required", "requires_sponsorship", "application_preferences"},
            QuestionCategory.YEARS_TOTAL: {"experience_years"},
            QuestionCategory.YEARS_SKILL: {"skill_experience_years"},
            QuestionCategory.EXPERIENCE_THRESHOLD: {"skill_experience_years"},
            QuestionCategory.EXPERIENCE_MONTHS: {"skill_experience_years"},
            QuestionCategory.EXPERIENCE_DAYS: {"skill_experience_years"},
            QuestionCategory.SALARY: {"current_ctc", "expected_ctc", "salary_expectation"},
            QuestionCategory.NOTICE_PERIOD: {"notice_period_days", "serving_notice_period", "availability"},
            QuestionCategory.EDUCATION: {"education", "degree", "highest_qualification"},
            QuestionCategory.DEGREE: {"degree", "field_of_study", "major"},
            QuestionCategory.SCHOOL: {"university", "college", "institution"},
            QuestionCategory.SKILL: {"skills", "programming_languages"},
        }
        keys = category_keys.get(category, set())
        return any(profile.get(k) for k in keys)

    def _looks_like_country_selector(self, options: list[Any]) -> bool:
        """Heuristic: options look like country names."""
        if not options or len(options) < 5:
            return False
        labels = [getattr(o, "label", "").lower() for o in options[:10]]
        country_words = {"india", "united states", "usa", "uk", "canada", "australia", "germany", "france", "japan", "china", "brazil", "mexico"}
        matches = sum(1 for l in labels if any(c in l for c in country_words))
        return matches >= 3

    def _looks_like_country_code_selector(self, options: list[Any]) -> bool:
        """Heuristic: options look like country calling codes (+91, +1, etc.)."""
        if not options or len(options) < 5:
            return False
        labels = [getattr(o, "label", "").lower() for o in options[:10]]
        values = [getattr(o, "value", "").lower() for o in options[:10]]
        all_opts = labels + values
        plus_count = sum(1 for o in all_opts if o.startswith("+"))
        code_count = sum(1 for o in all_opts if "code" in o or "isd" in o)
        return plus_count >= 3 or code_count >= 3


# Singleton instance
_classifier_instance: QuestionClassifier | None = None


def get_classifier() -> QuestionClassifier:
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = QuestionClassifier()
    return _classifier_instance