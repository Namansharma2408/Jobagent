"""Pydantic schemas for Question Intelligence Engine.

Canonical data models for structured question understanding and classification.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field, ConfigDict


# ============================================================
# Enums
# ============================================================

class QuestionCategory(str, Enum):
    """High-level question categories."""
    PERSONAL_INFO = "personal_info"
    CONTACT = "contact"
    LOCATION = "location"
    WORK_AUTHORIZATION = "work_authorization"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    SKILLS = "skills"
    COMPENSATION = "compensation"
    AVAILABILITY = "availability"
    PREFERENCES = "preferences"
    DEMOGRAPHICS = "demographics"
    DOCUMENTS = "documents"
    REFERENCES = "references"
    MOTIVATION = "motivation"
    SCREENING = "screening"
    EEO = "eeo"
    OTHER = "other"


class QuestionSubcategory(str, Enum):
    """Granular question subcategories."""
    # Personal info
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    FULL_NAME = "full_name"
    MIDDLE_NAME = "middle_name"
    PREFERRED_NAME = "preferred_name"

    # Contact
    EMAIL = "email"
    PHONE = "phone"
    PHONE_COUNTRY_CODE = "phone_country_code"

    # Location
    CURRENT_ADDRESS = "current_address"
    CITY = "city"
    STATE = "state"
    COUNTRY = "country"
    POSTAL_CODE = "postal_code"
    WILLING_TO_RELOCATE = "willing_to_relocate"
    RELOCATION_PREFERENCE = "relocation_preference"

    # Work authorization
    WORK_AUTHORIZED = "work_authorized"
    SPONSORSHIP_REQUIRED = "sponsorship_required"
    CITIZENSHIP = "citizenship"
    VISA_STATUS = "visa_status"
    VISA_TYPE = "visa_type"

    # Experience
    TOTAL_EXPERIENCE_YEARS = "total_experience_years"
    RELEVANT_EXPERIENCE_YEARS = "relevant_experience_years"
    SKILL_EXPERIENCE_YEARS = "skill_experience_years"
    MANAGEMENT_EXPERIENCE = "management_experience"
    CURRENT_COMPANY = "current_company"
    CURRENT_TITLE = "current_title"
    NOTICE_PERIOD = "notice_period"
    SERVING_NOTICE = "serving_notice"

    # Education
    HIGHEST_DEGREE = "highest_degree"
    DEGREE_FIELD = "degree_field"
    UNIVERSITY = "university"
    GRADUATION_YEAR = "graduation_year"
    GPA = "gpa"
    DEGREE_COMPLETED = "degree_completed"
    CERTIFICATIONS = "certifications"

    # Skills
    PRIMARY_SKILLS = "primary_skills"
    TECHNICAL_SKILLS = "technical_skills"
    LANGUAGES = "languages"
    TOOLS = "tools"

    # Compensation
    CURRENT_SALARY = "current_salary"
    EXPECTED_SALARY = "expected_salary"
    SALARY_CURRENCY = "salary_currency"

    # Availability
    AVAILABILITY_DATE = "availability_date"
    NOTICE_PERIOD_DAYS = "notice_period_days"
    SHIFT_PREFERENCE = "shift_preference"
    WILLING_TO_TRAVEL = "willing_to_travel"

    # Preferences
    REMOTE_WORK = "remote_work"
    WORK_ARRANGEMENT = "work_arrangement"
    ROLE_TYPE = "role_type"
    REFERRAL_SOURCE = "referral_source"
    REASON_FOR_APPLYING = "reason_for_applying"

    # Demographics
    GENDER = "gender"
    DATE_OF_BIRTH = "date_of_birth"
    PRONOUNS = "pronouns"
    VETERAN_STATUS = "veteran_status"
    DISABILITY_STATUS = "disability_status"
    ETHNICITY = "ethnicity"

    # Documents
    RESUME = "resume"
    COVER_LETTER = "cover_letter"
    PORTFOLIO = "portfolio"
    LINKEDIN = "linkedin"
    GITHUB = "github"

    # References
    REFERENCE_NAME = "reference_name"
    REFERENCE_EMAIL = "reference_email"
    REFERENCE_PHONE = "reference_phone"

    # Motivation
    WHY_THIS_ROLE = "why_this_role"
    WHY_THIS_COMPANY = "why_this_company"
    CAREER_GOALS = "career_goals"

    # Screening
    KNOCKOUT_QUESTION = "knockout_question"
    ELIGIBILITY_CONFIRMATION = "eligibility_confirmation"

    # EEO
    EEO_GENDER = "eeo_gender"
    EEO_RACE = "eeo_race"
    EEO_VETERAN = "eeo_veteran"
    EEO_DISABILITY = "eeo_disability"

    OTHER = "other"


class AnswerType(str, Enum):
    """Expected answer type for the question."""
    TEXT = "text"
    TEXTAREA = "textarea"
    EMAIL = "email"
    PHONE = "phone"
    NUMBER = "number"
    INTEGER = "integer"
    DATE = "date"
    DATETIME = "datetime"
    SELECT = "select"
    MULTISELECT = "multiselect"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    BOOLEAN = "boolean"
    FILE = "file"
    URL = "url"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    UNKNOWN = "unknown"


class QuestionCriticality(str, Enum):
    """How critical this question is for application."""
    KNOCKOUT = "knockout"          # Wrong answer = auto-reject
    REQUIRED = "required"          # Must answer to submit
    IMPORTANT = "important"        # Strongly affects decision
    OPTIONAL = "optional"          # Nice to have
    DEMOGRAPHIC = "demographic"    # EEO/decline-to-answer
    UNKNOWN = "unknown"


class QuestionSource(str, Enum):
    """Where the question came from."""
    FORM_FIELD = "form_field"
    SCREENING_QUESTIONNAIRE = "screening_questionnaire"
    EEO_SECTION = "eeo_section"
    MANUAL_ENTRY = "manual_entry"


class ConfidenceLevel(str, Enum):
    """Classification confidence."""
    HIGH = "high"       # >0.85
    MEDIUM = "medium"   # 0.6-0.85
    LOW = "low"         # 0.4-0.6
    UNKNOWN = "unknown" # <0.4


# ============================================================
# Core Models
# ============================================================

class QuestionOption(BaseModel):
    """An option for select/radio/checkbox questions."""
    model_config = ConfigDict(extra="forbid")

    value: str
    label: str
    is_decline_option: bool = False
    is_correct_knockout: bool = False  # For knockout questions


class ExtractedQuestion(BaseModel):
    """A question extracted from an application form."""
    model_config = ConfigDict(extra="forbid")

    # Identification
    question_id: str = ""
    source_field_id: str = ""  # Original form field ID

    # Question text
    question_text: str = ""
    canonical_question: str = ""  # Normalized for matching
    context: str = ""  # Surrounding context (legend, fieldset, etc.)

    # Field properties
    field_kind: str = ""  # TEXT, SELECT, RADIO, CHECKBOX, etc.
    answer_type: AnswerType = AnswerType.UNKNOWN
    required: bool = False

    # Options (for select/radio/checkbox)
    options: list[QuestionOption] = Field(default_factory=list)

    # Classification
    category: QuestionCategory = QuestionCategory.OTHER
    subcategory: QuestionSubcategory = QuestionSubcategory.OTHER
    criticality: QuestionCriticality = QuestionCriticality.UNKNOWN

    # Confidence
    classification_confidence: float = 0.0
    classification_method: str = "unknown"  # deterministic, llm, hybrid
    classification_reasoning: str = ""

    # Alternative classifications (for ambiguity)
    alternative_classifications: list[dict] = Field(default_factory=list)

    # Profiling
    profile_key: str = ""  # Maps to profile fact key (e.g., "email", "first_name")
    profile_key_confidence: float = 0.0

    # Metadata
    source: QuestionSource = QuestionSource.FORM_FIELD
    page_url: str = ""
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
    dom_index: int = 0
    group_id: str = ""  # For radio groups

    # Validation
    validation_rules: dict[str, Any] = Field(default_factory=dict)
    knockout_values: list[str] = Field(default_factory=list)  # Values that would reject

    def to_summary_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "question_text": self.question_text[:100],
            "canonical": self.canonical_question,
            "category": self.category.value,
            "subcategory": self.subcategory.value,
            "criticality": self.criticality.value,
            "field_kind": self.field_kind,
            "answer_type": self.answer_type.value,
            "required": self.required,
            "profile_key": self.profile_key,
            "confidence": self.classification_confidence,
            "options_count": len(self.options),
        }


class QuestionClassificationResult(BaseModel):
    """Result of question classification with evidence."""
    model_config = ConfigDict(extra="forbid")

    question: ExtractedQuestion
    classification: dict  # Full classification details
    evidence: dict = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class QuestionSet(BaseModel):
    """A collection of questions from one application form."""
    model_config = ConfigDict(extra="forbid")

    form_id: str = ""
    page_url: str = ""
    questions: list[ExtractedQuestion] = Field(default_factory=list)
    extracted_at: datetime = Field(default_factory=datetime.utcnow)
    total_questions: int = 0
    required_count: int = 0
    knockout_count: int = 0
    classified_count: int = 0
    ambiguous_count: int = 0

    def get_by_category(self, category: QuestionCategory) -> list[ExtractedQuestion]:
        return [q for q in self.questions if q.category == category]

    def get_by_subcategory(self, subcategory: QuestionSubcategory) -> list[ExtractedQuestion]:
        return [q for q in self.questions if q.subcategory == subcategory]

    def get_knockout_questions(self) -> list[ExtractedQuestion]:
        return [q for q in self.questions if q.criticality == QuestionCriticality.KNOCKOUT]

    def get_required_questions(self) -> list[ExtractedQuestion]:
        return [q for q in self.questions if q.required]

    def get_unclassified(self) -> list[ExtractedQuestion]:
        return [q for q in self.questions if q.subcategory == QuestionSubcategory.OTHER]


# ============================================================
# Question-to-Profile Mapping
# ============================================================

class ProfileMapping(BaseModel):
    """Maps a question subcategory to profile fact keys."""
    model_config = ConfigDict(extra="forbid")

    subcategory: QuestionSubcategory
    primary_profile_key: str
    alternative_profile_keys: list[str] = Field(default_factory=list)
    transformer: str = ""  # Name of transformation function if needed
    required_profile_fields: list[str] = Field(default_factory=list)
    answer_format: str = ""  # Expected format hint


# Default mappings - these mirror the resolver aliases
DEFAULT_PROFILE_MAPPINGS = {
    QuestionSubcategory.FIRST_NAME: ProfileMapping(
        subcategory=QuestionSubcategory.FIRST_NAME,
        primary_profile_key="first_name",
    ),
    QuestionSubcategory.LAST_NAME: ProfileMapping(
        subcategory=QuestionSubcategory.LAST_NAME,
        primary_profile_key="last_name",
    ),
    QuestionSubcategory.FULL_NAME: ProfileMapping(
        subcategory=QuestionSubcategory.FULL_NAME,
        primary_profile_key="name",
        alternative_profile_keys=["first_name", "last_name"],
        transformer="combine_first_last",
    ),
    QuestionSubcategory.EMAIL: ProfileMapping(
        subcategory=QuestionSubcategory.EMAIL,
        primary_profile_key="email",
    ),
    QuestionSubcategory.PHONE: ProfileMapping(
        subcategory=QuestionSubcategory.PHONE,
        primary_profile_key="phone",
    ),
    QuestionSubcategory.PHONE_COUNTRY_CODE: ProfileMapping(
        subcategory=QuestionSubcategory.PHONE_COUNTRY_CODE,
        primary_profile_key="phone_country_code",
    ),
    QuestionSubcategory.CITY: ProfileMapping(
        subcategory=QuestionSubcategory.CITY,
        primary_profile_key="city",
    ),
    QuestionSubcategory.STATE: ProfileMapping(
        subcategory=QuestionSubcategory.STATE,
        primary_profile_key="state",
    ),
    QuestionSubcategory.COUNTRY: ProfileMapping(
        subcategory=QuestionSubcategory.COUNTRY,
        primary_profile_key="country",
    ),
    QuestionSubcategory.POSTAL_CODE: ProfileMapping(
        subcategory=QuestionSubcategory.POSTAL_CODE,
        primary_profile_key="postal_code",
    ),
    QuestionSubcategory.WORK_AUTHORIZED: ProfileMapping(
        subcategory=QuestionSubcategory.WORK_AUTHORIZED,
        primary_profile_key="work_authorized",
        transformer="bool_to_yes_no",
    ),
    QuestionSubcategory.SPONSORSHIP_REQUIRED: ProfileMapping(
        subcategory=QuestionSubcategory.SPONSORSHIP_REQUIRED,
        primary_profile_key="sponsorship_required",
        transformer="bool_to_yes_no",
    ),
    QuestionSubcategory.TOTAL_EXPERIENCE_YEARS: ProfileMapping(
        subcategory=QuestionSubcategory.TOTAL_EXPERIENCE_YEARS,
        primary_profile_key="experience_years",
    ),
    QuestionSubcategory.SKILL_EXPERIENCE_YEARS: ProfileMapping(
        subcategory=QuestionSubcategory.SKILL_EXPERIENCE_YEARS,
        primary_profile_key="skill_experience_years",
        transformer="skill_specific_years",
    ),
    QuestionSubcategory.HIGHEST_DEGREE: ProfileMapping(
        subcategory=QuestionSubcategory.HIGHEST_DEGREE,
        primary_profile_key="degree",
    ),
    QuestionSubcategory.UNIVERSITY: ProfileMapping(
        subcategory=QuestionSubcategory.UNIVERSITY,
        primary_profile_key="university",
    ),
    QuestionSubcategory.GRADUATION_YEAR: ProfileMapping(
        subcategory=QuestionSubcategory.GRADUATION_YEAR,
        primary_profile_key="graduation_year",
    ),
    QuestionSubcategory.LINKEDIN: ProfileMapping(
        subcategory=QuestionSubcategory.LINKEDIN,
        primary_profile_key="linkedin",
    ),
    QuestionSubcategory.GITHUB: ProfileMapping(
        subcategory=QuestionSubcategory.GITHUB,
        primary_profile_key="github",
    ),
    QuestionSubcategory.PORTFOLIO: ProfileMapping(
        subcategory=QuestionSubcategory.PORTFOLIO,
        primary_profile_key="portfolio",
    ),
    QuestionSubcategory.RESUME: ProfileMapping(
        subcategory=QuestionSubcategory.RESUME,
        primary_profile_key="resume_path",
    ),
    QuestionSubcategory.COVER_LETTER: ProfileMapping(
        subcategory=QuestionSubcategory.COVER_LETTER,
        primary_profile_key="cover_letter",
    ),
    QuestionSubcategory.NOTICE_PERIOD_DAYS: ProfileMapping(
        subcategory=QuestionSubcategory.NOTICE_PERIOD_DAYS,
        primary_profile_key="notice_period_days",
    ),
    QuestionSubcategory.SERVING_NOTICE: ProfileMapping(
        subcategory=QuestionSubcategory.SERVING_NOTICE,
        primary_profile_key="serving_notice_period",
        transformer="bool_to_yes_no",
    ),
    QuestionSubcategory.AVAILABILITY_DATE: ProfileMapping(
        subcategory=QuestionSubcategory.AVAILABILITY_DATE,
        primary_profile_key="availability",
        transformer="availability_date",
    ),
    QuestionSubcategory.CURRENT_SALARY: ProfileMapping(
        subcategory=QuestionSubcategory.CURRENT_SALARY,
        primary_profile_key="current_ctc",
    ),
    QuestionSubcategory.EXPECTED_SALARY: ProfileMapping(
        subcategory=QuestionSubcategory.EXPECTED_SALARY,
        primary_profile_key="expected_ctc",
    ),
    QuestionSubcategory.WILLING_TO_RELOCATE: ProfileMapping(
        subcategory=QuestionSubcategory.WILLING_TO_RELOCATE,
        primary_profile_key="willing_to_relocate",
        transformer="bool_to_yes_no",
    ),
    QuestionSubcategory.REMOTE_WORK: ProfileMapping(
        subcategory=QuestionSubcategory.REMOTE_WORK,
        primary_profile_key="remote_work",
        transformer="bool_to_yes_no",
    ),
    QuestionSubcategory.REFERRAL_SOURCE: ProfileMapping(
        subcategory=QuestionSubcategory.REFERRAL_SOURCE,
        primary_profile_key="referral_source",
    ),
    QuestionSubcategory.REASON_FOR_APPLYING: ProfileMapping(
        subcategory=QuestionSubcategory.REASON_FOR_APPLYING,
        primary_profile_key="reason_for_applying",
    ),
}
