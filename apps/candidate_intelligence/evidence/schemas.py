"""Candidate Intelligence — Evidence Schemas.

Atomic, verifiable evidence records that form the foundation of answer generation.
Each evidence record represents a single verifiable claim with provenance.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


# ============================================================
# Enums
# ============================================================

class EntityType(str, Enum):
    EMPLOYMENT = "employment"
    PROJECT = "project"
    EDUCATION = "education"
    SKILL = "skill"
    ACHIEVEMENT = "achievement"
    CERTIFICATION = "certification"
    APPROVED_ANSWER = "approved_answer"
    PREFERENCE = "preference"
    WORK_AUTHORIZATION = "work_authorization"


class EvidenceType(str, Enum):
    """Nature of the evidence."""
    DIRECT_STATEMENT = "direct_statement"          # Explicitly stated by candidate
    CV_EXTRACTED = "cv_extracted"                  # Parsed from resume
    PROJECT_RECORD = "project_record"              # From project documentation
    EMPLOYMENT_RECORD = "employment_record"        # From employment history
    CODE_REPOSITORY = "code_repository"            # GitHub/GitLab evidence
    DEPLOYMENT_RECORD = "deployment_record"        # Live URLs, hosting
    THIRD_PARTY_VERIFIED = "third_party_verified"  # Certifications, awards
    SELF_REPORTED = "self_reported"                # Candidate claim without external verification
    DERIVED = "derived"                            # Computed from other evidence
    LLM_INFERRED = "llm_inferred"                  # LLM inference (flagged)


class VerificationLevel(str, Enum):
    VERIFIED = "verified"              # Independently verified
    CV_SUPPORTED = "cv_supported"      # Supported by resume
    SELF_REPORTED = "self_reported"    # Candidate claim
    UNVERIFIED = "unverified"          # No verification
    CONFLICT = "conflict"              # Conflicting sources
    UNKNOWN = "unknown"


class ContributionType(str, Enum):
    SOLE_OWNER = "sole_owner"
    PRIMARY_CONTRIBUTOR = "primary_contributor"
    SIGNIFICANT_CONTRIBUTOR = "significant_contributor"
    CONTRIBUTOR = "contributor"
    MINOR_CONTRIBUTOR = "minor_contributor"
    UNKNOWN = "unknown"


# ============================================================
# Atomic Evidence Models
# ============================================================

class EvidenceClaim(BaseModel):
    """Single atomic claim within an evidence record."""
    model_config = ConfigDict(extra="forbid")

    claim_id: str = ""  # e.g., "claim_implemented_ats_adapters"
    claim_text: str  # "Implemented ATS discovery adapters for Greenhouse, Lever, Ashby"
    claim_type: str = ""  # "responsibility", "achievement", "technology_used", "metric", "contribution"

    # Verification
    verification_level: VerificationLevel = VerificationLevel.UNVERIFIED
    verification_source: str = ""  # "cv §2", "github commit abc123", "deployment URL"
    verified_at: Optional[datetime] = None
    verified_by: str = ""

    # Evidence linkage
    supporting_evidence_ids: list[str] = Field(default_factory=list)

    # Contribution (for projects/employment)
    contribution_type: ContributionType = ContributionType.UNKNOWN
    is_individual: bool = False  # True if solely owned by candidate


class EvidenceMetrics(BaseModel):
    """Quantified, verifiable metrics."""
    model_config = ConfigDict(extra="forbid")

    metric_name: str
    value: Any  # int, float, str
    unit: str = ""  # "users", "ms", "%", "requests/sec", "dollars"
    context: str = ""  # "peak concurrent users", "API p99 latency"
    verification_level: VerificationLevel = VerificationLevel.UNVERIFIED
    source: str = ""  # "datadog dashboard", "load test report", "AWS CloudWatch"


class EvidenceRecord(BaseModel):
    """Atomic evidence record — the fundamental unit of candidate intelligence."""
    model_config = ConfigDict(extra="forbid")

    # Identity
    evidence_id: str  # Stable UUID-like: "ev_emp_ecera_001", "ev_proj_causal_ai_001"
    entity_type: EntityType
    entity_name: str  # "Ecera Systems", "Causal AI Project", "IIT Bhilai"

    # Classification
    domain: str = ""  # "automation_engineering", "ai_ml", "full_stack", "backend"
    experience_type: str = ""  # Maps to ExperienceType from profile

    # Temporal
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool = False
    date_precision: str = "month"  # "day", "month", "year", "unknown"

    # Core evidence
    claims: list[EvidenceClaim] = Field(default_factory=list)
    metrics: list[EvidenceMetrics] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)

    # Context
    problem_statement: str = ""
    my_contribution: str = ""
    team_size: Optional[int] = None
    my_role: str = ""
    contribution_type: ContributionType = ContributionType.UNKNOWN

    # Outcomes
    outcomes: list[str] = Field(default_factory=list)
    business_impact: str = ""

    # Source & Verification
    evidence_type: EvidenceType = EvidenceType.SELF_REPORTED
    source: str = ""  # "profile_json", "cv_parse", "github", "user_input"
    verification_level: VerificationLevel = VerificationLevel.UNVERIFIED
    verification_notes: str = ""
    source_reference: str = ""  # "cv §2", "github.com/user/repo", "user:2026-11-01"

    # Approval workflow
    approval_status: str = "pending"  # "approved", "pending", "rejected", "needs_review"
    approved_at: Optional[datetime] = None
    approved_by: str = ""
    rejection_reason: str = ""

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str = "system"
    tags: list[str] = Field(default_factory=list)

    # Relationships
    related_evidence_ids: list[str] = Field(default_factory=list)
    employment_id: str = ""  # If part of employment
    project_id: str = ""     # If part of project

    def get_verified_claims(self) -> list[EvidenceClaim]:
        return [c for c in self.claims if c.verification_level in (VerificationLevel.VERIFIED, VerificationLevel.CV_SUPPORTED)]

    def get_technologies(self) -> list[str]:
        """Get unique technologies from claims and explicit list."""
        techs = set(self.technologies)
        for claim in self.claims:
            # Extract tech mentions from claim text (simple heuristic)
            pass
        return sorted(techs)


class ApprovedAnswerEvidence(BaseModel):
    """Evidence linking an approved answer to its source evidence."""
    model_config = ConfigDict(extra="forbid")

    approved_answer_id: str
    canonical_question_id: str
    evidence_ids: list[str] = Field(default_factory=list)
    answer_text: str
    answer_strategy: str
    confidence: float
    approved_at: datetime
    approved_by: str
    version: int = 1

    # Context where this answer is applicable
    applicable_job_families: list[str] = Field(default_factory=list)
    applicable_seniorities: list[str] = Field(default_factory=list)
    answer_type: str = ""  # "text", "select", "radio", "checkbox", "number", "date"
    word_limit: Optional[int] = None
    char_limit: Optional[int] = None


# ============================================================
# Evidence Collections
# ============================================================

class EvidenceRepository(BaseModel):
    """Complete evidence repository for a candidate."""
    model_config = ConfigDict(extra="forbid")

    candidate_id: str = "default"
    schema_version: str = "1.0"
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # All evidence records indexed by ID
    evidence: dict[str, EvidenceRecord] = Field(default_factory=dict)

    # Indices for fast retrieval
    by_entity_type: dict[str, list[str]] = Field(default_factory=dict)
    by_domain: dict[str, list[str]] = Field(default_factory=dict)
    by_technology: dict[str, list[str]] = Field(default_factory=dict)
    by_date_range: dict[str, list[str]] = Field(default_factory=dict)
    by_verification: dict[str, list[str]] = Field(default_factory=dict)

    # Approved answers
    approved_answers: dict[str, ApprovedAnswerEvidence] = Field(default_factory=dict)

    def add_evidence(self, evidence: EvidenceRecord) -> None:
        self.evidence[evidence.evidence_id] = evidence
        self._rebuild_indices()

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceRecord]:
        return self.evidence.get(evidence_id)

    def get_by_type(self, entity_type: EntityType) -> list[EvidenceRecord]:
        ids = self.by_entity_type.get(entity_type.value, [])
        return [self.evidence[eid] for eid in ids if eid in self.evidence]

    def get_by_technology(self, technology: str) -> list[EvidenceRecord]:
        ids = self.by_technology.get(technology.lower(), [])
        return [self.evidence[eid] for eid in ids if eid in self.evidence]

    def get_by_domain(self, domain: str) -> list[EvidenceRecord]:
        ids = self.by_domain.get(domain.lower(), [])
        return [self.evidence[eid] for eid in ids if eid in self.evidence]

    def get_verified(self) -> list[EvidenceRecord]:
        return [e for e in self.evidence.values() if e.verification_level == VerificationLevel.VERIFIED]

    def _rebuild_indices(self) -> None:
        self.by_entity_type = {}
        self.by_domain = {}
        self.by_technology = {}
        self.by_verification = {}

        for eid, ev in self.evidence.items():
            # By entity type
            et = ev.entity_type.value
            self.by_entity_type.setdefault(et, []).append(eid)

            # By domain
            if ev.domain:
                self.by_domain.setdefault(ev.domain.lower(), []).append(eid)

            # By technology
            for tech in ev.technologies:
                self.by_technology.setdefault(tech.lower(), []).append(eid)

            # By verification
            vl = ev.verification_level.value
            self.by_verification.setdefault(vl, []).append(eid)


# ============================================================
# Evidence Packet (for answer generation)
# ============================================================

class RetrievedEvidence(BaseModel):
    """Evidence retrieved for a specific question."""
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    entity_type: EntityType
    entity_name: str
    relevance: Literal["HIGH", "MEDIUM", "LOW"]
    supporting_facts: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    date_range: str = ""
    verification_level: VerificationLevel
    source: str = ""
    approval_status: str = "pending"
    relevance_score: float = 0.0
    match_reason: str = ""  # Why this evidence was retrieved


class MissingEvidence(BaseModel):
    """Evidence gap identified during retrieval."""
    model_config = ConfigDict(extra="forbid")

    evidence_type: EntityType
    description: str
    reason: str  # "NOT_IN_PROFILE", "DATE_UNKNOWN", "UNVERIFIED", "CONFLICTING"
    suggested_action: Literal["ASK_CANDIDATE", "SKIP", "USE_DEFAULT", "ESTIMATE"]
    impacts_questions: list[str] = Field(default_factory=list)


class EvidencePacket(BaseModel):
    """Complete evidence packet for a question."""
    model_config = ConfigDict(extra="forbid")

    question_id: str
    canonical_question_id: str
    schema_version: str = "1.0"

    retrieved_evidence: list[RetrievedEvidence] = Field(default_factory=list)
    missing_evidence: list[MissingEvidence] = Field(default_factory=list)

    retrieval_strategy: str = ""  # "CATEGORY_FILTER", "KEYWORD", "SKILL_MATCH", "SEMANTIC", "HYBRID"
    retrieval_status: Literal["SUCCESS", "PARTIAL", "NO_EVIDENCE", "ERROR"] = "SUCCESS"

    # Stats
    total_candidates: int = 0
    filtered_count: int = 0
    retrieval_latency_ms: int = 0

    # Job context awareness
    job_context_version: str = ""
    job_relevant_evidence_count: int = 0

    retrieved_at: datetime = Field(default_factory=datetime.utcnow)

    def get_high_relevance(self) -> list[RetrievedEvidence]:
        return [e for e in self.retrieved_evidence if e.relevance == "HIGH"]

    def get_verified_evidence(self) -> list[RetrievedEvidence]:
        return [e for e in self.retrieved_evidence if e.verification_level in (VerificationLevel.VERIFIED, VerificationLevel.CV_SUPPORTED)]

    def get_all_supporting_facts(self) -> list[str]:
        facts = []
        for ev in self.retrieved_evidence:
            facts.extend(ev.supporting_facts)
        return facts

    def get_all_technologies(self) -> list[str]:
        techs = set()
        for ev in self.retrieved_evidence:
            techs.update(ev.technologies)
        return sorted(techs)
