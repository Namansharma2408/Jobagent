"""Migrate knowledge.json + profile.json into the SQLite knowledge graph.

Idempotent: entities are deduped by (entity_type, normalized_name), facts
by (subject, predicate, object). Re-running only updates values.

Usage:

    python scripts/migrate_knowledge_to_graph.py            # live DB
    python scripts/migrate_knowledge_to_graph.py --db PATH  # dry-run copy
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import create_engine, select

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.core.config import settings  # noqa: E402
from apps.knowledge.db import (  # noqa: E402
    ApplicationRepository,
    AuditLogRepository,
    Base,
    CandidateEntity,
    GraphRepository,
    SystemSettingRepository,
    engine,
    get_session,
)

KNOWLEDGE_PATH = ROOT / "config" / "knowledge.json"
PROFILE_PATH = ROOT / "config" / "profile.json"


def _as_float(value) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _clean(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


# ============================================================
# Profile → graph
# ============================================================


def migrate_profile(session, repo: GraphRepository) -> dict:
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))

    candidate = repo.get_or_create_entity(
        entity_type="candidate",
        name=profile.get("name") or "Candidate",
        source="profile",
    )

    stats = {"entities": 0, "facts": 0}

    def entity(entity_type: str, name):
        value = _clean(name)
        if not value:
            return None
        created = repo.get_or_create_entity(
            entity_type=entity_type,
            name=value,
            source="profile",
        )
        stats["entities"] += 1
        return created

    def fact(predicate, *, obj=None, value=None, value_type="text"):
        object_entity_id = None
        if obj is not None:
            object_entity_id = obj.id
        elif value is None:
            return None
        repo.add_fact(
            subject_entity_id=candidate.id,
            predicate=predicate,
            object_entity_id=object_entity_id,
            object_value=(
                str(value) if value is not None else None
            ),
            value_type=value_type,
            confidence=1.0,
            source="profile",
        )
        stats["facts"] += 1

    # --- identity (primitive facts) -------------------------
    for predicate, key in (
        ("email", "email"),
        ("phone", "phone"),
        ("phone_country_code", "phone_country_code"),
        ("location", "location"),
        ("current_city", "current_city"),
        ("nationality", "nationality"),
        ("date_of_birth", "date_of_birth"),
        ("citizenship", "citizenship"),
        ("linkedin_url", "linkedin"),
        ("github_url", "github"),
        ("portfolio_url", "portfolio"),
    ):
        value = _clean(profile.get(key))
        if value:
            fact(predicate, value=value)

    # --- education ------------------------------------------
    university = entity("organization", profile.get("university"))
    degree = entity(
        "degree", profile.get("education") or profile.get("degree")
    )

    if university is not None:
        fact("studied_at", obj=university)
        repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="studied_at",
            target_entity_id=university.id,
            source="profile",
        )

    graduation_year = _clean(
        profile.get("graduation_year")
        or profile.get("expected_graduation")
    )

    if graduation_year:
        fact("graduation_year", value=graduation_year, value_type="number")

    field = entity("domain", profile.get("field_of_study"))
    if field is not None and degree is not None:
        repo.add_relationship(
            source_entity_id=degree.id,
            relationship_type="has_field",
            target_entity_id=field.id,
            source="profile",
        )

    cgpa = _as_float(profile.get("cgpa"))
    if cgpa is not None:
        fact("cgpa", value=str(cgpa), value_type="number")

    # --- skills + per-skill experience ----------------------
    skill_experience = profile.get("skill_experience_years") or {}

    for skill_name in profile.get("skills") or []:
        skill = entity("skill", skill_name)
        if skill is None:
            continue
        fact("has_skill", obj=skill)
        repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="has_skill",
            target_entity_id=skill.id,
            source="profile",
        )

    for language in profile.get("programming_languages") or []:
        skill = entity("language", language)
        if skill is None:
            continue
        fact("has_language", obj=skill)
        repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="has_skill",
            target_entity_id=skill.id,
            source="profile",
        )

    for skill_name, years in skill_experience.items():
        skill = entity("skill", skill_name)
        if skill is None:
            continue
        fact(
            f"experience_years:{skill.normalized_name}",
            value=str(_as_float(years) or 0),
            value_type="number",
        )
        repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="has_experience_with",
            target_entity_id=skill.id,
            source="profile",
        )

    total_years = _as_float(profile.get("experience_years"))
    if total_years is not None:
        fact(
            "total_experience_years",
            value=str(total_years),
            value_type="number",
        )

    # --- work ------------------------------------------------
    current_company = entity("organization", profile.get("current_company"))
    if current_company is not None:
        fact("worked_at", obj=current_company)
        repo.add_relationship(
            source_entity_id=candidate.id,
            relationship_type="worked_at",
            target_entity_id=current_company.id,
            source="profile",
        )

    current_role = _clean(profile.get("current_role"))
    if current_role:
        fact("current_role", value=current_role)

    role_start = _clean(profile.get("current_role_start"))
    if role_start:
        fact("current_role_start", value=role_start)

    currently_employed = profile.get("currently_employed")
    if currently_employed is not None:
        fact(
            "currently_employed",
            value="1" if currently_employed else "0",
            value_type="boolean",
        )

    notice_days = _as_float(profile.get("notice_period_days"))
    if notice_days is not None:
        fact(
            "notice_period_days",
            value=str(int(notice_days)),
            value_type="number",
        )

    # --- salary (stored but never invented at answer time) ---
    for predicate, key in (
        ("current_ctc", "current_ctc"),
        ("expected_ctc", "expected_ctc"),
        ("salary_expectation", "salary_expectation"),
    ):
        value = _clean(profile.get(key))
        if value and _as_float(value) not in (None, 0.0):
            fact(predicate, value=value, value_type="number")

    # --- work authorization ----------------------------------
    authorized = profile.get("work_authorized")
    if authorized is not None:
        fact(
            "work_authorized",
            value="1" if authorized else "0",
            value_type="boolean",
        )

    sponsorship = profile.get("sponsorship_required")
    if sponsorship is not None:
        fact(
            "requires_sponsorship",
            value="1" if sponsorship else "0",
            value_type="boolean",
        )

    relocate = profile.get("willing_to_relocate")
    if relocate is not None:
        fact(
            "willing_to_relocate",
            value="1" if relocate else "0",
            value_type="boolean",
        )

    return stats


# ============================================================
# knowledge.json → graph facts for answered entries
# ============================================================

CATEGORY_PREDICATES = {
    "salary": "salary_note",
    "work_authorization": "work_authorization_note",
    "visa_sponsorship": "visa_sponsorship_note",
    "notice_period": "notice_period_note",
    "availability": "availability_note",
    "relocation": "relocation_note",
    "projects": "project_note",
    "behavioral": "behavioral_note",
}


def migrate_knowledge(session, repo: GraphRepository) -> dict:
    data = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))

    answers = data.get("answers", {})

    candidate = session.scalar(
        select(CandidateEntity).where(
            CandidateEntity.entity_type == "candidate"
        )
    )

    if candidate is None:
        candidate = repo.get_or_create_entity(
            entity_type="candidate",
            name="Candidate",
            source="knowledge",
        )

    stats = {"entries_seen": len(answers), "facts": 0}

    for semantic_key, entry in answers.items():
        if not isinstance(entry, dict):
            continue

        answer = str(entry.get("answer") or "").strip()

        status = str(entry.get("answer_status") or "").lower()

        if not answer or status == "unanswered":
            continue

        category = entry.get("category")

        predicate = CATEGORY_PREDICATES.get(str(category or "").lower())

        technology = entry.get("technology")

        metadata = {
            "semantic_key": semantic_key,
            "confidence": entry.get("confidence", 0.0),
        }

        if technology:
            tech_entity = repo.get_or_create_entity(
                entity_type="technology",
                name=str(technology),
                source="knowledge",
            )
            stats["entities"] = stats.get("entities", 0) + 1

            repo.add_fact(
                subject_entity_id=candidate.id,
                predicate=predicate or "technology_note",
                object_value=answer[:2000],
                value_type="text",
                confidence=float(entry.get("confidence") or 0.5),
                source="knowledge",
                source_reference=semantic_key,
                metadata=metadata,
            )
            stats["facts"] += 1

            repo.add_relationship(
                source_entity_id=candidate.id,
                relationship_type="has_experience_with",
                target_entity_id=tech_entity.id,
                source="knowledge",
            )
        elif predicate:
            repo.add_fact(
                subject_entity_id=candidate.id,
                predicate=predicate,
                object_value=answer[:2000],
                value_type="text",
                confidence=float(entry.get("confidence") or 0.5),
                source="knowledge",
                source_reference=semantic_key,
                metadata=metadata,
            )
            stats["facts"] += 1

    return stats


# ============================================================
# Bootstrap defaults
# ============================================================


def seed_defaults(session) -> None:
    SystemSettingRepository(session).set(
        "auto_submit_enabled",
        "1" if settings.auto_submit_enabled else "0",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Migrate knowledge.json/profile.json into the graph DB."
    )
    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="Override database path (for dry runs on a copy).",
    )
    parser.add_argument(
        "--skip-knowledge",
        action="store_true",
        help="Only migrate profile-derived facts.",
    )
    args = parser.parse_args()

    from sqlalchemy.orm import sessionmaker

    target_engine = engine

    if args.db:
        target_engine = create_engine(
            f"sqlite:///{args.db}",
            connect_args={"check_same_thread": False},
            future=True,
        )

    Base.metadata.create_all(target_engine)

    session = sessionmaker(
        bind=target_engine,
        autoflush=False,
        expire_on_commit=False,
    )()

    try:
        graph_repo = GraphRepository(session)

        profile_stats = migrate_profile(session, graph_repo)

        print(
            f"[migrate] profile: "
            f"{profile_stats.get('entities', 0)} entity touches, "
            f"{profile_stats.get('facts', 0)} facts"
        )

        if KNOWLEDGE_PATH.exists() and not args.skip_knowledge:
            knowledge_stats = migrate_knowledge(session, graph_repo)
            print(
                f"[migrate] knowledge: "
                f"{knowledge_stats['entries_seen']} entries seen, "
                f"{knowledge_stats['facts']} facts"
            )

        seed_defaults(session)

        AuditLogRepository(session).record(
            action="graph_migration",
            details={
                "profile_entities": profile_stats.get("entities", 0),
                "profile_facts": profile_stats.get("facts", 0),
            },
        )

        session.commit()

        print("[migrate] done.")
        print(f"[migrate] entities total: {graph_repo.count_entities()}")
        print(f"[migrate] facts total: {graph_repo.count_facts()}")
        print(
            f"[migrate] relationships total: "
            f"{graph_repo.count_relationships()}"
        )

        return 0

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
