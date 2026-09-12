from __future__ import annotations

import json
import struct
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .models import (
    Application,
    ApplicationQuestion,
    AuditLog,
    CandidateEntity,
    CandidateFact,
    CandidateRelationship,
    LLMRun,
    Question,
    SystemSetting,
    UserQuestion,
)


# ============================================================
# Helpers
# ============================================================


def normalize_name(value: str) -> str:
    """Lowercase + collapse whitespace/punctuation for dedupe keys."""

    text = str(value or "").lower().strip()

    replacements = {
        ".": " ",
        "-": " ",
        "_": " ",
        "(": " ",
        ")": " ",
        "[": " ",
        "]": " ",
        "/": " ",
        "+": "plus",
        "#": "sharp",
    }

    for source, target in replacements.items():
        text = text.replace(source, target)

    return " ".join(text.split())


def to_json(value: Any) -> str:
    return json.dumps(
        value if value is not None else {},
        ensure_ascii=False,
        default=str,
    )


def from_json(value: str | None) -> Any:
    if not value:
        return None

    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


class QuestionRepository:

    def __init__(
        self,
        session: Session,
    ):
        self.session = session

    def get_by_id(
        self,
        question_id: int,
    ) -> Question | None:

        return self.session.get(
            Question,
            question_id,
        )

    def get_by_semantic_key(
        self,
        semantic_key: str,
    ) -> Question | None:

        statement = select(
            Question
        ).where(
            Question.semantic_key
            == semantic_key
        )

        return self.session.scalar(
            statement
        )

    def get_all(
        self,
    ) -> list[Question]:

        statement = select(
            Question
        )

        return list(
            self.session.scalars(
                statement
            )
        )

    def get_with_embeddings(
        self,
    ) -> list[Question]:

        statement = select(
            Question
        ).where(
            Question.embedding.is_not(None)
        )

        return list(
            self.session.scalars(
                statement
            )
        )

    def get_embedding(
        self,
        question: Question,
    ) -> list[float]:

        if not question.embedding:

            return []

        dimension = (
            question.embedding_dimension
        )

        if not dimension:

            return []

        return list(
            struct.unpack(
                f"<{dimension}f",
                question.embedding,
            )
        )

    def update_answer(
        self,
        semantic_key: str,
        answer: str,
    ) -> Question | None:

        question = (
            self.get_by_semantic_key(
                semantic_key
            )
        )

        if question is None:
            return None

        question.answer = answer

        question.answer_status = (
            "answered"
            if answer.strip()
            else "unanswered"
        )

        question.source = "dashboard"

        self.session.commit()

        self.session.refresh(
            question
        )

        return question


# ============================================================
# Graph repository
# ============================================================


