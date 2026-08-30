"""FTS5 index over the question bank.

The index is an EXTERNAL CONTENT table bound to the ``question_search``
view (``content='question_search'``): text is stored once and the index
only holds postings. This avoids the classic sync bugs of
trigger-maintained regular FTS tables (stale postings after
delete+reinsert of the same rowid).

The view flattens each question into one searchable row: question text,
canonical key, aliases, keywords, and answer text — so recall matches
the wording variants stored in the alias/keyword tables.

Sync strategy is deterministic and cheap at this scale (hundreds of
rows): ``rebuild_fts()`` re-indexes everything in a single statement and
is called on dashboard startup and after question-bank writes.

Query pattern — always join back to the content table so stale rows
can never surface:

    SELECT q.* FROM questions_fts f
    JOIN questions q ON q.id = f.rowid
    WHERE questions_fts MATCH :query
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine


FTS_TABLE = "questions_fts"
CONTENT_VIEW = "question_search"

_CREATE_VIEW = (
    f"CREATE VIEW IF NOT EXISTS {CONTENT_VIEW} AS "
    "SELECT q.id AS id, "
    "q.question AS question_text, "
    "q.canonical AS canonical, "
    "(SELECT group_concat(a.alias, ' ') FROM question_aliases a "
    " WHERE a.question_id = q.id) AS aliases, "
    "(SELECT group_concat(k.keyword, ' ') FROM question_keywords k "
    " WHERE k.question_id = q.id) AS keywords, "
    "q.answer AS answer "
    "FROM questions q"
)

_CREATE_FTS = (
    f"CREATE VIRTUAL TABLE IF NOT EXISTS {FTS_TABLE} USING fts5("
    "question_text, canonical, aliases, keywords, answer, "
    f"content='{CONTENT_VIEW}', content_rowid='id'"
    ")"
)

_REBUILD_FTS = f"INSERT INTO {FTS_TABLE}({FTS_TABLE}) VALUES('rebuild')"

_EXTERNAL_MARKER = f"content='{CONTENT_VIEW}'"


def _fts_table_sql(engine: Engine) -> str | None:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT sql FROM sqlite_master "
                "WHERE type='table' AND name=:name"
            ),
            {"name": FTS_TABLE},
        ).scalar()


def create_fts(engine: Engine) -> bool:
    """Create the content view and the external-content FTS5 table.

    A legacy FTS table without the external-content marker (from an
    earlier trigger-based design) is dropped and recreated so the index
    always matches this module's schema.

    Returns True when the FTS table was created or replaced.
    """

    with engine.begin() as connection:
        connection.execute(text(_CREATE_VIEW))

    existing_sql = _fts_table_sql(engine)

    if existing_sql is not None and _EXTERNAL_MARKER not in existing_sql:
        with engine.begin() as connection:
            connection.execute(text(f"DROP TABLE {FTS_TABLE}"))
        existing_sql = None

    if existing_sql is not None:
        return False

    with engine.begin() as connection:
        connection.execute(text(_CREATE_FTS))

    return True


def rebuild_fts(engine: Engine) -> int:
    """Re-index every question row. Returns the indexed row count."""

    create_fts(engine)

    with engine.begin() as connection:
        connection.execute(text(_REBUILD_FTS))

        count = connection.execute(
            text(f"SELECT COUNT(*) FROM {FTS_TABLE}")
        ).scalar()

    return int(count or 0)


def ensure_fts(engine: Engine) -> bool:
    """Create the index if missing and rebuild it.

    Returns True when the index table was newly created (or replaced a
    legacy table), False when it already existed. Safe to call on every
    startup.
    """

    created = create_fts(engine)
    rebuild_fts(engine)

    return created


def search_question_ids(
    engine: Engine,
    query: str,
    *,
    limit: int = 20,
) -> list[int]:
    """Run an FTS MATCH query and return matching question ids.

    Rows are always joined against ``questions`` so stale postings can
    never return ids that no longer exist.
    """

    tokens = (query or "").replace('"', " ").split()

    if not tokens:
        return []

    # Quote every token so user input can never inject FTS5 query
    # syntax (AND/OR/NEAR/column filters) and crash the MATCH.
    match_expression = " ".join(f'"{token}"' for token in tokens)

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT q.id FROM questions_fts f "
                "JOIN questions q ON q.id = f.rowid "
                "WHERE questions_fts MATCH :query "
                "ORDER BY rank LIMIT :limit"
            ),
            {"query": match_expression, "limit": limit},
        ).fetchall()

    return [row[0] for row in rows]
