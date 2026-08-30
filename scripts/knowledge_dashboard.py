from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "jobagent.db"


st.set_page_config(
    page_title="JobAgent Knowledge",
    page_icon="🧠",
    layout="wide",
)


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def query(sql: str, params=()):
    with get_connection() as connection:
        return connection.execute(sql, params).fetchall()


def execute(sql: str, params=()):
    with get_connection() as connection:
        connection.execute(sql, params)
        connection.commit()


def scalar(sql: str, params=()):
    rows = query(sql, params)
    return rows[0][0] if rows else 0


def priority(row) -> str:
    frequency = int(row["frequency"] or 0)
    required = int(row["required_count"] or 0)

    if frequency >= 100 or required >= 75:
        return "P0"
    if frequency >= 50 or required >= 35:
        return "P1"
    if frequency >= 20 or required >= 15:
        return "P2"
    if frequency >= 5:
        return "P3"
    return "P4"


if not DB_PATH.exists():
    st.error(f"Database not found: `{DB_PATH}`")
    st.info(
        "Run `python scripts/migrate_knowledge_to_sqlite.py` first."
    )
    st.stop()


total = scalar("SELECT COUNT(*) FROM questions")
answered = scalar(
    """
    SELECT COUNT(*)
    FROM questions
    WHERE answer_status = 'answered'
       OR TRIM(COALESCE(answer, '')) != ''
    """
)
unanswered = total - answered

total_frequency = scalar(
    "SELECT COALESCE(SUM(frequency), 0) FROM questions"
)
answered_frequency = scalar(
    """
    SELECT COALESCE(SUM(frequency), 0)
    FROM questions
    WHERE answer_status = 'answered'
       OR TRIM(COALESCE(answer, '')) != ''
    """
)

coverage = (
    answered_frequency / total_frequency * 100
    if total_frequency
    else 0
)


st.title("🧠 JobAgent Knowledge Center")
st.caption("SQLite-backed question and answer management")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total", total)
c2.metric("Answered", answered)
c3.metric("Unanswered", unanswered)
c4.metric("Weighted Coverage", f"{coverage:.1f}%")

st.progress(
    answered / total if total else 0
)


# ------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------

st.sidebar.header("Filters")

status = st.sidebar.selectbox(
    "Status",
    ["All", "Unanswered", "Answered"],
)

categories = [
    row["category"]
    for row in query(
        """
        SELECT DISTINCT category
        FROM questions
        WHERE category IS NOT NULL
          AND TRIM(category) != ''
        ORDER BY category
        """
    )
]

category = st.sidebar.selectbox(
    "Category",
    ["All"] + categories,
)

search = st.sidebar.text_input(
    "Search",
    placeholder="python, salary, sponsorship...",
)

sort = st.sidebar.selectbox(
    "Sort by",
    ["frequency", "required_count", "question"],
)

descending = st.sidebar.checkbox(
    "Descending",
    value=True,
)


# ------------------------------------------------------------
# Build query
# ------------------------------------------------------------

conditions = []
params = []

if status == "Answered":
    conditions.append(
        """
        (
            answer_status = 'answered'
            OR TRIM(COALESCE(answer, '')) != ''
        )
        """
    )

elif status == "Unanswered":
    conditions.append(
        """
        (
            answer_status != 'answered'
            AND TRIM(COALESCE(answer, '')) = ''
        )
        """
    )

if category != "All":
    conditions.append("category = ?")
    params.append(category)

if search.strip():
    q = f"%{search.strip()}%"
    conditions.append(
        """
        (
            question LIKE ?
            OR semantic_key LIKE ?
            OR canonical LIKE ?
            OR EXISTS (
                SELECT 1
                FROM question_aliases qa
                WHERE qa.question_id = questions.id
                  AND qa.alias LIKE ?
            )
            OR EXISTS (
                SELECT 1
                FROM question_keywords qk
                WHERE qk.question_id = questions.id
                  AND qk.keyword LIKE ?
            )
        )
        """
    )
    params.extend([q, q, q, q, q])

where = (
    "WHERE " + " AND ".join(conditions)
    if conditions
    else ""
)

direction = "DESC" if descending else "ASC"

sql = f"""
SELECT *
FROM questions
{where}
ORDER BY {sort} {direction}
"""

rows = query(sql, params)


tab_questions, tab_queue, tab_stats = st.tabs(
    ["📚 Questions", "🔥 Answer Queue", "📊 Analytics"]
)


# ------------------------------------------------------------
# Questions
# ------------------------------------------------------------

