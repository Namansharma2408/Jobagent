from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass(frozen=True)
class ConceptSpec:
    canonical_id: str
    name: str
    category: str
    description: str
    value_type: str
    answer_scope: str
    source_type: str
    source_key: str
    confidence: float
    matchers: tuple[str, ...]
    parameters: tuple[str, ...] = ()
    parameter_extractors: dict = field(default_factory=dict)


def _m(*patterns: str) -> tuple[str, ...]:
    return tuple(patterns)


IGNORE_RULES: list[dict] = [
    {"pattern": r"^(email address|email)$", "reason": "handled_by_dedicated_prefill"},
    {"pattern": r"^(phone country code)$", "reason": "handled_by_dedicated_prefill"},
    {"pattern": r"^(mobile phone number|phone)$", "reason": "handled_by_dedicated_prefill"},
    {"pattern": r"^(first name)$", "reason": "handled_by_dedicated_prefill"},
    {"pattern": r"^(last name)$", "reason": "handled_by_dedicated_prefill"},
    {"pattern": r"(password|passphrase)", "reason": "handled_by_credential_prefill"},
]

NOISE_RULES: list[dict] = [
    {"pattern": r"^likert\b", "reason": "form_scale_artifact"},
    {"pattern": r"^interview.?duration", "reason": "form_artifact"},
    {"pattern": r"^additional details", "reason": "embedded_section_artifact"},
    {"pattern": r"square root", "reason": "screening_puzzle"},
]

COMPANY_SPECIFIC_RULES: list[dict] = [
    {"pattern": r"^precisely is empowering", "reason": "company_specific_screening_text"},
]

JOB_SPECIFIC_PATTERNS: tuple[str, ...] = (
    r"^describe your experience taking over",
)

DISPOSITION_UNIQUE_RULES: list[dict] = [
    {"pattern": r"^choose an interview slot", "reason": "scheduling_logistics",
     "category": "OTHER", "value_type": "DATE"},
]


def _skill_extractor(raw_norm: str) -> dict:
    pats = [
        r"how many years of hands.?on experience do you have in (.+?)(?:\s*$)",
        r"how many years of hands.?on experience do you have with (.+?)(?:\s*$)",
        r"how many years of (.+?) experience\b",
        r"how many years of (.+?) exp\b",
        r"exp you are having as a (.+?)$",
        r"how may experience do you have in (.+?)$",
        r"describe your experience with (.+?)[,.]?$",
        r"describe your hands.?on experience working with (.+?)[,.]?$",
        r"do you have experience working in (.+?)[?]?$",
    ]
    for p in pats:
        m = re.search(p, raw_norm)
        if m:
            return {"skill": m.group(1).strip()}
    return {}


def _generic_skill(raw_norm: str) -> Optional[dict]:
    return None if raw_norm.startswith("overall") else _skill_extractor(raw_norm)