class GraphRepository:

    def __init__(self, session: Session):
        self.session = session

    # --------------------------------------------------------
    # Entities
    # --------------------------------------------------------

    def get_or_create_entity(
        self,
        *,
        entity_type: str,
        name: str,
        description: str | None = None,
        metadata: dict | None = None,
        confidence: float = 1.0,
        source: str | None = None,
    ) -> CandidateEntity:
        normalized = normalize_name(name)

        entity = self.session.scalar(
            select(CandidateEntity).where(
                CandidateEntity.entity_type == entity_type,
                CandidateEntity.normalized_name == normalized,
            )
        )

        if entity is not None:
            return entity

        entity = CandidateEntity(
            entity_type=entity_type,
            name=str(name).strip(),
            normalized_name=normalized,
            description=description,
            metadata_json=to_json(metadata),
            confidence=float(confidence),
            source=source,
        )

        self.session.add(entity)
        self.session.flush()

        return entity

    def find_entities_by_name(
        self,
        text: str,
        *,
        limit: int = 20,
    ) -> list[CandidateEntity]:
        needle = normalize_name(text)

        if not needle:
            return []

        tokens = [
            token
            for token in needle.split()
            if len(token) >= 3
        ]

        if not tokens:
            return []

        conditions = [
            CandidateEntity.normalized_name.contains(token)
            for token in tokens[:6]
        ]

        statement = (
            select(CandidateEntity)
            .where(or_(*conditions))
            .limit(limit)
        )

        return list(self.session.scalars(statement))

    def get_entity(self, entity_id: int) -> CandidateEntity | None:
        return self.session.get(CandidateEntity, entity_id)

    def list_entities(
        self,
        *,
        entity_type: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[CandidateEntity]:
        statement = select(CandidateEntity)

        if entity_type:
            statement = statement.where(
                CandidateEntity.entity_type == entity_type
            )

        statement = (
            statement.order_by(CandidateEntity.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )

        return list(self.session.scalars(statement))

    def count_entities(self, *, entity_type: str | None = None) -> int:
        statement = (
            select(func.count())
            .select_from(CandidateEntity)
        )

        if entity_type:
            statement = statement.where(
                CandidateEntity.entity_type == entity_type
            )

        return int(self.session.scalar(statement) or 0)

    # --------------------------------------------------------
    # Facts
    # --------------------------------------------------------

    def add_fact(
        self,
        *,
        subject_entity_id: int,
        predicate: str,
        object_entity_id: int | None = None,
        object_value: str | None = None,
        value_type: str = "text",
        confidence: float = 1.0,
        source: str | None = None,
        source_reference: str | None = None,
        metadata: dict | None = None,
        context: str = "",
        status: str = "active",
        valid_from=None,
        valid_to=None,
    ) -> CandidateFact:
        existing = self.find_fact(
            subject_entity_id=subject_entity_id,
            predicate=predicate,
            object_entity_id=object_entity_id,
        )

        if existing is not None:
            # Contract §18: same predicate with different context is valid
            # (e.g. lives_in Bhilai vs permanent_home Kurukshetra) only when
            # stored as distinct predicates/contexts. Same triple conflict
            # without temporal disambiguation must not silently overwrite.
            if (
                object_value is not None
                and existing.object_value != object_value
                and not (valid_from or valid_to or getattr(existing, "valid_to", None))
                and (existing.context or "") == (context or "")
            ):
                # Keep existing (higher truth stability); caller must supersede.
                return existing
            if object_value is not None and existing.object_value != object_value:
                existing.object_value = object_value
                existing.value_type = value_type
                existing.confidence = max(
                    existing.confidence,
                    float(confidence),
                )
            if context:
                existing.context = context
            if status:
                existing.status = status
            if valid_from is not None:
                existing.valid_from = valid_from
            if valid_to is not None:
                existing.valid_to = valid_to
            self.session.flush()
            return existing

        fact = CandidateFact(
            subject_entity_id=subject_entity_id,
            predicate=predicate,
            object_entity_id=object_entity_id,
            object_value=object_value,
            value_type=value_type,
            confidence=float(confidence),
            source=source,
            source_reference=source_reference,
            context=context or "",
            status=status or "active",
            valid_from=valid_from,
            valid_to=valid_to,
            metadata_json=to_json(metadata),
        )

        self.session.add(fact)
        self.session.flush()

        return fact

    def find_fact(
        self,
        *,
        subject_entity_id: int,
        predicate: str,
        object_entity_id: int | None = None,
    ) -> CandidateFact | None:
        statement = select(CandidateFact).where(
            CandidateFact.subject_entity_id == subject_entity_id,
            CandidateFact.predicate == predicate,
        )

        if object_entity_id is not None:
            statement = statement.where(
                CandidateFact.object_entity_id == object_entity_id
            )
        else:
            statement = statement.where(
                CandidateFact.object_entity_id.is_(None)
            )

        return self.session.scalar(statement)

    def facts_for_subject(
        self,
        subject_entity_id: int,
        *,
        predicate: str | None = None,
    ) -> list[CandidateFact]:
        statement = select(CandidateFact).where(
            CandidateFact.subject_entity_id == subject_entity_id
        )

        if predicate:
            statement = statement.where(
                CandidateFact.predicate == predicate
            )

        return list(self.session.scalars(statement))

    def count_facts(self) -> int:
        return int(
            self.session.scalar(
                select(func.count()).select_from(CandidateFact)
            )
            or 0
        )

    # --------------------------------------------------------
    # Relationships
    # --------------------------------------------------------

    def add_relationship(
        self,
        *,
        source_entity_id: int,
        relationship_type: str,
        target_entity_id: int,
        confidence: float = 1.0,
        source: str | None = None,
        metadata: dict | None = None,
    ) -> CandidateRelationship:
        existing = self.session.scalar(
            select(CandidateRelationship).where(
                CandidateRelationship.source_entity_id
                == source_entity_id,
                CandidateRelationship.relationship_type
                == relationship_type,
                CandidateRelationship.target_entity_id
                == target_entity_id,
            )
        )

        if existing is not None:
            existing.confidence = max(
                existing.confidence,
                float(confidence),
            )
            self.session.flush()
            return existing

        relationship = CandidateRelationship(
            source_entity_id=source_entity_id,
            relationship_type=relationship_type,
            target_entity_id=target_entity_id,
            confidence=float(confidence),
            source=source,
            metadata_json=to_json(metadata),
        )

        self.session.add(relationship)
        self.session.flush()

        return relationship

    def relationships_for_entity(
        self,
        entity_id: int,
    ) -> list[CandidateRelationship]:
        statement = select(CandidateRelationship).where(
            (CandidateRelationship.source_entity_id == entity_id)
            | (CandidateRelationship.target_entity_id == entity_id)
        )

        return list(self.session.scalars(statement))

    def count_relationships(self) -> int:
        return int(
            self.session.scalar(
                select(func.count()).select_from(
                    CandidateRelationship
                )
            )
            or 0
        )


# ============================================================
# Application repository
# ============================================================


class ApplicationRepository:

    def __init__(self, session: Session):
        self.session = session

    def create_application(
        self,
        *,
        company: str | None = None,
        role: str | None = None,
        location: str | None = None,
        url: str | None = None,
        job_description: str | None = None,
        status: str = "discovered",
        metadata: dict | None = None,
    ) -> Application:
        application = Application(
            company=company,
            role=role,
            location=location,
            url=url,
            job_description=job_description,
            status=status,
            metadata_json=to_json(metadata),
        )

        self.session.add(application)
        self.session.flush()

        return application

    def get_application(
        self,
        application_id: int,
    ) -> Application | None:
        return self.session.get(Application, application_id)

    def list_applications(
        self,
        *,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Application]:
        statement = select(Application)

        if status:
            statement = statement.where(
                Application.status == status
            )

        statement = (
            statement.order_by(Application.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )

        return list(self.session.scalars(statement))

    def upsert_question(
        self,
        application_id: int,
        *,
        field_id: str,
        question: str,
        canonical_key: str | None = None,
        group_name: str | None = None,
        field_kind: str | None = None,
        required: bool = True,
        options: list[str] | None = None,
        position: int = 0,
    ) -> ApplicationQuestion:
        existing = self.session.scalar(
            select(ApplicationQuestion).where(
                ApplicationQuestion.application_id
                == application_id,
                ApplicationQuestion.field_id == field_id,
            )
        )

        if existing is not None:
            existing.question = question
            existing.group_name = group_name or existing.group_name
            existing.required = required
            existing.position = position
            self.session.flush()
            return existing

        row = ApplicationQuestion(
            application_id=application_id,
            field_id=field_id,
            question=question,
            canonical_key=canonical_key,
            group_name=group_name,
            field_kind=field_kind,
            required=required,
            options_json=(
                to_json(options) if options else None
            ),
            position=position,
        )

        self.session.add(row)
        self.session.flush()

        return row

    def questions_for_application(
        self,
        application_id: int,
    ) -> list[ApplicationQuestion]:
        statement = (
            select(ApplicationQuestion)
            .where(
                ApplicationQuestion.application_id
                == application_id
            )
            .order_by(ApplicationQuestion.position)
        )

        return list(self.session.scalars(statement))

    def set_answer(
        self,
        question_row_id: int,
        *,
        answer: str,
        answer_source: str,
        confidence: float = 0.0,
        reasoning: str | None = None,
        graph_fact_ids: list[int] | None = None,
        warnings: list[str] | None = None,
        status: str = "resolved",
    ) -> ApplicationQuestion | None:
        row = self.session.get(ApplicationQuestion, question_row_id)

        if row is None:
            return None

        row.answer = answer
        row.answer_source = answer_source
        row.confidence = float(confidence)
        row.reasoning = reasoning
        row.graph_fact_ids_json = (
            to_json(graph_fact_ids)
            if graph_fact_ids is not None
            else row.graph_fact_ids_json
        )
        row.warnings_json = (
            to_json(warnings) if warnings is not None else row.warnings_json
        )
        row.status = status

        self.session.flush()

        return row


# ============================================================
# User question repository
# ============================================================


class UserQuestionRepository:

    def __init__(self, session: Session):
        self.session = session

    def create(
        self,
        *,
        application_id: int | None,
        question: str,
        reason: str | None = None,
        required: bool = True,
        options: list[str] | None = None,
        application_question_id: int | None = None,
    ) -> UserQuestion:
        row = UserQuestion(
            application_id=application_id,
            application_question_id=application_question_id,
            question=question,
            reason=reason,
            required=required,
            options_json=(
                to_json(options) if options else None
            ),
        )

        self.session.add(row)
        self.session.flush()

        return row

    def get(self, user_question_id: int) -> UserQuestion | None:
        return self.session.get(UserQuestion, user_question_id)

    def pending(
        self,
        *,
        application_id: int | None = None,
        limit: int = 100,
    ) -> list[UserQuestion]:
        statement = select(UserQuestion).where(
            UserQuestion.status == "pending"
        )

        if application_id:
            statement = statement.where(
                UserQuestion.application_id == application_id
            )

        statement = (
            statement.order_by(UserQuestion.created_at.asc())
            .limit(limit)
        )

        return list(self.session.scalars(statement))

    def set_status(
        self,
        user_question_id: int,
        status: str,
        *,
        answer: str | None = None,
    ) -> UserQuestion | None:
        from datetime import datetime, timezone

        row = self.session.get(UserQuestion, user_question_id)

        if row is None:
            return None

        row.status = status
        row.answer = answer

        if status == "answered":
            row.answered_at = datetime.now(timezone.utc)

        self.session.flush()

        return row


# ============================================================
# LLM run repository
# ============================================================


class LLMRunRepository:

    def __init__(self, session: Session):
        self.session = session

    def log_run(
        self,
        *,
        provider: str,
        model: str,
        purpose: str | None = None,
        application_id: int | None = None,
        request_id: str | None = None,
        latency_ms: int | None = None,
        status: str,
        error: str | None = None,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
    ) -> LLMRun:
        run = LLMRun(
            provider=provider,
            model=model,
            purpose=purpose,
            application_id=application_id,
            request_id=request_id,
            latency_ms=latency_ms,
            status=status,
            error=(error or None),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
        )

        self.session.add(run)
        self.session.flush()

        return run

    def recent(
        self,
        *,
        limit: int = 50,
        provider: str | None = None,
    ) -> list[LLMRun]:
        statement = select(LLMRun)

        if provider:
            statement = statement.where(
                LLMRun.provider == provider
            )

        statement = (
            statement.order_by(LLMRun.created_at.desc())
            .limit(limit)
        )

        return list(self.session.scalars(statement))

    def counts_by_provider(self) -> dict[str, int]:
        rows = self.session.execute(
            select(LLMRun.provider, func.count())
            .group_by(LLMRun.provider)
        )

        return {provider: count for provider, count in rows}


# ============================================================
# Audit log repository
# ============================================================


class AuditLogRepository:

    def __init__(self, session: Session):
        self.session = session

    def record(
        self,
        *,
        action: str,
        actor: str = "system",
        entity_type: str | None = None,
        entity_id: str | None = None,
        application_id: int | None = None,
        details: dict | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            application_id=application_id,
            details_json=to_json(details) if details else None,
        )

        self.session.add(entry)
        self.session.flush()

        return entry

    def recent(
        self,
        *,
        limit: int = 50,
    ) -> list[AuditLog]:
        statement = (
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )

        return list(self.session.scalars(statement))


# ============================================================
# System settings repository
# ============================================================


class SystemSettingRepository:

    def __init__(self, session: Session):
        self.session = session

    def get(self, key: str) -> str | None:
        setting = self.session.get(SystemSetting, key)

        if setting is None:
            return None

        return setting.value

    def set(self, key: str, value: str) -> SystemSetting:
        setting = self.session.get(SystemSetting, key)

        if setting is None:
            setting = SystemSetting(key=key, value=value)
            self.session.add(setting)
        else:
            setting.value = value

        self.session.flush()

        return setting

    def all_settings(self) -> dict[str, str]:
        rows = self.session.scalars(select(SystemSetting))
        return {row.key: (row.value or "") for row in rows}