with tab_questions:

    st.subheader(
        f"Questions ({len(rows)})"
    )

    for row in rows:

        row_priority = priority(row)

        with st.container(border=True):

            left, mid, right = st.columns([5, 2, 2])

            with left:
                st.markdown(
                    f"### {row['question']}"
                )

            with mid:
                st.write(
                    f"**{row['category'] or 'Other'}**"
                )
                st.write(
                    f"**{row_priority}**"
                )

            with right:
                if row["answer_status"] == "answered":
                    st.write("✅ Answered")
                else:
                    st.write("⚠️ Unanswered")

                st.write(
                    f"🔥 {row['frequency']} occurrences"
                )

            m1, m2, m3 = st.columns(3)

            m1.metric(
                "Frequency",
                row["frequency"],
            )

            m2.metric(
                "Required",
                row["required_count"],
            )

            m3.metric(
                "Optional",
                row["optional_count"],
            )

            new_answer = st.text_area(
                "Answer",
                value=row["answer"] or "",
                key=f"answer_{row['id']}",
                height=130,
                placeholder="Enter the answer...",
            )

            aliases = query(
                """
                SELECT alias
                FROM question_aliases
                WHERE question_id = ?
                ORDER BY alias
                """,
                (row["id"],),
            )

            keywords = query(
                """
                SELECT keyword
                FROM question_keywords
                WHERE question_id = ?
                ORDER BY keyword
                """,
                (row["id"],),
            )

            if aliases:
                with st.expander(
                    f"Aliases ({len(aliases)})"
                ):
                    for alias in aliases:
                        st.write(f"• {alias['alias']}")

            if keywords:
                with st.expander("Keywords"):
                    st.write(
                        ", ".join(
                            keyword["keyword"]
                            for keyword in keywords
                        )
                    )

            if st.button(
                "💾 Save Answer",
                key=f"save_{row['id']}",
                type="primary",
            ):

                execute(
                    """
                    UPDATE questions
                    SET answer = ?,
                        answer_status = ?,
                        source = 'dashboard',
                        updated_at = datetime('now')
                    WHERE id = ?
                    """,
                    (
                        new_answer,
                        (
                            "answered"
                            if new_answer.strip()
                            else "unanswered"
                        ),
                        row["id"],
                    ),
                )

                st.success("Saved.")
                st.rerun()


# ------------------------------------------------------------
# Answer Queue
# ------------------------------------------------------------

with tab_queue:

    st.subheader("🔥 High-Value Answer Queue")

    queue = query(
        """
        SELECT *
        FROM questions
        WHERE answer_status != 'answered'
          AND TRIM(COALESCE(answer, '')) = ''
        ORDER BY frequency DESC, required_count DESC
        LIMIT 50
        """
    )

    if not queue:
        st.success(
            "🎉 All currently stored questions are answered."
        )

    for index, row in enumerate(queue, start=1):

        with st.container(border=True):

            st.markdown(
                f"### #{index} · {row['question']}"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Frequency",
                row["frequency"],
            )

            c2.metric(
                "Required",
                row["required_count"],
            )

            c3.write(
                f"**Priority:** {priority(row)}"
            )

            answer = st.text_area(
                "Your answer",
                key=f"queue_{row['id']}",
                height=100,
            )

            if st.button(
                "Save & refresh queue",
                key=f"queue_save_{row['id']}",
                type="primary",
            ):

                execute(
                    """
                    UPDATE questions
                    SET answer = ?,
                        answer_status = ?,
                        source = 'dashboard',
                        updated_at = datetime('now')
                    WHERE id = ?
                    """,
                    (
                        answer,
                        "answered" if answer.strip() else "unanswered",
                        row["id"],
                    ),
                )

                st.rerun()


# ------------------------------------------------------------
# Analytics
# ------------------------------------------------------------

with tab_stats:

    st.subheader("📊 Analytics")

    status_df = pd.DataFrame(
        query(
            """
            SELECT
                CASE
                    WHEN answer_status = 'answered'
                      OR TRIM(COALESCE(answer, '')) != ''
                    THEN 'Answered'
                    ELSE 'Unanswered'
                END AS status,
                COUNT(*) AS count
            FROM questions
            GROUP BY status
            """
        )
    )

    if not status_df.empty:
        st.markdown("### Answer Status")
        st.bar_chart(
            status_df.set_index("status")
        )

    category_df = pd.DataFrame(
        query(
            """
            SELECT
                COALESCE(category, 'other') AS category,
                COUNT(*) AS count
            FROM questions
            GROUP BY category
            ORDER BY count DESC
            LIMIT 20
            """
        )
    )

    if not category_df.empty:
        st.markdown("### Categories")
        st.bar_chart(
            category_df.set_index("category")
        )

    top_df = pd.DataFrame(
        query(
            """
            SELECT
                question,
                category,
                frequency,
                required_count,
                answer_status
            FROM questions
            ORDER BY frequency DESC
            LIMIT 25
            """
        )
    )

    if not top_df.empty:
        st.markdown("### Highest-Frequency Questions")
        st.dataframe(
            top_df,
            use_container_width=True,
            hide_index=True,
        )

st.divider()
st.caption(
    f"Database: {DB_PATH}"
)
