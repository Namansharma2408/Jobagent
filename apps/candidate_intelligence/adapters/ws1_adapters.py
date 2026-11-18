"""Candidate Intelligence — WS1 Integration Adapters.

Adapters for consuming JobContext and ClassifiedQuestion from Workstream 1.
"""

from __future__ import annotations

from typing import Optional

from apps.application_intelligence.context.schemas import JobContext
from apps.candidate_intelligence.answering.schemas import (
    GeneratedAnswer,
    AnswerType,
    ValidationStatus,
)

# ClassifiedQuestion/Collection come from WS1 - define locally for fixture use
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class AnswerTypeWS1(str, Enum):
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    NUMBER = "number"
    DATE = "date"


class ClassifiedQuestion(BaseModel):
    question_id: str
    canonical_question_id: str
    original_question: str
    field_kind: str
    required: bool
    options: list[str] = Field(default_factory=list)
    max_length: Optional[int] = None
    category: str
    subcategory: str
    risk_level: str
    evidence_required: list[str] = Field(default_factory=list)
    answer_type: str
    job_context_version: str = "1.0"
    form_section: Optional[str] = None
    form_step: Optional[int] = None


class ClassifiedQuestionCollection(BaseModel):
    schema_version: str = "1.0"
    application_id: str
    job_context_id: str
    questions: list[ClassifiedQuestion]
    extracted_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================
# JobContext Adapter (WS1 → WS2)
# ============================================================

class JobContextAdapter:
    """Adapts WS1 JobContext for WS2 consumption."""

    def __init__(self, job_context: JobContext):
        self.job_context = job_context
        self._validate_version()

    def _validate_version(self):
        # JobContext doesn't have schema_version yet - skip for now
        pass

    # --- Extraction helpers for answer generation ---

    def get_required_skills(self) -> list[str]:
        return [s.name for s in self.job_context.technical.required_skills()]

    def get_preferred_skills(self) -> list[str]:
        return [s.name for s in self.job_context.technical.preferred_skills()]

    def get_all_skills(self) -> list[str]:
        return self.get_required_skills() + self.get_preferred_skills()

    def get_experience_requirements(self) -> dict:
        return {
            "minimum_years": self.job_context.experience.minimum_years,
            "maximum_years": self.job_context.experience.maximum_years,
            "description": self.job_context.experience.experience_description,
            "required_professional": self.job_context.experience.required_professional_experience,
            "preferred_professional": self.job_context.experience.preferred_professional_experience,
            "domain": self.job_context.experience.domain_experience,
            "relevant_technologies": self.job_context.experience.relevant_technologies,
        }

    def get_location_requirements(self) -> dict:
        loc = self.job_context.location
        return {
            "country": loc.country,
            "state": loc.state_region,
            "city": loc.city,
            "work_mode": loc.work_mode.value,
            "remote_eligibility": loc.remote_eligibility.value,
            "remote_scope": loc.remote_geographic_scope,
            "timezone": loc.timezone_requirements,
            "relocation": loc.relocation_requirements,
            "travel": loc.travel_requirements,
            "onsite_attendance": loc.onsite_attendance_requirements,
        }

    def get_legal_requirements(self) -> dict:
        legal = self.job_context.legal
        return {
            "sponsorship_status": legal.sponsorship_status.value,
            "sponsorship_details": legal.sponsorship_details,
            "work_auth_requirements": [w.value for w in legal.work_authorization_requirements],
            "citizenship_restrictions": legal.citizenship_restrictions,
            "residency_restrictions": legal.residency_restrictions,
            "visa_transfer": legal.visa_transfer_requirements,
            "geographic_hiring": legal.geographic_hiring_restrictions,
            "export_control": legal.export_control_restrictions,
        }

    def get_compensation(self) -> dict:
        comp = self.job_context.compensation
        return {
            "min_salary": comp.minimum_salary,
            "max_salary": comp.maximum_salary,
            "currency": comp.currency,
            "period": comp.compensation_period,
            "bonus": comp.bonus,
            "equity": comp.equity,
            "benefits": comp.benefits,
        }

    def get_job_classification(self) -> dict:
        if not self.job_context.classification:
            return {}
        c = self.job_context.classification
        return {
            "job_family": c.job_family.value,
            "technical_specialization": c.technical_specialization,
            "seniority": c.seniority.value,
            "employment_type": c.employment_type.value,
            "domain": c.domain,
            "work_arrangement": c.work_arrangement.value,
            "experience_level": c.experience_level,
            "technical_skill_level": c.technical_skill_level,
            "geographic_restrictions": c.geographic_restrictions,
            "eligibility_restrictions": c.eligibility_restrictions,
            "candidate_country_eligibility": c.candidate_country_eligibility,
            "potential_disqualifiers": c.potential_disqualifiers,
            "missing_info": c.missing_information,
        }

    def get_company_info(self) -> dict:
        return {
            "name": self.job_context.company.name,
            "description": self.job_context.company.description,
            "industry": self.job_context.company.industry,
            "website": self.job_context.company.website,
            "location": self.job_context.company.location,
            "size": self.job_context.company.size,
        }

    def get_role_info(self) -> dict:
        return {
            "title": self.job_context.title,
            "normalized_title": self.job_context.normalized_title,
            "department": self.job_context.department,
            "job_category": self.job_context.job_category,
            "job_family": self.job_context.job_family.value,
            "description": self.job_context.description,
            "responsibilities": self.job_context.responsibilities,
            "qualifications": self.job_context.qualifications,
            "required_skills": self.job_context.required_skills,
            "preferred_skills": self.job_context.preferred_skills,
        }

    def to_summary_dict(self) -> dict:
        """Get summary for answer generation context."""
        return self.job_context.to_summary_dict()

    def is_minimal(self) -> bool:
        return self.job_context.completeness == "minimal"

    def get_warnings(self) -> list[str]:
        return self.job_context.warnings


