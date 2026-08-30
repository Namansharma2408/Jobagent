"""Foundation tests: models, repositories, FTS5, config.

All tests run against an in-memory SQLite database — the production
data/jobagent.db is never touched.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.knowledge.db import (  # noqa: E402
    ApplicationQuestion,
    ApplicationRepository,
    AuditLogRepository,
    Base,
    GraphRepository,
    LLMRunRepository,
    Question,
    SystemSettingRepository,
    UserQuestionRepository,
    ensure_fts,
    from_json,
    normalize_name,
    rebuild_fts,
    search_question_ids,
    to_json,
)


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        future=True,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory()


# ============================================================
# Helpers
# ============================================================


def test_normalize_name_collapses_punctuation_and_case():
    assert normalize_name("C++") == "cplusplus"
    assert normalize_name("IIT Bhilai") == "iit bhilai"
    assert normalize_name("  Fast-API_Kit ") == "fast api kit"
    assert normalize_name("") == ""


def test_json_round_trip():
    payload = {"a": 1, "b": ["x", "y"]}
    assert from_json(to_json(payload)) == payload
    assert from_json(None) is None
    assert from_json("not json") is None


# ============================================================
# Graph repository
# ============================================================


class TestGraphRepository:
    def test_get_or_create_entity_dedupes(self, session):
        repo = GraphRepository(session)

        first = repo.get_or_create_entity(
            entity_type="skill", name="Python", source="profile"
        )
        second = repo.get_or_create_entity(
            entity_type="skill", name="  python ", source="profile"
        )

        assert first.id == second.id
        assert repo.count_entities() == 1

    def test_same_name_different_type_is_distinct(self, session):
        repo = GraphRepository(session)

        skill = repo.get_or_create_entity(entity_type="skill", name="Docker")
        tool = repo.get_or_create_entity(entity_type="tool", name="Docker")

        assert skill.id != tool.id
        assert repo.count_entities() == 2

    def test_add_fact_idempotent(self, session):
        repo = GraphRepository(session)
        candidate = repo.get_or_create_entity(
            entity_type="candidate", name="Naman Sharma"
        )
        cpp = repo.get_or_create_entity(entity_type="language", name="C++")

        fact_one = repo.add_fact(
            subject_entity_id=candidate.id,
            predicate="has_skill",
            object_entity_id=cpp.id,
            source="profile",
        )
        fact_two = repo.add_fact(
            subject_entity_id=candidate.id,
            predicate="has_skill",
            object_entity_id=cpp.id,
            source="profile",
        )

        assert fact_one.id == fact_two.id
        assert repo.count_facts() == 1

    def test_primitive_fact_round_trip(self, session):
        repo = GraphRepository(session)
        candidate = repo.get_or_create_entity(
            entity_type="candidate", name="Candidate"
        )

        repo.add_fact(
            subject_entity_id=candidate.id,
            predicate="graduation_year",
            object_value="2027",
            value_type="number",
            source="profile",
        )
        fetched = repo.find_fact(
            subject_entity_id=candidate.id,
            predicate="graduation_year",
        )

        assert fetched is not None
        assert fetched.object_value == "2027"
        assert fetched.value_type == "number"

    def test_relationship_triple_dedupes(self, session):
        repo = GraphRepository(session)
        candidate = repo.get_or_create_entity(
            entity_type="candidate", name="Candidate"
        )
        school = repo.get_or_create_entity(
            entity_type="organization", name="IIT Bhilai"
        )

        one = repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="studied_at",
            target_entity_id=school.id,
            source="profile",
        )
        two = repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="studied_at",
            target_entity_id=school.id,
            source="profile",
        )

        assert one.id == two.id
        assert repo.count_relationships() == 1

    def test_find_entities_by_name_matches_tokens(self, session):
        repo = GraphRepository(session)
        repo.get_or_create_entity(entity_type="skill", name="PostgreSQL")
        repo.get_or_create_entity(entity_type="organization", name="IIT Bhilai")
        repo.get_or_create_entity(entity_type="skill", name="Docker")

        matches = repo.find_entities_by_name("how many years of postgresql")

        names = {entity.name for entity in matches}
        assert "PostgreSQL" in names
        assert "Docker" not in names

    def test_facts_for_subject_filters_predicate(self, session):
        repo = GraphRepository(session)
        candidate = repo.get_or_create_entity(
            entity_type="candidate", name="Candidate"
        )

        repo.add_fact(
            subject_entity_id=candidate.id,
            predicate="graduation_year",
            object_value="2027",
        )
        repo.add_fact(
            subject_entity_id=candidate.id, predicate="cgpa", object_value="8.5"
        )

        facts = repo.facts_for_subject(candidate.id, predicate="graduation_year")

        assert len(facts) == 1
        assert facts[0].object_value == "2027"


# ============================================================
# Application / user question / LLM run / settings repos
# ============================================================


class TestApplicationRepository:
    def test_create_and_list_applications(self, session):
        repo = ApplicationRepository(session)

        app = repo.create_application(
            company="Acme",
            role="Backend Engineer",
            status="discovered",
            metadata={"source": "linkedin"},
        )

        listed = repo.list_applications()

        assert len(listed) == 1
        assert listed[0].company == "Acme"
        assert app.status == "discovered"

    def test_upsert_question_creates_then_updates(self, session):
        repo = ApplicationRepository(session)
        app = repo.create_application(company="Acme")

        row = repo.upsert_question(
            app.id,
            field_id="f1",
            question="How many years of C++ experience?",
            group_name="experience:c plusplus",
            field_kind="text",
            required=True,
            options=["0", "1-3"],
            position=0,
        )
        same = repo.upsert_question(
            app.id,
            field_id="f1",
            question="How many years of C++ experience?",
            group_name="experience:c plusplus",
            position=2,
        )

        assert row.id == same.id
        questions = repo.questions_for_application(app.id)
        assert len(questions) == 1
        assert questions[0].position == 2

    def test_set_answer_records_source_and_warnings(self, session):
        repo = ApplicationRepository(session)
        app = repo.create_application(company="Acme")
        row = repo.upsert_question(app.id, field_id="f1", question="Q?")

        updated = repo.set_answer(
            row.id,
            answer="3 years",
            answer_source="graph_fact",
            confidence=0.97,
            reasoning="experience_years:c plusplus",
            graph_fact_ids=[11, 12],
            warnings=["none"],
        )

        assert updated.status == "resolved"
        assert updated.answer_source == "graph_fact"
        assert updated.graph_fact_ids_json is not None

    def test_question_cascade_delete(self, session):
        repo = ApplicationRepository(session)
        app = repo.create_application(company="Acme")
        repo.upsert_question(app.id, field_id="f1", question="Q?")

        session.delete(repo.get_application(app.id))
        session.flush()

        remaining = (
            session.query(ApplicationQuestion).count()
        )
        assert remaining == 0


class TestUserQuestionRepository:
    def test_pending_lifecycle(self, session):
        repo = UserQuestionRepository(session)
        apps = ApplicationRepository(session)
        app = apps.create_application(company="Acme")

        row = repo.create(
            application_id=app.id,
            question="Will you now or in the future require visa sponsorship?",
            reason="no verified fact",
            required=True,
            options=["Yes", "No"],
        )

        pending = repo.pending(application_id=app.id)
        assert [p.id for p in pending] == [row.id]

        answered = repo.set_status(row.id, "answered", answer="No")
        skipped = repo.create(
            application_id=None, question="optional?", required=False
        )
        repo.set_status(skipped.id, "skipped")

        assert answered.answered_at is not None
        assert answered.answer == "No"
        assert repo.pending(application_id=app.id) == []


class TestLLMRunRepository:
    def test_log_run_and_provider_counts(self, session):
        repo = LLMRunRepository(session)

        repo.log_run(
            provider="mistral",
            model="mistral-large-latest",
            purpose="group_resolution",
            latency_ms=812,
            status="success",
        )
        failed = repo.log_run(
            provider="ollama",
            model="gpt-oss:20b",
            status="error",
            error="connection refused",
        )

        recent = repo.recent(limit=10)
        counts = repo.counts_by_provider()

        assert len(recent) == 2
        assert counts == {"mistral": 1, "ollama": 1}
        assert failed.error == "connection refused"


class TestSettingsAndAudit:
    def test_setting_set_overwrites(self, session):
        repo = SystemSettingRepository(session)

        repo.set("auto_submit_enabled", "0")
        assert repo.get("auto_submit_enabled") == "0"

        repo.set("auto_submit_enabled", "1")
        assert repo.get("auto_submit_enabled") == "1"

    def test_audit_record(self, session):
        repo = AuditLogRepository(session)

        entry = repo.record(
            action="graph_migration",
            actor="test",
            application_id=None,
            details={"facts": 3},
        )

        recent = repo.recent(limit=5)
        assert entry.action == "graph_migration"
        assert len(recent) == 1


# ============================================================
# FTS5 index
# ============================================================


class TestFTSIndex:
    @staticmethod
    def _make_engine():
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            future=True,
        )
        Base.metadata.create_all(engine)
        return engine

    def test_ensure_fts_creates_once_and_indexes_text(self):
        engine = self._make_engine()
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        local_session = factory()

        local_session.add(
            Question(
                semantic_key="cpp_experience",
                canonical="cpp_experience",
                question="How many years of C++ experience do you have?",
                answer="3",
            )
        )
        visa = Question(
            semantic_key="visa_answer",
            canonical="visa_answer",
            question="Do you need sponsorship?",
            answer="No, I do not require visa sponsorship.",
        )
        local_session.add(visa)
        local_session.commit()

        created_first = ensure_fts(engine)
        created_second = ensure_fts(engine)

        assert created_first is True
        assert created_second is False

        # Question text is searchable.
        assert search_question_ids(engine, "years of C++ experience") == [
            local_session.query(Question).filter_by(semantic_key="cpp_experience").one().id
        ]

        # Answer text is indexed too, so recall works even when the
        # question wording is unusual.
        assert search_question_ids(engine, "visa sponsorship") == [visa.id]

    def test_rebuild_is_the_deterministic_sync_point(self):
        engine = self._make_engine()
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        local_session = factory()

        row = Question(
            semantic_key="react_question",
            canonical="react_question",
            question="Describe your React project experience.",
            answer="",
        )
        local_session.add(row)
        local_session.commit()

        assert rebuild_fts(engine) == 1

        # Inserts are invisible until a rebuild — that is the design.
        local_session.add(
            Question(
                semantic_key="vue_question",
                canonical="vue_question",
                question="Tell me about your Vue.js experience.",
                answer="",
            )
        )
        local_session.commit()
        assert search_question_ids(engine, "Vue.js") == []

        assert rebuild_fts(engine) == 2
        assert len(search_question_ids(engine, "Vue.js")) == 1

        # Updates are picked up by the same deterministic rebuild.
        row.question = "Describe your Svelte project experience."
        row.canonical = "svelte_question"
        local_session.commit()
        rebuild_fts(engine)

        assert search_question_ids(engine, "React") == []
        assert len(search_question_ids(engine, "Svelte")) == 1

        # Deletes likewise — and the join-back means stale postings can
        # never surface an id that no longer exists.
        local_session.delete(row)
        local_session.commit()
        rebuild_fts(engine)

        assert search_question_ids(engine, "Svelte") == []
        assert len(search_question_ids(engine, "Vue.js")) == 1

    def test_search_handles_empty_and_hostile_input(self):
        engine = self._make_engine()
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        local_session = factory()

        docker = Question(
            semantic_key="docker",
            canonical="docker",
            question="Have you used Docker in production?",
            answer="Yes",
        )
        local_session.add(docker)
        local_session.commit()
        ensure_fts(engine)

        assert search_question_ids(engine, "") == []
        assert search_question_ids(engine, "   ") == []

        # FTS5 query syntax smuggled in user input must not crash the
        # MATCH — tokens are neutralised before querying.
        result = search_question_ids(
            engine, 'docker" OR question:("x" OR "y") NEAR'
        )
        assert isinstance(result, list)

        assert search_question_ids(engine, "Docker production") == [docker.id]


# ============================================================
# Config safety
# ============================================================


def test_settings_default_auto_submit_disabled(monkeypatch):
    monkeypatch.delenv("AUTO_SUBMIT_ENABLED", raising=False)

    import importlib

    from apps.core import config as config_module

    importlib.reload(config_module)

    try:
        assert config_module.settings.auto_submit_enabled is False
    finally:
        importlib.reload(config_module)


def test_settings_reads_env_overrides(monkeypatch):
    monkeypatch.setenv("AUTO_SUBMIT_ENABLED", "true")
    monkeypatch.setenv("OLLAMA_URL", "http://example.invalid:11434")
    monkeypatch.setenv("MISTRAL_MODEL", "mistral-small-latest")

    import importlib

    from apps.core import config as config_module

    importlib.reload(config_module)

    try:
        assert config_module.settings.auto_submit_enabled is True
        assert (
            config_module.settings.ollama_chat_url
            == "http://example.invalid:11434/api/chat"
        )
        assert config_module.settings.mistral_model == "mistral-small-latest"
    finally:
        monkeypatch.delenv("AUTO_SUBMIT_ENABLED", raising=False)
        monkeypatch.delenv("OLLAMA_URL", raising=False)
        monkeypatch.delenv("MISTRAL_MODEL", raising=False)
        importlib.reload(config_module)


def test_retrieval_weights_present():
    from apps.core.config import RetrievalWeights

    weights = RetrievalWeights()

    assert weights.semantic > 0
    assert weights.fts > 0
    assert weights.entity_mismatch_penalty <= 1.0
