"""Pydantic schemas for Job Intelligence Engine.

Canonical data models for structured job understanding.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, ConfigDict


# ============================================================
# Enums
# ============================================================

class WorkMode(str, Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    FLEXIBLE = "flexible"
    UNKNOWN = "unknown"


class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


class SeniorityLevel(str, Enum):
    INTERNSHIP = "internship"
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    STAFF = "staff"
    PRINCIPAL = "principal"
    LEAD = "lead"
    MANAGER = "manager"
    DIRECTOR = "director"
    VP = "vp"
    C_LEVEL = "c_level"
    UNKNOWN = "unknown"


class JobFamily(str, Enum):
    SOFTWARE_ENGINEERING = "software_engineering"
    BACKEND_ENGINEERING = "backend_engineering"
    FRONTEND_ENGINEERING = "frontend_engineering"
    FULL_STACK_ENGINEERING = "full_stack_engineering"
    AI_ENGINEERING = "ai_engineering"
    ML_ENGINEERING = "ml_engineering"
    DATA_ENGINEERING = "data_engineering"
    DEVOPS_SRE = "devops_sre"
    CLOUD_ENGINEERING = "cloud_engineering"
    SECURITY_ENGINEERING = "security_engineering"
    MOBILE_DEVELOPMENT = "mobile_development"
    QA_TESTING = "qa_testing"
    PRODUCT_ENGINEERING = "product_engineering"
    TECHNICAL_SUPPORT = "technical_support"
    DATA_SCIENCE = "data_science"
    ENGINEERING_MANAGEMENT = "engineering_management"
    OTHER = "other"


class RemoteEligibility(str, Enum):
    WORLDWIDE = "worldwide"
    SPECIFIC_COUNTRIES = "specific_countries"
    SPECIFIC_REGION = "specific_region"
    SAME_COUNTRY = "same_country"
    SAME_TIMEZONE = "same_timezone"
    NOT_DISCLOSED = "not_disclosed"
    NOT_APPLICABLE = "not_applicable"


class SponsorshipStatus(str, Enum):
    EXPLICITLY_AVAILABLE = "explicitly_available"
    EXPLICITLY_UNAVAILABLE = "explicitly_unavailable"
    CASE_BY_CASE = "case_by_case"
    NOT_MENTIONED = "not_mentioned"
    UNKNOWN = "unknown"


class WorkAuthorizationRequirement(str, Enum):
    CITIZENSHIP_REQUIRED = "citizenship_required"
    PERMANENT_RESIDENCY_REQUIRED = "permanent_residency_required"
    WORK_PERMIT_REQUIRED = "work_permit_required"
    VISA_TRANSFER_ACCEPTED = "visa_transfer_accepted"
    ANY_AUTHORIZATION = "any_authorization"
    NOT_SPECIFIED = "not_specified"
    UNKNOWN = "unknown"


class ExtractionMethod(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


class EvidenceQuality(str, Enum):
    EXPLICIT = "explicit"
    INFERRED = "inferred"
    WEAK = "weak"


class RequirementClassification(str, Enum):
    MANDATORY = "mandatory"
    PREFERRED = "preferred"
    BONUS = "bonus"
    RESPONSIBILITY = "responsibility"
    BEHAVIORAL = "behavioral"
    DOMAIN_SPECIFIC = "domain_specific"


class RequirementPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NICE_TO_HAVE = "nice_to_have"


# ============================================================
# Evidence Models
# ============================================================

class ExtractedFact(BaseModel):
    """A single extracted fact with provenance."""
    model_config = ConfigDict(extra="forbid")

    field_name: str
    value: Any
    source_text: str
    source_section: Optional[str] = None
    source_url: Optional[str] = None
    extraction_method: ExtractionMethod
    confidence: float = Field(ge=0.0, le=1.0)
    quality: EvidenceQuality
    supporting_span: Optional[str] = None
    is_explicit: bool
    inferred_from: Optional[str] = None


class EvidenceBundle(BaseModel):
    """Collection of evidence for a compound field."""
    model_config = ConfigDict(extra="forbid")

    facts: list[ExtractedFact] = Field(default_factory=list)
    overall_confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    has_explicit: bool = False
    missing_fields: list[str] = Field(default_factory=list)

    def add_fact(self, fact: ExtractedFact) -> None:
        self.facts.append(fact)
        if fact.is_explicit:
            self.has_explicit = True
        if fact.confidence > self.overall_confidence:
            self.overall_confidence = fact.confidence


# ============================================================
# Company Information
# ============================================================

class CompanyInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = ""
    description: str = ""
    industry: str = ""
    website: str = ""
    location: str = ""
    size: str = ""
    source: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Location Information
# ============================================================

class JobLocation(BaseModel):
    """Job/work location (where the work is performed)."""
    model_config = ConfigDict(extra="forbid")

    country: str = ""
    state_region: str = ""
    city: str = ""
    work_mode: WorkMode = WorkMode.UNKNOWN
    remote_eligibility: RemoteEligibility = RemoteEligibility.NOT_DISCLOSED
    remote_geographic_scope: str = ""  # e.g., "US, Canada, EU"
    timezone_requirements: str = ""
    relocation_requirements: str = ""
    travel_requirements: str = ""
    onsite_attendance_requirements: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


class CandidateLocation(BaseModel):
    """Candidate's current location (separate from job location)."""
    model_config = ConfigDict(extra="forbid")

    country: str = ""
    state_region: str = ""
    city: str = ""
    postal_code: str = ""
    timezone: str = ""
    country_of_residence: str = ""
    permanent_residence: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Experience Requirements