# ============================================================
# ClassifiedQuestion Adapter (WS1 → WS2)
# ============================================================

class ClassifiedQuestionAdapter:
    """Adapts WS1 ClassifiedQuestionCollection for WS2 consumption."""

    def __init__(self, collection: ClassifiedQuestionCollection):
        self.collection = collection
        self._validate_version()

    def _validate_version(self):
        if not self.collection.schema_version.startswith("1."):
            raise ValueError(f"Unsupported question collection version: {self.collection.schema_version}")

    def get_all_questions(self) -> list[ClassifiedQuestion]:
        return self.collection.questions

    def get_questions_by_category(self, category: str) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.category == category]

    def get_high_risk_questions(self) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.risk_level in ("HIGH", "LEGAL")]

    def get_questions_needing_evidence(self, evidence_type: str) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if evidence_type in q.evidence_required]

    def get_by_answer_type(self, answer_type: str) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.answer_type == answer_type]

    def get_select_questions(self) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.answer_type in ("SELECT", "RADIO", "CHECKBOX", "COMBOBOX")]

    def get_text_questions(self) -> list[ClassifiedQuestion]:
        return [q for q in self.collection.questions if q.answer_type in ("TEXT", "TEXTAREA", "LONG_TEXT")]

    def get_question(self, question_id: str) -> ClassifiedQuestion | None:
        for q in self.collection.questions:
            if q.question_id == question_id:
                return q
        return None

    def get_canonical_ids(self) -> list[str]:
        return [q.canonical_question_id for q in self.collection.questions]


# ============================================================
# Answer Output Adapter (WS2 → WS1 Form Executor)
# ============================================================

