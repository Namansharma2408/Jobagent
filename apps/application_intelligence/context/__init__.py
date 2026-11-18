"""Job Intelligence Engine - Job Description extraction, normalization, and classification."""

from apps.application_intelligence.context.schemas import (
    JobContext,
    CompanyInfo,
    JobLocation,
    ExperienceRequirements,
    TechnicalRequirements,
    SkillRequirement,
    EducationRequirements,
    LegalEligibility,
    Compensation,
    JobClassification,
    WorkMode,
    EmploymentType,
    SeniorityLevel,
    JobFamily,
    SponsorshipStatus,
    WorkAuthorizationRequirement,
    ExtractionMethod,
    EvidenceBundle,
    ExtractedFact,
)

from apps.application_intelligence.context.parser import (
    extract_all_deterministic,
    extract_salary,
    extract_experience_years,
    extract_work_mode,
    extract_employment_type,
    extract_sponsorship,
    extract_work_authorization,
    extract_location,
    extract_seniority,
    extract_job_family,
    extract_skills,
    extract_education,
    split_into_sections,
    merge_facts_into_bundles,
    ExtractedFact as ParserExtractedFact,
)

from apps.application_intelligence.context.jd_extractor import (
    JDExporter,
    ExtractionResult,
    extract_job_context,
)

from apps.application_intelligence.context.job_normalizer import (
    JobNormalizer,
    NormalizationResult,
    normalize_job_context,
)

from apps.application_intelligence.context.job_classifier import (
    JobClassifier,
    ClassificationResult,
    classify_job,
)

__all__ = [
    # Schemas
    "JobContext",
    "CompanyInfo",
    "JobLocation",
    "ExperienceRequirements",
    "TechnicalRequirements",
    "SkillRequirement",
    "EducationRequirements",
    "LegalEligibility",
    "Compensation",
    "JobClassification",
    "WorkMode",
    "EmploymentType",
    "SeniorityLevel",
    "JobFamily",
    "SponsorshipStatus",
    "WorkAuthorizationRequirement",
    "ExtractionMethod",
    "EvidenceBundle",
    "ExtractedFact",
    # Parser
    "extract_all_deterministic",
    "extract_salary",
    "extract_experience_years",
    "extract_work_mode",
    "extract_employment_type",
    "extract_sponsorship",
    "extract_work_authorization",
    "extract_location",
    "extract_seniority",
    "extract_job_family",
    "extract_skills",
    "extract_education",
    "split_into_sections",
    "merge_facts_into_bundles",
    "ParserExtractedFact",
    # JD Extractor
    "JDExporter",
    "ExtractionResult",
    "extract_job_context",
    # Normalizer
    "JobNormalizer",
    "NormalizationResult",
    "normalize_job_context",
    # Classifier
    "JobClassifier",
    "ClassificationResult",
    "classify_job",
]