CONCEPTS: tuple[ConceptSpec, ...] = (
    ConceptSpec(
        canonical_id="skill_experience",
        name="Skill Experience",
        category="EXPERIENCE",
        description="Years of hands-on experience with a specific technology, domain, or tool.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="skill_experience_years",
        confidence=0.9,
        matchers=_m(
            r"how many years of .+ experience",
            r"how many years of .+ exp\b",
            r"how many years of hands.?on experience",
            r"how many years of hands on experience",
            r"how many experience do you have in",
            r"how ma[ny]+ experience do you have in",
            r"experience you are having as a",
            r"years of eperience",
            r"describe your experience with .+",
            r"describe your hands.?on experience working with .+",
            r"do you have experience working in .+",
        ),
        parameters=("skill",),
        parameter_extractors={},
    ),
    ConceptSpec(
        canonical_id="overall_experience_years",
        name="Overall Experience Years",
        category="EXPERIENCE",
        description="Total professional experience in years.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="experience_years",
        confidence=0.95,
        matchers=_m(
            r"overall years of experience",
            r"how many years of it experience",
            r"total additional months of experience",
        ),
    ),
    ConceptSpec(
        canonical_id="current_location",
        name="Current Location",
        category="LOCATION",
        description="Candidate's current place of residence.",
        value_type="LOCATION",
        answer_scope="PROFILE",
        source_type="PROFILE_DERIVED",
        source_key="current_location",
        confidence=0.98,
        matchers=_m(r"current location", r"where are you (currently )?(based|located)", r"what city do you live in"),
    ),
    ConceptSpec(
        canonical_id="current_country",
        name="Current Country",
        category="LOCATION",
        description="Candidate's current country of residence.",
        value_type="TEXT",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="current_country",
        confidence=0.9,
        matchers=_m(r"^country$"),
    ),
    ConceptSpec(
        canonical_id="work_authorization",
        name="Work Authorization",
        category="WORK_AUTHORIZATION",
        description="Whether the candidate is legally authorized to work in the target country (e.g. US) without current/future sponsorship.",
        value_type="BOOLEAN",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="work_authorized",
        confidence=0.95,
        matchers=_m(r"authorized to work in the united states", r"legally authorized to work"),
    ),
    ConceptSpec(
        canonical_id="sponsorship_requirement",
        name="Sponsorship Requirement",
        category="SPONSORSHIP",
        description="Whether the candidate requires visa sponsorship now or in the future.",
        value_type="BOOLEAN",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="sponsorship_required",
        confidence=0.9,
        matchers=_m(r"sponsorship"),
    ),
    ConceptSpec(
        canonical_id="serving_notice_period",
        name="Serving Notice Period",
        category="AVAILABILITY",
        description="Whether the candidate is currently serving their notice period.",
        value_type="BOOLEAN",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="serving_notice_period",
        confidence=0.95,
        matchers=_m(r"serving your notice period", r"serving notice period"),
    ),
    ConceptSpec(
        canonical_id="earliest_start_days",
        name="Earliest Start (Days)",
        category="AVAILABILITY",
        description="How soon the candidate can start, expressed in days.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_DERIVED",
        source_key="earliest_start_days",
        confidence=0.85,
        matchers=_m(
            r"how soon you can join",
            r"how soon can you join",
            r"how soon you can join us",
            r"when can you start the new project",
            r"when can you start",
        ),
    ),
    ConceptSpec(
        canonical_id="internship_duration",
        name="Internship Duration",
        category="AVAILABILITY",
        description="Available internship duration in months.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="availability",
        confidence=0.8,
        matchers=_m(r"available internship duration"),
    ),
    ConceptSpec(
        canonical_id="weekly_availability",
        name="Weekly Availability",
        category="AVAILABILITY",
        description="Consistent weekly working hours the candidate can commit.",
        value_type="TEXT",
        answer_scope="UNIQUE",
        source_type="USER_INPUT_REQUIRED",
        source_key="weekly_availability",
        confidence=0.85,
        matchers=_m(r"what four hour block can you consistently work"),
    ),
    ConceptSpec(
        canonical_id="expected_salary",
        name="Expected Salary",
        category="COMPENSATION",
        description="Expected annual compensation.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="expected_ctc",
        confidence=0.9,
        matchers=_m(r"ctc requirement", r"expected annual ctc", r"whats your ectc", r"expected annual ctc in lpa"),
    ),
    ConceptSpec(
        canonical_id="current_salary",
        name="Current Salary",
        category="COMPENSATION",
        description="Current annual compensation.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="current_ctc",
        confidence=0.9,
        matchers=_m(r"current annual ctc", r"whats your cctc", r"current ctc"),
    ),
    ConceptSpec(
        canonical_id="expected_monthly_salary",
        name="Expected Monthly Salary",
        category="COMPENSATION",
        description="Expected monthly compensation for a specific project or hours-per-week arrangement.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_DERIVED",
        source_key="expected_monthly_salary",
        confidence=0.75,
        matchers=_m(r"expected monthly pay", r"expected monthly rate", r"expected monthly salary"),
    ),
    ConceptSpec(
        canonical_id="expected_hourly_rate",
        name="Expected Hourly Rate",
        category="COMPENSATION",
        description="Expected hourly compensation.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="expected_hourly_rate",
        confidence=0.9,
        matchers=_m(r"expected hourly rate"),
    ),
    ConceptSpec(
        canonical_id="graduation_year",
        name="Graduation Year",
        category="EDUCATION",
        description="Candidate's graduation or passout year.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="graduation_year",
        confidence=0.95,
        matchers=_m(r"^passout year$", r"graduation year"),
    ),
    ConceptSpec(
        canonical_id="self_rating",
        name="Skill Self Rating",
        category="SKILLS",
        description="Candidate's self-assessed proficiency rating for a skill on a numeric scale.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="USER_INPUT_REQUIRED",
        source_key="self_rating",
        confidence=0.8,
        matchers=_m(
            r"on a scale of 1 10 how would you rate your expertise in",
            r"rate your coding skills out of 5",
            r"rate yourself out of 5 in",
            r"rate yourself on",
            r"rate yourself out of 5",
        ),
        parameters=("skill",),
    ),
    ConceptSpec(
        canonical_id="language_proficiency",
        name="Language Proficiency",
        category="PERSONAL",
        description="Proficiency level in a specific language.",
        value_type="ENUM",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="languages",
        confidence=0.85,
        matchers=_m(r"level of proficiency in", r"rate your english speaking skills", r"quel est votre niveau"),
        parameters=("language",),
    ),
    ConceptSpec(
        canonical_id="projects_built",
        name="Projects Built",
        category="EXPERIENCE",
        description="Number of fullstack web applications built.",
        value_type="NUMBER",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="projects",
        confidence=0.7,
        matchers=_m(r"how many fullstack web applications have you built", r"how many projects from scratch"),
    ),
    ConceptSpec(
        canonical_id="worked_technologies",
        name="Worked Technologies",
        category="SKILLS",
        description="Technologies the candidate has worked with.",
        value_type="MULTI_ENUM",
        answer_scope="PROFILE",
        source_type="PROFILE_FIELD",
        source_key="skills",
        confidence=0.6,
        matchers=_m(r"which cybersecurity technologies have you worked with"),
    ),
    ConceptSpec(
        canonical_id="ai_deployment_experience",
        name="AI Deployment Experience",
        category="EXPERIENCE",
        description="Experience deploying AI-powered full-stack applications to cloud.",
        value_type="BOOLEAN",
        answer_scope="JOB_SPECIFIC",
        source_type="USER_INPUT_REQUIRED",
        source_key="ai_deployment_experience",
        confidence=0.7,
        matchers=_m(r"have you deployed any ai powered full stack applications"),
    ),
    ConceptSpec(
        canonical_id="industries_supported",
        name="Industries Supported",
        category="EXPERIENCE",
        description="Industries the candidate has supported as a software engineer.",
        value_type="LIST",
        answer_scope="UNIQUE",
        source_type="USER_INPUT_REQUIRED",
        source_key="industries_supported",
        confidence=0.75,
        matchers=_m(r"which industries have you supported"),
    ),
)