class VerifiedAnswerAdapter:
    """Adapts WS2 GeneratedAnswer for WS1 form executor consumption."""

    @staticmethod
    def to_form_executor_format(answer: GeneratedAnswer) -> dict:
        """Convert to format expected by form executor."""

        # For select/radio/checkbox, return selected option
        if answer.answer_type in (AnswerType.SELECT, AnswerType.RADIO, AnswerType.CHECKBOX):
            if answer.selected_options:
                return {
                    "value": answer.selected_options[0] if answer.answer_type != AnswerType.CHECKBOX else answer.selected_options,
                    "confidence": answer.confidence,
                    "source": answer.answer_strategy.value,
                    "evidence_ids": answer.evidence_ids,
                }

        # For text/textarea/number/date
        return {
            "value": answer.get_final_answer(),
            "confidence": answer.confidence,
            "source": answer.answer_strategy.value,
            "evidence_ids": answer.evidence_ids,
        }

    @staticmethod
    def is_ready_for_submission(answer: GeneratedAnswer) -> bool:
        return answer.validation_status in (ValidationStatus.READY, ValidationStatus.READY_WITH_REVIEW)

    @staticmethod
    def get_human_review_info(answer: GeneratedAnswer) -> dict | None:
        if answer.requires_human_review:
            return {
                "reason": answer.review_reason,
                "missing_evidence": answer.unsupported_claims,
                "validation_errors": answer.validation_errors,
            }
        return None


# ============================================================
# Fixture Adapters (for development when WS1 not ready)
# ============================================================

