#!/usr/bin/env python3
"""
Migrate JobAgent knowledge.json -> SQLite.

Usage from project root:
    python scripts/migrate_knowledge_to_sqlite.py

Default:
    config/knowledge.json -> data/jobagent.db
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSON = ROOT / "config" / "knowledge.json"
DEFAULT_DB = ROOT / "data" / "jobagent.db"


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    semantic_key TEXT NOT NULL UNIQUE,
    canonical TEXT,
    question TEXT NOT NULL,
    answer TEXT,
    answer_status TEXT NOT NULL DEFAULT 'unanswered',
    source TEXT,
    confidence REAL NOT NULL DEFAULT 0.0,
    category TEXT,
    technology TEXT,
    frequency INTEGER NOT NULL DEFAULT 0,
    required_count INTEGER NOT NULL DEFAULT 0,
    optional_count INTEGER NOT NULL DEFAULT 0,
    company_count INTEGER NOT NULL DEFAULT 0,
    question_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    alias TEXT NOT NULL,
    FOREIGN KEY(question_id) REFERENCES questions(id) ON DELETE CASCADE,
    UNIQUE(question_id, alias)
);

CREATE TABLE IF NOT EXISTS question_keywords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    keyword TEXT NOT NULL,
    FOREIGN KEY(question_id) REFERENCES questions(id) ON DELETE CASCADE,
    UNIQUE(question_id, keyword)
);

CREATE INDEX IF NOT EXISTS idx_questions_status
    ON questions(answer_status);

CREATE INDEX IF NOT EXISTS idx_questions_category
    ON questions(category);

CREATE INDEX IF NOT EXISTS idx_questions_frequency
    ON questions(frequency DESC);

CREATE INDEX IF NOT EXISTS idx_questions_required
    ON questions(required_count DESC);

CREATE INDEX IF NOT EXISTS idx_questions_semantic_key
    ON questions(semantic_key);

CREATE INDEX IF NOT EXISTS idx_aliases_alias
    ON question_aliases(alias);

CREATE INDEX IF NOT EXISTS idx_keywords_keyword
    ON question_keywords(keyword);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def answer_to_text(answer) -> str:
    if answer is None:
        return ""
    if isinstance(answer, str):
        return answer
    return json.dumps(answer, ensure_ascii=False)


def int_value(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def float_value(value) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def migrate(json_path: Path, db_path: Path, replace: bool) -> None:
    if not json_path.exists():
        raise FileNotFoundError(f"Knowledge file not found: {json_path}")

    with json_path.open("r", encoding="utf-8") as f:
        knowledge = json.load(f)

    answers = knowledge.get("answers", {})
    if not isinstance(answers, dict):
        raise ValueError("knowledge.json does not contain an 'answers' object")

    db_path.parent.mkdir(parents=True, exist_ok=True)

    if replace and db_path.exists():
        db_path.unlink()

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    try:
        connection.executescript(SCHEMA)

        timestamp = now()
        inserted = 0
        updated = 0

        for fallback_key, entry in answers.items():
            if not isinstance(entry, dict):
                continue

            semantic_key = (
                entry.get("semantic_key")
                or entry.get("canonical")
                or fallback_key
            )

            question = (
                entry.get("question")
                or entry.get("canonical")
                or fallback_key
            )

            metadata = entry.get("question_metadata") or {}

            answer = answer_to_text(entry.get("answer"))

            status = entry.get("answer_status")
            if not status:
                status = "answered" if answer.strip() else "unanswered"

            values = (
                str(semantic_key),
                entry.get("canonical"),
                str(question),
                answer,
                status,
                entry.get("source"),
                float_value(entry.get("confidence")),
                entry.get("category"),
                entry.get("technology"),
                int_value(metadata.get("frequency")),
                int_value(metadata.get("required_count")),
                int_value(metadata.get("optional_count")),
                int_value(metadata.get("company_count")),
                entry.get("question_id"),
                timestamp,
                timestamp,
            )

            existing = connection.execute(
                "SELECT id FROM questions WHERE semantic_key = ?",
                (str(semantic_key),),
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE questions SET
                        canonical = ?,
                        question = ?,
                        answer = ?,
                        answer_status = ?,
                        source = ?,
                        confidence = ?,
                        category = ?,
                        technology = ?,
                        frequency = ?,
                        required_count = ?,
                        optional_count = ?,
                        company_count = ?,
                        question_id = ?,
                        updated_at = ?
                    WHERE semantic_key = ?
                    """,
                    (
                        values[1], values[2], values[3], values[4],
                        values[5], values[6], values[7], values[8],
                        values[9], values[10], values[11], values[12],
                        values[13], timestamp, str(semantic_key),
                    ),
                )
                question_db_id = existing["id"]
                updated += 1
            else:
                cursor = connection.execute(
                    """
                    INSERT INTO questions (
                        semantic_key, canonical, question, answer,
                        answer_status, source, confidence, category,
                        technology, frequency, required_count,
                        optional_count, company_count, question_id,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
                question_db_id = cursor.lastrowid
                inserted += 1

            aliases = entry.get("aliases") or []
            keywords = entry.get("keywords") or []

            connection.execute(
                "DELETE FROM question_aliases WHERE question_id = ?",
                (question_db_id,),
            )
            connection.execute(
                "DELETE FROM question_keywords WHERE question_id = ?",
                (question_db_id,),
            )

            for alias in aliases:
                if str(alias).strip():
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO question_aliases
                        (question_id, alias)
                        VALUES (?, ?)
                        """,
                        (question_db_id, str(alias).strip()),
                    )

            for keyword in keywords:
                if str(keyword).strip():
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO question_keywords
                        (question_id, keyword)
                        VALUES (?, ?)
                        """,
                        (question_db_id, str(keyword).strip()),
                    )

        connection.commit()

        total = connection.execute(
            "SELECT COUNT(*) AS n FROM questions"
        ).fetchone()["n"]

        answered = connection.execute(
            """
            SELECT COUNT(*) AS n
            FROM questions
            WHERE answer_status = 'answered'
               OR TRIM(COALESCE(answer, '')) != ''
            """
        ).fetchone()["n"]

        print("=" * 72)
        print("KNOWLEDGE -> SQLITE MIGRATION COMPLETE")
        print("=" * 72)
        print(f"Source:              {json_path}")
        print(f"Database:            {db_path}")
        print(f"Inserted:            {inserted}")
        print(f"Updated:             {updated}")
        print(f"Total questions:     {total}")
        print(f"Answered:            {answered}")
        print(f"Unanswered:          {total - answered}")
        print("=" * 72)

    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete the existing database before migration.",
    )
    args = parser.parse_args()

    migrate(args.json, args.db, args.replace)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