EXTRA_ALIASES: dict[str, list[str]] = {
    "current_location": ["where are you currently based", "where are you located", "what city do you live in", "current city"],
    "overall_experience_years": ["how many years of experience do you have", "total experience"],
    "earliest_start_days": ["when can you join", "notice period when can you start"],
    "expected_salary": ["expected ctc", "salary expectation"],
    "current_salary": ["current ctc", "current compensation"],
    "graduation_year": ["year of graduation", "passout year"],
    "work_authorization": ["are you authorized to work in the us", "work authorization"],
    "skill_experience": ["how many years of experience with", "years of experience in"],
}

DO_NOT_MERGE = (
    {
        "concept_a": "notice_period_days",
        "concept_b": "earliest_start_days",
        "reason": "Related but not guaranteed to represent identical facts.",
    },
    {
        "concept_a": "overall_experience_years",
        "concept_b": "skill_experience",
        "reason": "Skill-specific experience must not collapse into total experience.",
    },
    {
        "concept_a": "current_salary",
        "concept_b": "expected_salary",
        "reason": "Current and expected compensation are distinct facts.",
    },
    {
        "concept_a": "current_location",
        "concept_b": "current_country",
        "reason": "A country alone does not guarantee the full current location.",
    },
    {
        "concept_a": "serving_notice_period",
        "concept_b": "earliest_start_days",
        "reason": "A notice-period flag does not determine a start date.",
    },
)