class JobContextFixtureAdapter(JobContextAdapter):
    """Fixture JobContext for development/testing."""

    @staticmethod
    def create_backend_engineer_job() -> JobContextAdapter:
        """Create a realistic backend engineer job context."""
        from apps.application_intelligence.context.schemas import (
            JobContext, CompanyInfo, JobLocation, ExperienceRequirements,
            TechnicalRequirements, SkillRequirement, EducationRequirements,
            LegalEligibility, Compensation, WorkMode, EmploymentType,
            SeniorityLevel, JobFamily, RemoteEligibility, SponsorshipStatus,
            WorkAuthorizationRequirement, ExtractionMethod,
        )

        ctx = JobContext(
            job_id="fixture_backend_001",
            job_url="https://example.com/jobs/backend-engineer",
            source_board="test",
            title="Backend Engineer",
            normalized_title="Backend Engineer",
            company=CompanyInfo(
                name="TechCorp Inc",
                description="Leading technology company building scalable platforms",
                industry="Software",
                website="https://techcorp.com",
                location="San Francisco, CA, USA",
                size="500-1000",
            ),
            description="We are looking for a Backend Engineer to design and build scalable APIs and services.",
            responsibilities="Design REST APIs, optimize database queries, implement microservices, ensure system reliability",
            qualifications="3+ years Python, PostgreSQL, AWS experience",
            required_skills=["Python", "PostgreSQL", "AWS", "Docker", "REST APIs"],
            preferred_skills=["FastAPI", "Kubernetes", "Redis", "GraphQL"],
            location=JobLocation(
                country="USA",
                state_region="CA",
                city="San Francisco",
                work_mode=WorkMode.HYBRID,
                remote_eligibility=RemoteEligibility.SPECIFIC_REGION,
                remote_geographic_scope="US West Coast",
            ),
            experience=ExperienceRequirements(
                minimum_years=3,
                maximum_years=8,
                experience_description="Professional backend development experience",
                relevant_technologies=["Python", "PostgreSQL", "AWS", "Docker"],
            ),
            technical=TechnicalRequirements(
                required_programming_languages=[SkillRequirement(name="Python", required=True, years_experience=3)],
                frameworks=[SkillRequirement(name="FastAPI", required=False)],
                databases=[SkillRequirement(name="PostgreSQL", required=True, years_experience=2)],
                cloud_platforms=[SkillRequirement(name="AWS", required=True)],
                infrastructure=[SkillRequirement(name="Docker", required=True)],
            ),
            education=EducationRequirements(
                minimum_qualification="Bachelor's",
                relevant_degrees=[],
            ),
            legal=LegalEligibility(
                sponsorship_status=SponsorshipStatus.EXPLICITLY_AVAILABLE,
                work_authorization_requirements=[WorkAuthorizationRequirement.WORK_PERMIT_REQUIRED],
            ),
            compensation=Compensation(
                minimum_salary=150000,
                maximum_salary=200000,
                currency="USD",
            ),
            employment_type=EmploymentType.FULL_TIME,
            seniority=SeniorityLevel.MID,
            work_mode=WorkMode.HYBRID,
            job_family=JobFamily.BACKEND_ENGINEERING,
            extraction_method=ExtractionMethod.DETERMINISTIC,
            extraction_confidence=0.9,
            completeness="complete",
        )

        return JobContextAdapter(ctx)

    @staticmethod
    def create_ai_engineer_job() -> JobContextAdapter:
        """Create an AI Engineer job context."""
        from apps.application_intelligence.context.schemas import (
            JobContext, CompanyInfo, JobLocation, ExperienceRequirements,
            TechnicalRequirements, SkillRequirement, LegalEligibility, Compensation, WorkMode, EmploymentType,
            SeniorityLevel, JobFamily, RemoteEligibility, SponsorshipStatus,
            ExtractionMethod,
        )

        ctx = JobContext(
            job_id="fixture_ai_001",
            job_url="https://example.com/jobs/ai-engineer",
            source_board="test",
            title="AI Engineer",
            normalized_title="AI Engineer",
            company=CompanyInfo(
                name="AI Labs",
                description="Cutting-edge AI research and product company",
                industry="Artificial Intelligence",
                website="https://ailabs.com",
                location="Remote",
                size="50-200",
            ),
            description="Build production RAG systems, multi-agent workflows, and LLM-powered applications.",
            responsibilities="Design RAG pipelines, implement agent systems, optimize retrieval, evaluate LLM outputs",
            qualifications="Experience with LLMs, RAG, vector databases, Python",
            required_skills=["Python", "LangChain", "RAG", "Vector Databases", "LLMs"],
            preferred_skills=["Ollama", "Multi-Agent Systems", "Neo4j", "Evaluation Frameworks"],
            location=JobLocation(
                country="USA",
                work_mode=WorkMode.REMOTE,
                remote_eligibility=RemoteEligibility.WORLDWIDE,
            ),
            experience=ExperienceRequirements(
                minimum_years=2,
                relevant_technologies=["Python", "LangChain", "RAG", "LLMs", "Vector DBs"],
            ),
            technical=TechnicalRequirements(
                required_programming_languages=[SkillRequirement(name="Python", required=True, years_experience=2)],
                other_domain_skills=[
                    SkillRequirement(name="LangChain", required=True),
                    SkillRequirement(name="RAG", required=True),
                    SkillRequirement(name="Vector Databases", required=True),
                    SkillRequirement(name="LLMs", required=True),
                ],
            ),
            legal=LegalEligibility(
                sponsorship_status=SponsorshipStatus.CASE_BY_CASE,
            ),
            compensation=Compensation(
                minimum_salary=140000,
                maximum_salary=180000,
                currency="USD",
            ),
            employment_type=EmploymentType.FULL_TIME,
            seniority=SeniorityLevel.MID,
            work_mode=WorkMode.REMOTE,
            job_family=JobFamily.AI_ENGINEERING,
            extraction_method=ExtractionMethod.DETERMINISTIC,
            extraction_confidence=0.9,
            completeness="complete",
        )

        return JobContextAdapter(ctx)

    @staticmethod
    def create_fullstack_job() -> JobContextAdapter:
        """Create a Full Stack Engineer job context."""
        from apps.application_intelligence.context.schemas import (
            JobContext, CompanyInfo, JobLocation, ExperienceRequirements,
            TechnicalRequirements, SkillRequirement, LegalEligibility, Compensation, WorkMode, EmploymentType,
            SeniorityLevel, JobFamily, SponsorshipStatus,
            ExtractionMethod,
        )

        ctx = JobContext(
            job_id="fixture_fullstack_001",
            job_url="https://example.com/jobs/fullstack",
            source_board="test",
            title="Full Stack Engineer",
            normalized_title="Full Stack Engineer",
            company=CompanyInfo(
                name="StartupXYZ",
                description="Early-stage startup building developer tools",
                industry="Developer Tools",
                website="https://startupxyz.com",
                location="New York, NY, USA",
                size="10-50",
            ),
            description="Build end-to-end features from database to UI. React/TypeScript frontend, Python/FastAPI backend.",
            responsibilities="Full feature development, API design, database modeling, UI implementation",
            qualifications="2+ years full-stack, React, TypeScript, Python, PostgreSQL",
            required_skills=["React", "TypeScript", "Python", "FastAPI", "PostgreSQL"],
            preferred_skills=["Next.js", "Tailwind CSS", "Docker", "AWS"],
            location=JobLocation(
                country="USA",
                state_region="NY",
                city="New York",
                work_mode=WorkMode.HYBRID,
            ),
            experience=ExperienceRequirements(
                minimum_years=2,
                relevant_technologies=["React", "TypeScript", "Python", "PostgreSQL"],
            ),
            technical=TechnicalRequirements(
                required_programming_languages=[
                    SkillRequirement(name="TypeScript", required=True, years_experience=2),
                    SkillRequirement(name="Python", required=True, years_experience=2),
                ],
                frameworks=[
                    SkillRequirement(name="React", required=True),
                    SkillRequirement(name="FastAPI", required=True),
                ],
                databases=[SkillRequirement(name="PostgreSQL", required=True)],
            ),
            legal=LegalEligibility(
                sponsorship_status=SponsorshipStatus.EXPLICITLY_UNAVAILABLE,
            ),
            compensation=Compensation(
                minimum_salary=130000,
                maximum_salary=170000,
                currency="USD",
            ),
            employment_type=EmploymentType.FULL_TIME,
            seniority=SeniorityLevel.JUNIOR,
            work_mode=WorkMode.HYBRID,
            job_family=JobFamily.FULL_STACK_ENGINEERING,
            extraction_method=ExtractionMethod.DETERMINISTIC,
            extraction_confidence=0.9,
            completeness="complete",
        )

        return JobContextAdapter(ctx)