# ============================================================

class ExperienceRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minimum_years: Optional[int] = None
    maximum_years: Optional[int] = None
    experience_description: str = ""
    required_professional_experience: str = ""
    preferred_professional_experience: str = ""
    relevant_technologies: list[str] = Field(default_factory=list)
    domain_experience: str = ""
    leadership_requirements: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Technical Requirements
# ============================================================

class SkillRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    required: bool = True
    years_experience: Optional[int] = None
    proficiency: str = ""  # e.g., "expert", "proficient", "familiar"
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


class TechnicalRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)
    required_programming_languages: list[SkillRequirement] = Field(default_factory=list)
    preferred_programming_languages: list[SkillRequirement] = Field(default_factory=list)
    frameworks: list[SkillRequirement] = Field(default_factory=list)
    databases: list[SkillRequirement] = Field(default_factory=list)
    cloud_platforms: list[SkillRequirement] = Field(default_factory=list)
    infrastructure: list[SkillRequirement] = Field(default_factory=list)
    devops: list[SkillRequirement] = Field(default_factory=list)
    architecture: list[SkillRequirement] = Field(default_factory=list)
    tools: list[SkillRequirement] = Field(default_factory=list)
    methodologies: list[SkillRequirement] = Field(default_factory=list)
    other_domain_skills: list[SkillRequirement] = Field(default_factory=list)

    def all_skills(self) -> list[SkillRequirement]:
        all_lists = [
            self.required_programming_languages,
            self.preferred_programming_languages,
            self.frameworks,
            self.databases,
            self.cloud_platforms,
            self.infrastructure,
            self.devops,
            self.architecture,
            self.tools,
            self.methodologies,
            self.other_domain_skills,
        ]
        result = []
        for lst in all_lists:
            result.extend(lst)
        return result

    def required_skills(self) -> list[SkillRequirement]:
        return [s for s in self.all_skills() if s.required]

    def preferred_skills(self) -> list[SkillRequirement]:
        return [s for s in self.all_skills() if not s.required]


# ============================================================
# Education Requirements
# ============================================================

class EducationRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    qualification: str = ""  # e.g., "Bachelor's", "Master's", "PhD"
    field_of_study: str = ""
    required: bool = True
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


class EducationRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minimum_qualification: str = ""
    preferred_qualification: str = ""
    relevant_degrees: list[EducationRequirement] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    other_requirements: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Legal and Employment Eligibility
# ============================================================

