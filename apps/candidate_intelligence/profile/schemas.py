"""Candidate Intelligence — Profile Schemas.

Canonical Pydantic models for structured candidate information.
All facts traceable to evidence sources.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, ConfigDict, EmailStr


# ============================================================
# Enums
# ============================================================

class ExperienceType(str, Enum):
    """Type of experience — MUST be distinguished."""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    FREELANCE = "freelance"
    ACADEMIC = "academic"
    PERSONAL_PROJECT = "personal_project"
    VOLUNTEER = "volunteer"
    UNKNOWN = "unknown"


class EmploymentStatus(str, Enum):
    CURRENT = "current"
    ENDED = "ended"
    PAUSED = "paused"


class WorkModePreference(str, Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    FLEXIBLE = "flexible"
    NO_PREFERENCE = "no_preference"


class WorkAuthorizationStatus(str, Enum):
    AUTHORIZED = "authorized"
    REQUIRES_SPONSORSHIP = "requires_sponsorship"
    PENDING = "pending"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class SkillProficiency(str, Enum):
    EXPERT = "expert"
    PROFICIENT = "proficient"
    FAMILIAR = "familiar"
    BEGINNER = "beginner"
    UNKNOWN = "unknown"


class EvidenceSource(str, Enum):
    PROFILE_JSON = "profile_json"
    FACTS_DB = "facts_db"
    KNOWLEDGE_BASE = "knowledge_base"
    CV_PARSE = "cv_parse"
    USER_INPUT = "user_input"
    LLM_INFERRED = "llm_inferred"
    DERIVED = "derived"


class VerificationStatus(str, Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    CV_SUPPORTED = "cv_supported"
    CONFLICT = "conflict"
    UNKNOWN = "unknown"


# ============================================================
# Core Models
# ============================================================

class LocationInfo(BaseModel):
    """Geographic location with explicit separation of current vs permanent vs birth."""
    model_config = ConfigDict(extra="forbid")

    # Current residence (where candidate lives NOW)
    current_city: str = ""
    current_state: str = ""
    current_country: str = ""
    current_postal_code: str = ""
    timezone: str = ""

    # Permanent address (legal domicile)
    permanent_city: str = ""
    permanent_state: str = ""
    permanent_country: str = ""
    permanent_postal_code: str = ""
    permanent_address_line: str = ""

    # College/university location (NOT current residence)
    college_city: str = ""
    college_state: str = ""
    college_country: str = ""

    # Birth location
    birth_city: str = ""
    birth_state: str = ""
    birth_country: str = ""

    # Preferences
    willing_to_relocate: bool = True
    preferred_locations: list[str] = Field(default_factory=list)
    remote_preference: WorkModePreference = WorkModePreference.REMOTE


class ContactInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Optional[EmailStr] = None
    phone: str = ""
    phone_country_code: str = "+91"
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    personal_website: str = ""
    resume_path: str = ""
    resume_link: str = ""


class IdentityInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = ""
    last_name: str = ""
    full_name: str = ""  # Computed if not provided
    preferred_name: str = ""
    date_of_birth: Optional[date] = None
    nationality: str = ""
    citizenship: str = ""
    gender: Optional[str] = None
    pronouns: Optional[str] = None


class EducationRecord(BaseModel):
    """Single education entry — each stored independently."""
    model_config = ConfigDict(extra="forbid")

    # Identification
    education_id: str = ""  # Stable ID: "edu_iit_bhilai_btech"

    # Core
    qualification: str = ""  # "Bachelor of Technology"
    degree: str = ""  # "Bachelor of Technology in Computer Science and Engineering"
    field_of_study: str = ""
    institution: str = ""
    institution_short: str = ""
    institution_location: str = ""

    # Dates
    start_date: Optional[date] = None
    completion_date: Optional[date] = None
    expected_graduation_date: Optional[date] = None
    graduation_year: Optional[int] = None

    # Status
    currently_enrolled: bool = False
    completion_status: str = ""  # "completed", "in_progress", "discontinued"

    # Grades
    cgpa: Optional[float] = None
    cgpa_scale: Optional[float] = None
    percentage: Optional[float] = None

    # Evidence
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_reference: str = ""

    # School-level (10th/12th)
    tenth_board: str = ""
    tenth_percentage: Optional[float] = None
    tenth_school: str = ""
    twelfth_board: str = ""
    twelfth_percentage: Optional[float] = None
    twelfth_school: str = ""

    # Gaps
    gap_years: Optional[float] = None
    gap_reason: str = ""


class EmploymentRecord(BaseModel):
    """Single employment/experience entry with explicit type classification."""
    model_config = ConfigDict(extra="forbid")

    # Identification
    experience_id: str = ""  # Stable ID: "emp_ecera_sde", "intern_iit_bhilai"

    # Core
    company: str = ""
    role: str = ""
    experience_type: ExperienceType = ExperienceType.UNKNOWN
    employment_status: EmploymentStatus = EmploymentStatus.ENDED

    # Dates
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool = False

    # Details
    location: str = ""  # Work location (city, country, or "Remote")
    work_mode: WorkModePreference = WorkModePreference.ONSITE
    team: str = ""
    reporting_to: str = ""

    # Responsibilities & achievements
    responsibilities: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    verified_metrics: dict[str, Any] = Field(default_factory=dict)  # Quantified outcomes

    # Projects within this employment
    project_ids: list[str] = Field(default_factory=list)  # References to ProjectRecord

    # Evidence
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_reference: str = ""

    # Computed
    duration_months: Optional[int] = None  # Calculated from dates
    overlap_with_previous: bool = False  # Flag for overlapping periods


class ProjectRecord(BaseModel):
    """Detailed project record with atomic evidence."""
    model_config = ConfigDict(extra="forbid")

    project_id: str = ""
    name: str = ""
    description: str = ""

    # Classification
    project_type: ExperienceType = ExperienceType.PERSONAL_PROJECT
    domain: str = ""  # "automation_engineering", "ai_ml", "full_stack", etc.

    # Dates
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_ongoing: bool = False

    # Technical details
    problem_statement: str = ""
    architecture: str = ""
    technologies: list[str] = Field(default_factory=list)
    my_contribution: str = ""  # Individual ownership
    team_size: Optional[int] = None
    my_role: str = ""  # "Solo developer", "Backend lead", "Team member"

    # Outcomes
    outcomes: list[str] = Field(default_factory=list)
    verified_metrics: dict[str, Any] = Field(default_factory=dict)
    users_served: Optional[int] = None
    performance_improvements: dict[str, Any] = Field(default_factory=dict)

    # Links
    github_url: str = ""
    live_url: str = ""
    demo_url: str = ""

    # Evidence
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    approval_status: str = "pending"  # "approved", "pending", "rejected"

    # Experience linkage
    employment_id: str = ""  # If part of employment


class SkillRecord(BaseModel):
    """Skill with experience tracking and evidence."""
    model_config = ConfigDict(extra="forbid")

    skill_id: str = ""
    name: str = ""
    category: str = ""  # "programming_language", "framework", "database", "cloud", etc.

    # Experience
    years_experience: Optional[float] = None
    proficiency: SkillProficiency = SkillProficiency.UNKNOWN
    last_used: Optional[date] = None

    # Evidence linkage
    evidence_ids: list[str] = Field(default_factory=list)  # Project/employment IDs
    project_examples: list[str] = Field(default_factory=list)

    # Source
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED

    # Distinction: professional vs project vs academic
    professional_years: Optional[float] = None
    project_years: Optional[float] = None
    academic_years: Optional[float] = None


class AchievementRecord(BaseModel):
    """Verifiable achievement with evidence."""
    model_config = ConfigDict(extra="forbid")

    achievement_id: str = ""
    title: str = ""
    description: str = ""
    category: str = ""  # "award", "certification", "publication", "competition", "leadership"

    date: Optional[date] = None
    issuer: str = ""
    verification_url: str = ""

    # Evidence
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    evidence_ids: list[str] = Field(default_factory=list)


class WorkAuthorizationRecord(BaseModel):
    """Work authorization by country — kept distinct."""
    model_config = ConfigDict(extra="forbid")

    country: str = ""
    citizenship: str = ""
    authorization_status: WorkAuthorizationStatus = WorkAuthorizationStatus.UNKNOWN
    current_visa_type: str = ""
    visa_expiry: Optional[date] = None
    sponsorship_required: bool = False
    sponsorship_details: str = ""
    permanent_residency: bool = False
    source: EvidenceSource = EvidenceSource.PROFILE_JSON
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    last_verified: Optional[datetime] = None


class PreferencesRecord(BaseModel):
    """Candidate preferences for job matching."""
    model_config = ConfigDict(extra="forbid")

    # Work arrangement
    remote_preference: WorkModePreference = WorkModePreference.REMOTE
    hybrid_preference: WorkModePreference = WorkModePreference.NO_PREFERENCE
    onsite_preference: WorkModePreference = WorkModePreference.NO_PREFERENCE
    willing_to_relocate: bool = True
    willing_to_travel: bool = True
    preferred_locations: list[str] = Field(default_factory=list)
    timezone_flexible: bool = True
    preferred_timezone: str = ""

    # Employment
    preferred_job_types: list[str] = Field(default_factory=list)  # "full_time", "contract", etc.
    employment_types: list[str] = Field(default_factory=list)
    desired_job_titles: list[str] = Field(default_factory=list)
    preferred_industries: list[str] = Field(default_factory=list)
    company_size_preference: str = ""  # "startup", "mid", "large", "any"
    preferred_team_department: str = ""

    # Compensation
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    expected_hourly_rate: Optional[float] = None
    currency: str = "INR"
    salary_negotiable: bool = True
    salary_period: str = "yearly"

    # Availability
    notice_period_days: int = 0
    serving_notice_period: bool = False
    available_immediately: bool = True
    earliest_start: Optional[date] = None

    # Job search
    actively_looking: bool = True
    open_to_opportunities: bool = True
    job_search_reason: str = ""

    # Application
    confirm_accuracy: bool = True
    marketing_communications: bool = False
    decline_demographics: bool = False


class ApplicationPreferencesRecord(BaseModel):
    """Preferences specific to application flow."""
    model_config = ConfigDict(extra="forbid")

    work_authorization_country: str = "India"
    requires_sponsorship: bool = False
    willing_to_relocate: bool = True
    salary_expectation: dict = Field(default_factory=dict)
    confirm_information_accuracy: bool = True
    marketing_communications: bool = False
    job_source: str = ""
    employee_referral: bool = False
    interest_level: int = 3
    interview_duration_minutes: int = 45
    decline_demographic_questions: bool = False


# ============================================================
# Versioned Profile Records
# ============================================================

class ProfileVersion(BaseModel):
    """A versioned snapshot of a candidate profile."""
    model_config = ConfigDict(extra="forbid")

    version_id: str  # e.g., "v20261105_001"
    profile: CandidateProfile
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    generator: str = "profile_loader"  # Who/what generated this version
    description: str = ""  # e.g., "Initial import", "PDF ingestion v2"
    changes_from_previous: list[str] = Field(default_factory=list)  # Summarized changes
    evidence_count: int = 0  # Number of evidence records supporting this version


# ============================================================
# Main Profile
# ============================================================

class CandidateProfile(BaseModel):
    """Complete candidate profile — authoritative source of truth."""
    model_config = ConfigDict(extra="forbid")

    # Metadata
    profile_id: str = "default"
    schema_version: str = "1.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_verified_at: Optional[datetime] = None
    version_history: list[ProfileVersion] = Field(default_factory=list)  # Immutable snapshots

    # Current active version index
    current_version_index: int = 0

    # Core sections
    identity: IdentityInfo
    contact: ContactInfo
    location: LocationInfo
    education: list[EducationRecord] = Field(default_factory=list)
    employment: list[EmploymentRecord] = Field(default_factory=list)
    projects: list[ProjectRecord] = Field(default_factory=list)
    skills: list[SkillRecord] = Field(default_factory=list)
    achievements: list[AchievementRecord] = Field(default_factory=list)
    work_authorization: list[WorkAuthorizationRecord] = Field(default_factory=list)
    preferences: PreferencesRecord = Field(default_factory=PreferencesRecord)
    application_preferences: ApplicationPreferencesRecord = Field(default_factory=ApplicationPreferencesRecord)

    # Conflicts tracking
    known_conflicts: list[dict] = Field(default_factory=list)

    def get_current_employment(self) -> Optional[EmploymentRecord]:
        for emp in self.employment:
            if emp.is_current or emp.employment_status == EmploymentStatus.CURRENT:
                return emp
        return None

    def get_total_professional_experience_months(self) -> int:
        """Calculate non-overlapping professional experience in months."""
        total = 0
        for emp in self.employment:
            if emp.experience_type in (ExperienceType.FULL_TIME, ExperienceType.PART_TIME, ExperienceType.CONTRACT):
                if emp.duration_months:
                    total += emp.duration_months
        return total

    def get_skill_professional_years(self, skill_name: str) -> Optional[float]:
        """Get professional (not project/academic) years for a skill."""
        for skill in self.skills:
            if skill.name.lower() == skill_name.lower():
                return skill.professional_years
        return None

    def get_work_authorization(self, country: str) -> Optional[WorkAuthorizationRecord]:
        for wa in self.work_authorization:
            if wa.country.lower() == country.lower():
                return wa
        return None

    def add_version(self, version: ProfileVersion) -> None:
        """Add a new profile version, maintaining max 100 versions."""
        self.version_history.append(version)
        # Keep only last 100 versions to avoid unbounded growth
        if len(self.version_history) > 100:
            self.version_history = self.version_history[-100:]
        # Update current version index to point to the latest version
        self.current_version_index = len(self.version_history) - 1

    def get_current_version(self) -> Optional[ProfileVersion]:
        """Get the current active profile version."""
        if self.version_history:
            return self.version_history[self.current_version_index]
        return None

    def previous_version(self) -> Optional[ProfileVersion]:
        """Get the previous profile version."""
        if len(self.version_history) >= 2 and self.current_version_index > 0:
            return self.version_history[self.current_version_index - 1]
        return None

    def set_current_version(self, index: int) -> None:
        """Set the current active version index."""
        if 0 <= index < len(self.version_history):
            self.current_version_index = index


# ============================================================
# Experience Calculation Result
# ============================================================

class ExperienceCalculation(BaseModel):
    """Deterministic experience calculation with breakdown."""
    model_config = ConfigDict(extra="forbid")

    total_calendar_months: int = 0
    total_calendar_years: float = 0.0

    # By type
    full_time_months: int = 0
    part_time_months: int = 0
    contract_months: int = 0
    internship_months: int = 0
    freelance_months: int = 0
    academic_months: int = 0
    personal_project_months: int = 0

    # Professional equivalent (full-time + part-time prorated + contract)
    professional_equivalent_months: int = 0
    professional_equivalent_years: float = 0.0

    # Skill-specific
    skill_experience: dict[str, dict] = Field(default_factory=dict)

    # Overlaps
    overlapping_periods: list[dict] = Field(default_factory=list)

    # Gaps
    career_gaps: list[dict] = Field(default_factory=list)

    # Uncertainty
    estimated: bool = False
    unknown_periods: list[str] = Field(default_factory=list)
    confidence: float = 1.0

    calculation_details: str = ""
    calculated_at: datetime = Field(default_factory=datetime.utcnow)
