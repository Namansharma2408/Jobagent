from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .engine import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    semantic_key: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    canonical: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    question: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    answer: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )

    answer_status: Mapped[str] = mapped_column(
        String(30),
        default="unanswered",
        nullable=False,
        index=True,
    )

    # Contract §6: exactly one answer mode per question.
    answer_mode: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )

    # Contract §3/§15: canonical fact keys this question resolves from.
    canonical_fact_keys: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    technology: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    frequency: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        index=True,
    )

    required_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    optional_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    company_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    question_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # --------------------------------------------------------
    # Embedding
    # --------------------------------------------------------

    embedding: Mapped[bytes | None] = mapped_column(
        LargeBinary,
        nullable=True,
    )

    embedding_model: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    embedding_dimension: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    embedding_updated_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
    )

    # --------------------------------------------------------
    # Timestamps
    # --------------------------------------------------------

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    aliases: Mapped[list["QuestionAlias"]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
    )

    keywords: Mapped[list["QuestionKeyword"]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
    )


class QuestionAlias(Base):
    __tablename__ = "question_aliases"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    question_id: Mapped[int] = mapped_column(
        ForeignKey(
            "questions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    alias: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    question: Mapped[Question] = relationship(
        back_populates="aliases",
    )


# ============================================================
# Knowledge Graph
# ============================================================

class CandidateEntity(Base):
    __tablename__ = "candidate_entities"
    __table_args__ = (
        UniqueConstraint(
            "entity_type",
            "normalized_name",
            name="uq_entity_type_normalized_name",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    entity_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    normalized_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    metadata_json: Mapped[str] = mapped_column(
        Text,
        default="{}",
        nullable=False,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class CandidateFact(Base):
    __tablename__ = "candidate_facts"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    subject_entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "candidate_entities.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    predicate: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    object_entity_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "candidate_entities.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    object_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    value_type: Mapped[str] = mapped_column(
        String(30),
        default="text",
        nullable=False,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    source_reference: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    valid_from: Mapped[datetime | None] = mapped_column(
        nullable=True,
    )

    valid_to: Mapped[datetime | None] = mapped_column(
        nullable=True,
    )

    # Contract §1: context-specific facts remain context-specific.
    context: Mapped[str] = mapped_column(
        String(255),
        default="",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        nullable=False,
        index=True,
    )

    metadata_json: Mapped[str] = mapped_column(
        Text,
        default="{}",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class CandidateRelationship(Base):
    __tablename__ = "candidate_relationships"
    __table_args__ = (
        UniqueConstraint(
            "source_entity_id",
            "relationship_type",
            "target_entity_id",
            name="uq_relationship_triple",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    source_entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "candidate_entities.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    relationship_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    target_entity_id: Mapped[int] = mapped_column(
        ForeignKey(
            "candidate_entities.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    metadata_json: Mapped[str] = mapped_column(
        Text,
        default="{}",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


# ============================================================
# Applications
# ============================================================

class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    company: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    role: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    location: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    job_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="discovered",
        nullable=False,
        index=True,
    )

    metadata_json: Mapped[str] = mapped_column(
        Text,
        default="{}",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    questions: Mapped[list["ApplicationQuestion"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )


class ApplicationQuestion(Base):
    __tablename__ = "application_questions"
    __table_args__ = (
        UniqueConstraint(
            "application_id",
            "field_id",
            name="uq_application_field",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    application_id: Mapped[int] = mapped_column(
        ForeignKey(
            "applications.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    field_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    question: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    canonical_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    group_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    field_kind: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    required: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    options_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    answer: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    answer_source: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    # Contract §6 + §17: answer mode + provenance for every answer.
    answer_mode: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    reasoning: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    graph_fact_ids_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="unresolved",
        nullable=False,
        index=True,
    )

    warnings_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    position: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    application: Mapped[Application] = relationship(
        back_populates="questions",
    )


# ============================================================
# Human-in-the-loop
# ============================================================

class UserQuestion(Base):
    __tablename__ = "user_questions"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    application_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "applications.id",
            ondelete="CASCADE",
        ),
        nullable=True,
        index=True,
    )

    application_question_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "application_questions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    question: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Contract §16: escalation queue category
    # (missing_fact / ambiguous / legal / dynamic / low_confidence / company_specific).
    escalation_reason: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    required: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    options_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
        index=True,
    )

    answer: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
    )

    answered_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
    )


# ============================================================
# Observability
# ============================================================

class LLMRun(Base):
    __tablename__ = "llm_runs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    provider: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    purpose: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    application_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "applications.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    request_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    latency_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    tokens_in: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    tokens_out: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
        index=True,
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    actor: Mapped[str] = mapped_column(
        String(50),
        default="system",
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    entity_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    entity_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    application_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    details_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        nullable=False,
        index=True,
    )


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(
        String(100),
        primary_key=True,
    )

    value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class QuestionKeyword(Base):
    __tablename__ = "question_keywords"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    question_id: Mapped[int] = mapped_column(
        ForeignKey(
            "questions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    keyword: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    question: Mapped[Question] = relationship(
        back_populates="keywords",
    )