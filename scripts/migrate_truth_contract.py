"""Migrate DB + JSON stores to the Truth contract (Phases 1-4).

- Adds candidate_facts.context / .status
- Adds questions.answer_mode / .canonical_fact_keys
- Adds application_questions.answer_mode
- Adds user_questions.escalation_reason
- Classifies all questions into AnswerMode
- Seeds canonical facts.json entries
- Fixes known contradictions (current_address_full, invented portfolio/pin)

Usage: venv/bin/python scripts/migrate_truth_contract.py [--apply]
Default is dry-run.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from apps.knowledge.answering_policy import classify_answer_mode  # noqa: E402

DB = ROOT / "data" / "jobagent.db"


def _cols(con: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}


def migrate_schema(apply: bool) -> list[str]:
    actions: list[str] = []
    con = sqlite3.connect(str(DB))
    try:
        cols_facts = _cols(con, "candidate_facts")
        if "context" not in cols_facts:
            actions.append("ADD candidate_facts.context")
            if apply:
                con.execute("ALTER TABLE candidate_facts ADD COLUMN context VARCHAR(255) NOT NULL DEFAULT ''")
        if "status" not in cols_facts:
            actions.append("ADD candidate_facts.status")
            if apply:
                con.execute("ALTER TABLE candidate_facts ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'active'")
                con.execute("CREATE INDEX IF NOT EXISTS ix_candidate_facts_status ON candidate_facts (status)")

        cols_q = _cols(con, "questions")
        if "answer_mode" not in cols_q:
            actions.append("ADD questions.answer_mode")
            if apply:
                con.execute("ALTER TABLE questions ADD COLUMN answer_mode VARCHAR(20)")
                con.execute("CREATE INDEX IF NOT EXISTS ix_questions_answer_mode ON questions (answer_mode)")
        if "canonical_fact_keys" not in cols_q:
            actions.append("ADD questions.canonical_fact_keys")
            if apply:
                con.execute("ALTER TABLE questions ADD COLUMN canonical_fact_keys TEXT")

        cols_aq = _cols(con, "application_questions")
        if "answer_mode" not in cols_aq:
            actions.append("ADD application_questions.answer_mode")
            if apply:
                con.execute("ALTER TABLE application_questions ADD COLUMN answer_mode VARCHAR(20)")
                con.execute("CREATE INDEX IF NOT EXISTS ix_application_questions_answer_mode ON application_questions (answer_mode)")

        cols_uq = _cols(con, "user_questions")
        if "escalation_reason" not in cols_uq:
            actions.append("ADD user_questions.escalation_reason")
            if apply:
                con.execute("ALTER TABLE user_questions ADD COLUMN escalation_reason VARCHAR(50)")
                con.execute("CREATE INDEX IF NOT EXISTS ix_user_questions_escalation_reason ON user_questions (escalation_reason)")

        if apply:
            con.commit()
    finally:
        con.close()
    return actions


def classify_questions(apply: bool) -> dict[str, int]:
    from collections import Counter
    con = sqlite3.connect(str(DB))
    counts: Counter = Counter()
    try:
        rows = con.execute("SELECT id, question FROM questions").fetchall()
        updates: list[tuple] = []
        for qid, qtext in rows:
            mode, _ = classify_answer_mode(qtext or "")
            counts[mode.value] += 1
            updates.append((mode.value, qid))
        if apply:
            con.executemany("UPDATE questions SET answer_mode=? WHERE id=?", updates)
            con.commit()
    finally:
        con.close()
    return dict(counts)


def fix_contradictions(apply: bool) -> list[str]:
    """Fix known invented/contradictory answers (contract §10, §25)."""
    fixes: list[str] = []
    con = sqlite3.connect(str(DB))
    try:
        # current_address_full duplicates permanent address; current living is Bhilai.
        row = con.execute(
            "SELECT id, answer FROM questions WHERE semantic_key='current_address_full'"
        ).fetchone()
        if row and "Kurukshetra" in (row[1] or ""):
            fixes.append("current_address_full: Kurukshetra → Bhilai, Chhattisgarh, India")
            if apply:
                con.execute(
                    "UPDATE questions SET answer=?, source=?, confidence=?, answer_status='answered' WHERE id=?",
                    ("Bhilai, Chhattisgarh, India", "candidate_fact:current_living", 1.0, row[0]),
                )
        # Portfolio URL invented (profile portfolio is empty → ASK_USER).
        row = con.execute(
            "SELECT id, answer FROM questions WHERE semantic_key='portfolio_url'"
        ).fetchone()
        if row and row[1] and "github.io" in row[1]:
            fixes.append("portfolio_url: invented github.io URL → unanswered/ASK_USER")
            if apply:
                con.execute(
                    "UPDATE questions SET answer='', answer_status='unanswered', source='system', confidence=0.0 WHERE id=?",
                    (row[0],),
                )
        # PIN code invented (not in CV/profile) → unanswered.
        row = con.execute(
            "SELECT id, answer FROM questions WHERE semantic_key='pin_code'"
        ).fetchone()
        if row and (row[1] or "").strip() == "136118":
            fixes.append("pin_code: invented 136118 → unanswered/ASK_USER")
            if apply:
                con.execute(
                    "UPDATE questions SET answer='', answer_status='unanswered', source='system', confidence=0.0 WHERE id=?",
                    (row[0],),
                )
        if apply:
            con.commit()
    finally:
        con.close()

    # facts.json: drop unsupported AWS/Kubernetes years (contract §8).
    facts_path = ROOT / "config" / "facts.json"
    try:
        data = json.loads(facts_path.read_text(encoding="utf-8"))
        skill_val = data.get("facts", {}).get("skills.experience_years", {}).get("value", "")
        if isinstance(skill_val, str) and ("AWS" in skill_val or "Kubernetes" in skill_val):
            fixes.append("facts.json skills.experience_years contains AWS/Kubernetes (contract §8: unsupported)")
            if apply:
                parts = [p.strip() for p in skill_val.split(",")]
                drop = {"aws", "kubernetes", "k8s"}
                kept = []
                for p in parts:
                    name = p.split(":")[0].strip().lower() if ":" in p else p.strip().lower()
                    if name in drop:
                        continue
                    kept.append(p)
                data["facts"]["skills.experience_years"]["value"] = ", ".join(kept)
                facts_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as exc:
        fixes.append(f"facts.json check failed: {exc}")

    # Seed canonical facts.
    if apply:
        from apps.knowledge.facts.store import FactStore
        from apps.knowledge.canonical_seed import seed_canonical_facts
        stats = seed_canonical_facts(FactStore(str(ROOT / "config" / "facts.json")))
        fixes.append(f"canonical facts seeded: {stats}")
    return fixes


def main() -> None:
    apply = "--apply" in sys.argv
    print(f"[migrate] mode={'APPLY' if apply else 'DRY-RUN'} db={DB}")
    print("[migrate] schema:", migrate_schema(apply))
    print("[migrate] answer-mode distribution:", json.dumps(classify_questions(apply), indent=2))
    print("[migrate] contradiction fixes:")
    for f in fix_contradictions(apply):
        print("  -", f)


if __name__ == "__main__":
    main()
