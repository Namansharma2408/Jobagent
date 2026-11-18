"""Candidate Intelligence — Package Initialization."""

from __future__ import annotations

# Version
__version__ = "1.0.0"

# Main orchestrator
from .orchestrator import (
    CandidateIntelligenceOrchestrator,
    create_orchestrator,
    quick_answer,
)

# Profile
from .profile.loader import load_candidate_profile, ProfileLoader
from .profile.schemas import (
    CandidateProfile,
    IdentityInfo,
    ContactInfo,
    LocationInfo,
    EducationRecord,
    EmploymentRecord,
    ProjectRecord,
    SkillRecord,
    AchievementRecord,
    WorkAuthorizationRecord,
    PreferencesRecord,
    ApplicationPreferencesRecord,
    ExperienceType,
    ExperienceCalculation,
)

# Evidence
from .evidence.schemas import (
    EvidenceRecord,
    EvidenceRepository,
    EvidencePacket,
    RetrievedEvidence,
    MissingEvidence,
    EntityType,
    EvidenceType,
    VerificationLevel,
    ContributionType,
)

# Experience
from .experience.calculator import (
    calculate_experience,
    calculate_skill_experience_years,
    format_experience_for_answer,
)

# Retrieval
from .retrieval.retriever import EvidenceRetriever, RetrievalConfig, create_evidence_repository

# Answering
from .answering.orchestrator import AnswerOrchestrator
from .answering.schemas import (
    GeneratedAnswer,
    AnswerStrategy,
    AnswerType,
    ValidationStatus,
    ApprovedAnswer,
    HumanReviewRequest,
)

# Validation
from .validation.validator import AnswerValidator, ConsistencyValidator

# Memory
from .memory.approved_answers import ApprovedAnswerMemory, AnswerLearner

# Adapters
from .adapters.ws1_adapters import (
    JobContextAdapter,
    ClassifiedQuestionAdapter,
    VerifiedAnswerAdapter,
    JobContextFixtureAdapter,
    ClassifiedQuestionFixtureAdapter,
    negotiate_version,
)

__all__ = [
    # Orchestrator
    "CandidateIntelligenceOrchestrator",
    "create_orchestrator",
    "quick_answer",
    # Profile
    "load_candidate_profile",
    "ProfileLoader",
    "CandidateProfile",
    "IdentityInfo",
    "ContactInfo",
    "LocationInfo",
    "EducationRecord",
    "EmploymentRecord",
    "ProjectRecord",
    "SkillRecord",
    "AchievementRecord",
    "WorkAuthorizationRecord",
    "PreferencesRecord",
    "ApplicationPreferencesRecord",
    "ExperienceType",
    "ExperienceCalculation",
    # Evidence
    "EvidenceRecord",
    "EvidenceRepository",
    "EvidencePacket",
    "RetrievedEvidence",
    "MissingEvidence",
    "EntityType",
    "EvidenceType",
    "VerificationLevel",
    "ContributionType",
    # Experience
    "calculate_experience",
    "calculate_skill_experience_years",
    "format_experience_for_answer",
    # Retrieval
    "EvidenceRetriever",
    "RetrievalConfig",
    "create_evidence_repository",
    # Answering
    "AnswerOrchestrator",
    "GeneratedAnswer",
    "AnswerStrategy",
    "AnswerType",
    "ValidationStatus",
    "ApprovedAnswer",
    "HumanReviewRequest",
    # Validation
    "AnswerValidator",
    "ConsistencyValidator",
    # Memory
    "ApprovedAnswerMemory",
    "AnswerLearner",
    # Adapters
    "JobContextAdapter",
    "ClassifiedQuestionAdapter",
    "VerifiedAnswerAdapter",
    "JobContextFixtureAdapter",
    "ClassifiedQuestionFixtureAdapter",
    "negotiate_version",
]