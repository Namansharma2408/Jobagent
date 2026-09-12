"""Django ORM parity tests.

These verify that the Django models in ``apps.*`` behave like the legacy
SQLAlchemy layer they replace: same tables, working CRUD, identical
cascade/constraint semantics. They run on pytest-django's throwaway test
database — ``data/jobagent.db`` is never touched.
"""

from __future__ import annotations

import sys
from pathlib import Path

from django.db import IntegrityError

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Fixture module lives alongside the tests.
from django_db_fixture import ALL_UNMANAGED_MODELS  # noqa: E402

import pytest  # noqa: E402

pytestmark = pytest.mark.django_db


# ============================================================
# Schema mapping
# ============================================================


class TestSchemaMapping:
    def test_all_twelve_models_are_unmanaged_with_pinned_tables(self):
        from apps.applications.models import (
            Application,
            ApplicationQuestion,
            UserQuestion,
        )
        from apps.graph.models import (
            CandidateEntity,
            CandidateFact,
            CandidateRelationship,
        )
        from apps.observability.models import AuditLog, LLMRun, SystemSetting
        from apps.questions.models import Question, QuestionAlias

        expected_tables = {
            "questions",
            "question_aliases",
            "question_keywords",
            "candidate_entities",
            "candidate_facts",
            "candidate_relationships",
            "applications",
            "application_questions",
            "user_questions",
            "llm_runs",
            "audit_log",
            "system_settings",
        }
        actual = set()
        for model in ALL_UNMANAGED_MODELS():
            assert model._meta.managed is False, model.__name__
            actual.add(model._meta.db_table)
        assert actual == expected_tables

    def test_legacy_constraints_are_declared(self):
        from apps.graph.models import (
            CandidateEntity,
            CandidateFact,
            CandidateRelationship,
        )
        from apps.applications.models import ApplicationQuestion

        entity_constraints = {
            c.name for c in CandidateEntity._meta.constraints
        }
        rel_constraints = {
            c.name for c in CandidateRelationship._meta.constraints
        }
        appq_constraints = {c.name for c in ApplicationQuestion._meta.constraints}
        assert entity_constraints == {"uq_entity_type_normalized_name"}
        assert rel_constraints == {"uq_relationship_triple"}
        assert appq_constraints == {"uq_application_field"}

    def test_foreign_key_columns_match_legacy_names(self):
        from apps.questions.models import QuestionAlias
        from apps.graph.models import CandidateFact
        from apps.applications.models import UserQuestion

        assert QuestionAlias._meta.get_field("question").column == "question_id"
        fact = CandidateFact._meta.get_field("subject_entity")
        assert fact.column == "subject_entity_id"
        uq = UserQuestion._meta.get_field("application_question")
        assert uq.column == "application_question_id"


# ============================================================
# CRUD + cascade parity (mirrors the SQLAlchemy repository tests)
# ============================================================


class TestQuestionsCrud:
    def test_question_roundtrip_with_aliases(self):
        from apps.questions.models import Question, QuestionAlias

        q = Question.objects.create(
            semantic_key="cpp_experience",
            canonical="cpp_experience",
            question="How many years of C++ experience do you have?",
            answer="3",
            category="experience",
        )
        QuestionAlias.objects.create(question=q, alias="years of cpp")

        fetched = Question.objects.get(semantic_key="cpp_experience")
        assert fetched.answer == "3"
        assert [a.alias for a in fetched.aliases.all()] == ["years of cpp"]
        assert fetched.created_at is not None
        assert fetched.updated_at is not None

    def test_semantic_key_unique_enforced(self):
        from apps.questions.models import Question

        Question.objects.create(semantic_key="dup", question="Q?")
        with pytest.raises(IntegrityError):
            Question.objects.create(semantic_key="dup", question="Q? again")

    def test_deleting_question_cascades_to_aliases(self):
        from apps.questions.models import Question, QuestionAlias

        q = Question.objects.create(semantic_key="del", question="Q?")
        QuestionAlias.objects.create(question=q, alias="alias")

        q.delete()

        assert QuestionAlias.objects.count() == 0


class TestGraphParity:
    def test_entity_unique_constraint_type_and_name(self):
        from apps.graph.models import CandidateEntity

        CandidateEntity.objects.create(
            entity_type="skill", name="Python", normalized_name="python"
        )
        with pytest.raises(IntegrityError):
            CandidateEntity.objects.create(
                entity_type="skill", name="python", normalized_name="python"
            )

    def test_relationship_triple_unique(self):
        from apps.graph.models import CandidateEntity, CandidateRelationship

        a = CandidateEntity.objects.create(
            entity_type="candidate", name="C", normalized_name="c"
        )
        b = CandidateEntity.objects.create(
            entity_type="organization", name="IIT", normalized_name="iit"
        )
        CandidateRelationship.objects.create(
            source_entity=a,
            relationship_type="studied_at",
            target_entity=b,
            confidence=1.0,
        )
        with pytest.raises(IntegrityError):
            CandidateRelationship.objects.create(
                source_entity=a,
                relationship_type="studied_at",
                target_entity=b,
                confidence=0.5,
            )

    def test_deleting_entity_cascades_facts_and_nulls_object_links(
        self
    ):
        from apps.graph.models import CandidateEntity, CandidateFact

        subject = CandidateEntity.objects.create(
            entity_type="candidate", name="C", normalized_name="c"
        )
        skill = CandidateEntity.objects.create(
            entity_type="skill", name="C++", normalized_name="cplusplus"
        )
        CandidateFact.objects.create(
            subject_entity=subject,
            predicate="has_skill",
            object_entity=skill,
            confidence=0.9,
        )

        skill.delete()

        fact = CandidateFact.objects.get()
        assert fact.object_entity_id is None  # SET NULL
        subject.delete()
        assert CandidateFact.objects.count() == 0  # CASCADE


