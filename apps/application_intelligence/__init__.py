"""Application Intelligence Engine - Job & Question Intelligence for JobAgent.

This package provides:
- Job Intelligence: JD extraction, normalization, classification
- Question Intelligence: Form question extraction, normalization, classification

Milestone 1: JD Extraction + Job Classification + Question Extraction/Classification
"""

from apps.application_intelligence.context.schemas import (
    JobContext,
    CompanyInfo,
    JobLocation,
    ExperienceRequirements,
    TechnicalRequirements,
    EducationRequirements,
    LegalEligibility,
    Compensation,
    JobClassification,
    WorkMode,
    EmploymentType,
    SeniorityLevel,
    JobFamily,
    SponsorshipStatus,
    ExtractionMethod,
)

from apps.application_intelligence.questions.schemas import (
    ExtractedQuestion,
    QuestionSet,
    QuestionCategory,
    QuestionSubcategory,
    QuestionCriticality,
    AnswerType,
    QuestionSource,
)

__version__ = "1.0.0"
__all__ = [
    # Context schemas
    "JobContext",
    "CompanyInfo",
    "JobLocation",
    "ExperienceRequirements",
    "TechnicalRequirements",
    "EducationRequirements",
    "LegalEligibility",
    "Compensation",
    "JobClassification",
    "WorkMode",
    "EmploymentType",
    "SeniorityLevel",
    "JobFamily",
    "SponsorshipStatus",
    "ExtractionMethod",
    # Question schemas
    "ExtractedQuestion",
    "QuestionSet",
    "QuestionCategory",
    "QuestionSubcategory",
    "QuestionCriticality",
    "AnswerType",
    "QuestionSource",
]