class ClassifiedQuestionFixtureAdapter(ClassifiedQuestionAdapter):
    """Fixture classified questions for development/testing."""

    @staticmethod
    def create_standard_application() -> ClassifiedQuestionAdapter:
        """Create standard application questions."""

        questions = [
            ClassifiedQuestion(
                question_id="q_001",
                canonical_question_id="full_name",
                original_question="What is your full name?",
                field_kind="text",
                required=True,
                options=[],
                max_length=100,
                category="PERSONAL_INFO",
                subcategory="FULL_NAME",
                risk_level="LOW",
                evidence_required=["PROFILE"],
                answer_type="FACTUAL",
            ),
            ClassifiedQuestion(
                question_id="q_002",
                canonical_question_id="email",
                original_question="What is your email address?",
                field_kind="email",
                required=True,
                options=[],
                max_length=255,
                category="PERSONAL_INFO",
                subcategory="EMAIL",
                risk_level="LOW",
                evidence_required=["PROFILE"],
                answer_type="FACTUAL",
            ),
            ClassifiedQuestion(
                question_id="q_003",
                canonical_question_id="python_experience",
                original_question="Describe your Python experience.",
                field_kind="textarea",
                required=True,
                options=[],
                max_length=500,
                category="TECHNICAL_EXPERIENCE",
                subcategory="PROGRAMMING_LANGUAGE",
                risk_level="LOW",
                evidence_required=["EMPLOYMENT", "PROJECT", "SKILL"],
                answer_type="NARRATIVE",
            ),
            ClassifiedQuestion(
                question_id="q_004",
                canonical_question_id="total_experience_years",
                original_question="How many years of professional experience do you have?",
                field_kind="number",
                required=True,
                options=[],
                max_length=None,
                category="PROFESSIONAL_EXPERIENCE",
                subcategory="TOTAL_YEARS",
                risk_level="LOW",
                evidence_required=["EMPLOYMENT"],
                answer_type="CALCULATED",
            ),
            ClassifiedQuestion(
                question_id="q_005",
                canonical_question_id="sponsorship_required",
                original_question="Will you require visa sponsorship?",
                field_kind="radio",
                required=True,
                options=["Yes", "No"],
                max_length=None,
                category="WORK_AUTHORIZATION",
                subcategory="SPONSORSHIP_CURRENT",
                risk_level="HIGH",
                evidence_required=["WORK_AUTHORIZATION"],
                answer_type="OPTION_SELECTION",
            ),
            ClassifiedQuestion(
                question_id="q_006",
                canonical_question_id="remote_preference",
                original_question="What is your preferred work arrangement?",
                field_kind="radio",
                required=True,
                options=["Remote", "Hybrid", "Onsite"],
                max_length=None,
                category="PREFERENCES",
                subcategory="REMOTE_WORK",
                risk_level="LOW",
                evidence_required=["PREFERENCE"],
                answer_type="OPTION_SELECTION",
            ),
            ClassifiedQuestion(
                question_id="q_007",
                canonical_question_id="notice_period",
                original_question="What is your notice period in days?",
                field_kind="number",
                required=True,
                options=[],
                max_length=None,
                category="COMPENSATION",
                subcategory="NOTICE_PERIOD",
                risk_level="LOW",
                evidence_required=["PREFERENCE"],
                answer_type="FACTUAL",
            ),
            ClassifiedQuestion(
                question_id="q_008",
                canonical_question_id="why_company",
                original_question="Why are you interested in this company?",
                field_kind="textarea",
                required=True,
                options=[],
                max_length=300,
                category="MOTIVATION",
                subcategory="WHY_COMPANY",
                risk_level="LOW",
                evidence_required=["EMPLOYMENT", "PROJECT"],
                answer_type="NARRATIVE",
            ),
            ClassifiedQuestion(
                question_id="q_009",
                canonical_question_id="challenge_example",
                original_question="Describe a challenging technical problem you solved.",
                field_kind="textarea",
                required=True,
                options=[],
                max_length=500,
                category="BEHAVIORAL",
                subcategory="TECHNICAL_CHALLENGE",
                risk_level="LOW",
                evidence_required=["PROJECT", "EMPLOYMENT", "ACHIEVEMENT"],
                answer_type="NARRATIVE",
            ),
            ClassifiedQuestion(
                question_id="q_010",
                canonical_question_id="cover_letter",
                original_question="Please provide a cover letter.",
                field_kind="textarea",
                required=False,
                options=[],
                max_length=2000,
                category="MOTIVATION",
                subcategory="COVER_LETTER",
                risk_level="LOW",
                evidence_required=["EMPLOYMENT", "PROJECT", "SKILL"],
                answer_type="NARRATIVE",
            ),
        ]

        collection = ClassifiedQuestionCollection(
            schema_version="1.0",
            application_id="fixture_app_001",
            job_context_id="fixture_job_001",
            questions=questions,
        )

        return ClassifiedQuestionAdapter(collection)


# ============================================================
# Version Negotiation
# ============================================================

def negotiate_version(consumer_version: str, producer_version: str) -> bool:
    """Check if versions are compatible (same MAJOR)."""
    try:
        consumer_major = int(consumer_version.split(".")[0])
        producer_major = int(producer_version.split(".")[0])
        return consumer_major == producer_major
    except (ValueError, IndexError):
        return False


def check_job_context_compatibility(job_context: JobContext) -> tuple[bool, str]:
    """Check if JobContext is compatible with WS2."""
    if not negotiate_version("1.0", job_context.schema_version):
        return False, f"Version mismatch: WS2 expects 1.x, got {job_context.schema_version}"
    return True, "Compatible"


def check_question_collection_compatibility(collection: ClassifiedQuestionCollection) -> tuple[bool, str]:
    """Check if question collection is compatible with WS2."""
    if not negotiate_version("1.0", collection.schema_version):
        return False, f"Version mismatch: WS2 expects 1.x, got {collection.schema_version}"
    return True, "Compatible"