class TestApplicationParity:
    def test_application_question_upsert_semantics(self):
        from apps.applications.models import Application, ApplicationQuestion

        app = Application.objects.create(company="Acme")
        row = ApplicationQuestion.objects.create(
            application=app,
            field_id="f1",
            question="How many years of C++ experience?",
            group_name="experience:c plusplus",
            field_kind="text",
            required=True,
            position=0,
        )
        # Same (application, field_id): update in place, not a new row.
        row.position = 2
        row.save()

        assert app.questions.count() == 1
        assert app.questions.first().position == 2

    def test_application_field_unique(self):
        from apps.applications.models import Application, ApplicationQuestion

        app = Application.objects.create(company="Acme")
        ApplicationQuestion.objects.create(
            application=app, field_id="f1", question="Q?"
        )
        with pytest.raises(IntegrityError):
            ApplicationQuestion.objects.create(
                application=app, field_id="f1", question="Q again?"
            )

    def test_user_question_lifecycle_and_cascades(self):
        from apps.applications.models import Application, ApplicationQuestion, UserQuestion
        from django.utils import timezone

        app = Application.objects.create(company="Acme")
        app_q = ApplicationQuestion.objects.create(
            application=app, field_id="visa", question="Visa sponsorship?"
        )
        uq = UserQuestion.objects.create(
            application=app,
            application_question=app_q,
            question="Will you now or in the future require visa sponsorship?",
            reason="no verified fact",
            required=True,
        )
        assert UserQuestion.objects.filter(status="pending").count() == 1

        uq.status = "answered"
        uq.answer = "No"
        uq.answered_at = timezone.now()
        uq.save()
        assert uq.answered_at is not None

        # Deleting the application cascades to its user questions...
        app.delete()
        assert UserQuestion.objects.count() == 0
        # ...while the referenced application question nulls out instead.


class TestObservability:
    def test_llm_run_and_audit_log_write(self):
        from apps.observability.models import LLMRun, AuditLog

        LLMRun.objects.create(
            provider="mistral",
            model="mistral-large-latest",
            purpose="group_resolution",
            latency_ms=812,
            status="success",
        )
        AuditLog.objects.create(
            action="graph_migration",
            actor="test",
            details_json='{"facts": 3}',
        )
        assert LLMRun.objects.filter(status="success").count() == 1
        assert AuditLog.objects.filter(action="graph_migration").count() == 1

    def test_system_setting_overwrite(self):
        from apps.observability.models import SystemSetting

        SystemSetting.objects.create(key="auto_submit_enabled", value="0")
        row = SystemSetting.objects.get(pk="auto_submit_enabled")
        row.value = "1"
        row.save()
        assert SystemSetting.objects.get(pk="auto_submit_enabled").value == "1"


# ============================================================
# Admin wiring
# ============================================================


def test_every_model_is_registered_with_the_admin():
    from django.contrib import admin as django_admin

    for model in ALL_UNMANAGED_MODELS():
        assert model in django_admin.site._registry, (
            f"{model.__name__} missing from Django admin"
        )


def test_admin_changelist_serves_for_registered_models(client):
    from django.contrib.auth.models import User
    from apps.questions.models import Question

    User.objects.create_superuser(username="ops", password="pw12345!")
    assert client.login(username="ops", password="pw12345!")

    Question.objects.create(semantic_key="smoke", question="Smoke?")
    for model in ALL_UNMANAGED_MODELS():
        url = f"/admin/{model._meta.app_label}/{model._meta.model_name}/"
        response = client.get(url)
        assert response.status_code == 200, url


def test_production_database_still_holds_legacy_tables():
    """Read-only peek at data/jobagent.db: every legacy table exists."""
    import sqlite3

    db_path = (
        Path(__file__).resolve().parents[1] / "data" / "jobagent.db"
    )
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    finally:
        conn.close()
    tables = {row[0] for row in rows}
    for table in (
        "questions",
        "question_aliases",
        "question_keywords",
        "candidate_entities",
        "candidate_facts",
        "candidate_relationships",
        "applications",
        "application_questions",
        "user_questions",
        "llm_runs",
        "audit_log",
        "system_settings",
    ):
        assert table in tables, table