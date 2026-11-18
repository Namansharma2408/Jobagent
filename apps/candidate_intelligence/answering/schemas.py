"""Candidate Intelligence — Answer Generation Schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict


class AnswerStrategy(str, Enum):
    DIRECT_RETRIEVAL = "direct_retrieval"
    CALCULATED = "calculated"
    APPROVED_REUSE = "approved_reuse"
    TEMPLATE_GENERATION = "template_generation"
    LLM_GENERATION = "llm_generation"
    HUMAN_REVIEW = "human_review"


class ValidationStatus(str, Enum):
    READY = "ready"
    READY_WITH_REVIEW = "ready_with_review"
    NEEDS_HUMAN_REVIEW = "needs_human_review"
    BLOCKED = "blocked"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class AnswerType(str, Enum):
    TEXT = "text"
    TEXTAREA = "textarea"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    NUMBER = "number"
    DATE = "date"
    EMAIL = "email"
    PHONE = "phone"
    URL = "url"
    FILE = "file"


class GeneratedAnswer(BaseModel):
    """Structured generated answer with full traceability."""
    model_config = ConfigDict(extra="forbid")

    # Identification
    question_id: str
    canonical_question_id: str
    schema_version: str = "1.0"

    # The answer
    answer_text: str = ""
    answer_value: Any = None
    selected_options: list[str] = Field(default_factory=list)
    answer_type: AnswerType = AnswerType.TEXT

    # Generation metadata
    answer_strategy: AnswerStrategy
    evidence_ids: list[str] = Field(default_factory=list)
    supported_claims: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)

    # Quality
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    validation_status: ValidationStatus = ValidationStatus.INSUFFICIENT_EVIDENCE
    validation_errors: list[str] = Field(default_factory=list)

    # Constraints
    word_count: int = 0
    char_count: int = 0
    within_limits: bool = True

    # LLM specifics
    prompt_version: str | None = None
    model_used: str | None = None
    ollama_temperature: float = 0.0
    generation_latency_ms: int = 0

    # Human review
    requires_human_review: bool = False
    review_reason: str | None = None
    human_approved: bool = False
    human_approved_at: datetime | None = None
    human_approved_by: str | None = None
    human_modified_answer: str | None = None

    # Timestamps
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    validated_at: datetime | None = None

    def get_final_answer(self) -> str:
        """Get the answer that should be used (human-modified if approved)."""
        if self.human_approved and self.human_modified_answer:
            return self.human_modified_answer
        return self.answer_text

    def is_ready_for_submission(self) -> bool:
        return self.validation_status in (ValidationStatus.READY, ValidationStatus.READY_WITH_REVIEW)


class AnswerValidationResult(BaseModel):
    """Result of answer validation."""
    model_config = ConfigDict(extra="forbid")

    answer_id: str
    question_id: str

    evidence_supported: bool = False
    unsupported_claims: list[str] = Field(default_factory=list)
    job_relevant: bool = False
    length_valid: bool = True
    option_valid: bool = True
    format_valid: bool = True

    overall_status: ValidationStatus = ValidationStatus.INSUFFICIENT_EVIDENCE
    issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    validated_at: datetime = Field(default_factory=datetime.utcnow)
    validator_version: str = "1.0"


class ApprovedAnswer(BaseModel):
    """Previously approved answer for reuse."""
    model_config = ConfigDict(extra="forbid")

    canonical_id: str
    category: str
    subcategory: str
    approved_answer: str
    evidence_ids: list[str] = Field(default_factory=list)
    applicable_job_families: list[str] = Field(default_factory=list)
    applicable_seniorities: list[str] = Field(default_factory=list)
    answer_type: AnswerType = AnswerType.TEXT
    word_limit: Optional[int] = None
    char_limit: Optional[int] = None
    approval_status: str = "approved"
    version: int = 1
    approved_at: datetime
    approved_by: str
    source_context: str = ""  # Original job context where approved

    def matches_context(self, job_family: str, seniority: str) -> bool:
        """Check if this approved answer is applicable."""
        if self.applicable_job_families and job_family not in self.applicable_job_families:
            return False
        if self.applicable_seniorities and seniority not in self.applicable_seniorities:
            return False
        return True


class HumanReviewRequest(BaseModel):
    """Request for human clarification."""
    model_config = ConfigDict(extra="forbid")

    application_id: str
    question_id: str
    canonical_question_id: str
    original_question: str
    category: str
    subcategory: str
    candidate_evidence_found: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    proposed_draft: str | None = None
    reason_for_escalation: str
    urgency: Literal["low", "medium", "high"] = "medium"
    created_at: datetime = Field(default_factory=datetime.utcnow)
