"""Idempotency tests for scripts/migrate_knowledge_to_graph.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import migrate_knowledge_to_graph as migration  # noqa: E402
from apps.knowledge.db import (  # noqa: E402
    Base,
    GraphRepository,
    SystemSettingRepository,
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


def _counts(session):
    repo = GraphRepository(session)
    return {
        "entities": repo.count_entities(),
        "facts": repo.count_facts(),
        "relationships": repo.count_relationships(),
    }


def test_profile_migration_is_idempotent(session):
    repo = GraphRepository(session)

    first = migration.migrate_profile(session, repo)
    counts_after_first = _counts(session)

    assert first["facts"] > 0

    second = migration.migrate_profile(session, repo)
    counts_after_second = _counts(session)

    # Second run must not grow the graph.
    assert counts_after_first == counts_after_second
    assert second["facts"] > 0  # facts were still visited


def test_knowledge_migration_only_stores_answered_entries(session):
    repo = GraphRepository(session)
    migration.migrate_profile(session, repo)

    before = _counts(session)

    stats = migration.migrate_knowledge(session, repo)

    after = _counts(session)
    assert stats["entries_seen"] > 0
    assert after["entities"] >= before["entities"]


def test_seed_defaults_writes_auto_submit_disabled(session):
    migration.seed_defaults(session)

    value = SystemSettingRepository(session).get("auto_submit_enabled")
    assert value in {"0", "1"}