class LegalEligibility(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sponsorship_status: SponsorshipStatus = SponsorshipStatus.UNKNOWN
    sponsorship_details: str = ""
    work_authorization_requirements: list[WorkAuthorizationRequirement] = Field(default_factory=list)
    citizenship_restrictions: str = ""
    residency_restrictions: str = ""
    visa_transfer_requirements: str = ""
    geographic_hiring_restrictions: str = ""
    export_control_restrictions: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Compensation and Benefits
# ============================================================

class Compensation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    minimum_salary: Optional[float] = None
    maximum_salary: Optional[float] = None
    currency: str = "USD"
    compensation_period: str = "yearly"  # yearly, monthly, hourly
    bonus: str = ""
    equity: str = ""
    benefits: list[str] = Field(default_factory=list)
    other_details: str = ""
    evidence: EvidenceBundle = Field(default_factory=EvidenceBundle)


# ============================================================
# Job Classification Output
# ============================================================

class JobClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_family: JobFamily = JobFamily.OTHER
    technical_specialization: str = ""
    seniority: SeniorityLevel = SeniorityLevel.UNKNOWN
    employment_type: EmploymentType = EmploymentType.UNKNOWN
    domain: str = ""
    work_arrangement: WorkMode = WorkMode.UNKNOWN
    experience_level: str = ""
    technical_skill_level: str = ""
    geographic_restrictions: str = ""
    eligibility_restrictions: str = ""
    required_vs_preferred_skills: dict[str, list[str]] = Field(default_factory=dict)
    role_relevance_score: Optional[float] = None
    seniority_relevance_score: Optional[float] = None
    employment_type_compatibility: Optional[bool] = None
    location_compatibility: Optional[bool] = None
    candidate_country_eligibility: str = ""
    potential_disqualifiers: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    quality_warnings: list[str] = Field(default_factory=list)
    is_test_job: bool = False
    is_placeholder: bool = False
    is_duplicate: bool = False
    suspicious_indicators: list[str] = Field(default_factory=list)


# ============================================================
# JD Intelligence — Detailed Analysis for Resume Generation
# ============================================================

class JobRequirement(BaseModel):
    """Individual job requirement with classification and priority."""
    model_config = ConfigDict(extra="forbid")

    requirement_id: str
    description: str
    category: str  # "technical", "responsibility", "behavioral", "domain", "education", "experience"
    classification: RequirementClassification = RequirementClassification.MANDATORY
    priority: RequirementPriority = RequirementPriority.MEDIUM
    mandatory: bool = True
    keywords: list[str] = Field(default_factory=list)
    evidence_text: str = ""  # Source text from JD
    source_section: str = ""  # Section of JD where found


class JobAnalysis(BaseModel):
    """Complete JD analysis output for resume generation."""
    model_config = ConfigDict(extra="forbid")

    job_id: str
    company: str
    title: str
    role_family: str
    seniority: Optional[str] = None
    responsibilities: list[str] = Field(default_factory=list)
    requirements: list[JobRequirement] = Field(default_factory=list)
    primary_technologies: list[str] = Field(default_factory=list)
    secondary_technologies: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    behavioral_requirements: list[str] = Field(default_factory=list)
    domain_requirements: list[str] = Field(default_factory=list)
    jd_keywords: list[str] = Field(default_factory=list)

    # Original context reference
    job_context: Optional["JobContext"] = None


# ============================================================
# Main Job Context
# ============================================================

class JobContext(BaseModel):
    """Complete structured understanding of a job posting."""
    model_config = ConfigDict(extra="forbid")

    # Identification
    job_id: str = ""
    job_url: str = ""
    source_board: str = ""
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    # Company
    company: CompanyInfo = Field(default_factory=CompanyInfo)

    # Role
    title: str = ""
    normalized_title: str = ""
    department: str = ""
    job_category: str = ""
    job_family: JobFamily = JobFamily.OTHER

    # Description
    description: str = ""
    responsibilities: str = ""
    qualifications: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)

    # Structured components
    location: JobLocation = Field(default_factory=JobLocation)
    experience: ExperienceRequirements = Field(default_factory=ExperienceRequirements)
    technical: TechnicalRequirements = Field(default_factory=TechnicalRequirements)
    education: EducationRequirements = Field(default_factory=EducationRequirements)
    legal: LegalEligibility = Field(default_factory=LegalEligibility)
    compensation: Compensation = Field(default_factory=Compensation)

    # Employment details
    employment_type: EmploymentType = EmploymentType.UNKNOWN
    seniority: SeniorityLevel = SeniorityLevel.UNKNOWN
    work_mode: WorkMode = WorkMode.UNKNOWN

    # Metadata
    raw_description: str = ""
    extraction_method: ExtractionMethod = ExtractionMethod.HYBRID
    extraction_confidence: float = 0.0
    completeness: str = "unknown"  # complete, partial, minimal
    warnings: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)

    # Classification (populated by job_classifier)
    classification: Optional[JobClassification] = None

    def to_summary_dict(self) -> dict:
        """Convert to a summary dict for reporting."""
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company.name,
            "job_family": self.job_family.value if self.job_family else None,
            "seniority": self.seniority.value if self.seniority else None,
            "work_mode": self.work_mode.value if self.work_mode else None,
            "location": {
                "country": self.location.country,
                "city": self.location.city,
                "work_mode": self.location.work_mode.value,
            },
            "required_skills": [s.name for s in self.technical.required_skills()],
            "preferred_skills": [s.name for s in self.technical.preferred_skills()],
            "sponsorship": self.legal.sponsorship_status.value,
            "extraction_confidence": self.extraction_confidence,
            "completeness": self.completeness,
            "warnings": self.warnings,
        }
