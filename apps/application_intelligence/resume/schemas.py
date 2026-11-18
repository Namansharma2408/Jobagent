"""Application Intelligence — Resume Tailoring Schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class ResumeSection(str, Enum):
    HEADER = "header"
    SUMMARY = "summary"
    EXPERIENCE = "experience"
    PROJECTS = "projects"
    EDUCATION = "education"
    SKILLS = "skills"
    ACHIEVEMENTS = "achievements"
    CERTIFICATIONS = "certifications"


class TailoringAction(str, Enum):
    REORDER = "reorder"
    REWRITE = "rewrite"
    EMPHASIZE = "emphasize"
    DEEMPHASIZE = "deemphasize"
    ADD = "add"
    REMOVE = "remove"
    KEEP = "keep"


class BulletOptimization(BaseModel):
    """Optimization for a single resume bullet."""
    model_config = ConfigDict(extra="forbid")

    original_bullet: str
    optimized_bullet: str
    action: TailoringAction
    evidence_ids: list[str] = Field(default_factory=list)
    job_relevance_score: float = 0.0
    preserves_facts: bool = True
    fact_changes: list[str] = Field(default_factory=list)  # What factual content changed


class SectionTailoring(BaseModel):
    """Tailoring plan for a resume section."""
    model_config = ConfigDict(extra="forbid")

    section: ResumeSection
    original_content: str
    tailored_content: str
    actions: list[TailoringAction] = Field(default_factory=list)
    bullet_optimizations: list[BulletOptimization] = Field(default_factory=list)
    evidence_ids_used: list[str] = Field(default_factory=list)
    relevance_score: float = 0.0


class TailoredResume(BaseModel):
    """Complete tailored resume variant."""
    model_config = ConfigDict(extra="forbid")

    # Identity
    resume_id: str
    schema_version: str = "1.0"
    master_resume_id: str
    job_id: str
    job_title: str
    company_name: str

    # Content
    full_text: str
    sections: dict[ResumeSection, SectionTailoring] = Field(default_factory=dict)

    # Metadata
    evidence_ids_used: list[str] = Field(default_factory=list)
    job_requirements_matched: list[str] = Field(default_factory=list)
    job_requirements_missing: list[str] = Field(default_factory=list)

    # Quality
    ats_compatibility_score: float = 0.0
    fact_preservation_score: float = 0.0
    relevance_score: float = 0.0

    # Verification
    verified_at: datetime | None = None
    verification_report: str = ""

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    tailored_at: datetime = Field(default_factory=datetime.utcnow)

    def get_section_text(self, section: ResumeSection) -> str:
        return self.sections.get(section, SectionTailoring(section=section, original_content="", tailored_content="")).tailored_content


class ResumeVerificationReport(BaseModel):
    """Verification report for tailored resume."""
    model_config = ConfigDict(extra="forbid")

    resume_id: str
    master_resume_id: str
    job_id: str

    # Fact checks
    companies_verified: bool = True
    roles_verified: bool = True
    dates_verified: bool = True
    technologies_verified: bool = True
    metrics_verified: bool = True
    achievements_verified: bool = True

    # Issues
    invented_companies: list[str] = Field(default_factory=list)
    invented_roles: list[str] = Field(default_factory=list)
    invented_dates: list[str] = Field(default_factory=list)
    invented_technologies: list[str] = Field(default_factory=list)
    invented_metrics: list[str] = Field(default_factory=list)
    invented_achievements: list[str] = Field(default_factory=list)
    exaggerated_claims: list[str] = Field(default_factory=list)

    # Scores
    overall_fact_score: float = 0.0
    ats_score: float = 0.0

    # Status
    passed: bool = False
    issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    verified_at: datetime = Field(default_factory=datetime.utcnow)


class MasterResume(BaseModel):
    """Master resume — NEVER modified, only used as source."""
    model_config = ConfigDict(extra="forbid")

    resume_id: str
    schema_version: str = "1.0"
    full_text: str
    sections: dict[ResumeSection, str] = Field(default_factory=dict)
    source_file: str = ""
    parsed_at: datetime = Field(default_factory=datetime.utcnow)
    parser_version: str = "1.0"

    # Structured data extracted
    employment: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class JobResumeMatch(BaseModel):
    """Analysis of job-resume match for tailoring decisions."""
    model_config = ConfigDict(extra="forbid")

    job_id: str
    resume_id: str

    # Requirements coverage
    required_skills_covered: list[str] = Field(default_factory=list)
    required_skills_missing: list[str] = Field(default_factory=list)
    preferred_skills_covered: list[str] = Field(default_factory=list)
    preferred_skills_missing: list[str] = Field(default_factory=list)

    # Experience relevance
    relevant_employment: list[dict] = Field(default_factory=list)
    relevant_projects: list[dict] = Field(default_factory=list)

    # Gaps
    experience_gaps: list[str] = Field(default_factory=list)
    skill_gaps: list[str] = Field(default_factory=list)

    # Tailoring recommendations
    recommended_section_order: list[ResumeSection] = Field(default_factory=list)
    sections_to_emphasize: list[ResumeSection] = Field(default_factory=list)
    sections_to_deemphasize: list[ResumeSection] = Field(default_factory=list)
    bullets_to_rewrite: list[dict] = Field(default_factory=list)

    match_score: float = 0.0
