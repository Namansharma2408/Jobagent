"""Learn from old unfinished applications, then archive them.

    python manage.py archive_old_applications            # report only
    python manage.py archive_old_applications --apply    # report + archive

Report (``data/learning/archive-<stamp>.json``):

* why each held job stopped (``CODE=`` reason, grouped);
* every distinct held HITL question, and whether today's rules answer it
  (``apps.forms.intents``), so the remaining gaps can be answered once in
  the dashboard.

``--apply``:

* ``applied_jobs_tracking`` rows in ``needs_review`` / ``ready_to_submit``
  / ``processing`` become ``archived``. The old status is kept in the
  note. They stay "seen", so they are never re-attempted.
* pending HITL questions become ``expired``. Their text stays in the
  report and in the question bank.

``unknown`` and ``confirmation_wait`` rows are never touched: their
submission state is uncertain and they must never be retried.
A database backup is written next to ``data/jobagent.db`` first.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from django.core.management.base import BaseCommand

ARCHIVABLE = ("needs_review", "ready_to_submit", "processing")
DB_PATH = Path("data/jobagent.db")


def _reason(note: str) -> str:
    note = note or ""
    code = re.search(r"CODE=([A-Z_]+)", note)
    if code:
        return code.group(1)
    text = re.sub(r"\d+", "#", note.strip())[:70]
    return text or "(no note)"


class Command(BaseCommand):
    help = "Report what old held applications teach, then (with --apply) archive them"

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="archive (default: report only)")
        parser.add_argument("--db", default=str(DB_PATH))

    def handle(self, *args, **options):
        from apps.forms.intents import classify, human_only_reason, resolve
        from apps.notifications.models import PendingUserQuestion
        from apps.profile.services import get_value

        def lookup(key: str):
            if key == "job.board":
                return "LinkedIn"
            if key.startswith("job."):
                return None
            return get_value("default", key)

        db = Path(options["db"])
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        conn = sqlite3.connect(db)
        try:
            rows = conn.execute(
                f"select status, note from applied_jobs_tracking where status in ({','.join('?' * len(ARCHIVABLE))})",
                ARCHIVABLE,
            ).fetchall()
        finally:
            conn.close()
        reasons = Counter((status, _reason(note)) for status, note in rows)

        questions: dict[str, dict] = {}
        for q in PendingUserQuestion.objects.filter(status=PendingUserQuestion.Status.PENDING):
            text = " ".join((q.question or "").split())
            if not text:
                continue
            entry = questions.setdefault(text.lower(), {"question": text, "times": 0, "kind": q.answer_type})
            entry["times"] += 1
        for entry in questions.values():
            kind = "radio" if entry["kind"] in {"boolean", "single_choice"} else "text"
            intent = classify(entry["question"], kind)
            veto = human_only_reason(entry["question"], kind)
            answer = None
            if intent and not veto:
                try:
                    answer = resolve(entry["question"], kind=kind, options=["Yes", "No"] if kind == "radio" else [],
                                     lookup=lookup)
                except Exception:
                    answer = None
            entry["rule"] = intent.name if intent else None
            entry["answered_now"] = bool(answer)  # values are never written to the report
            entry["veto"] = veto
        ranked = sorted(questions.values(), key=lambda e: -e["times"])
        covered = [e for e in ranked if e["answered_now"]]
        gaps = [e for e in ranked if not e["answered_now"]]

        report = {
            "generated_at": stamp,
            "held_jobs": len(rows),
            "held_by_reason": [
                {"status": s, "reason": r, "count": c} for (s, r), c in reasons.most_common()
            ],
            "pending_questions": sum(e["times"] for e in ranked),
            "distinct_questions": len(ranked),
            "now_answered_by_rules": len(covered),
            "still_need_a_human": len(gaps),
            "questions": ranked,
        }
        out_dir = Path("data/learning")
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"archive-{stamp}.json"
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

        self.stdout.write(f"held jobs: {len(rows)}")
        for item in report["held_by_reason"][:12]:
            self.stdout.write(f"  {item['count']:5}  {item['status']:16} {item['reason']}")
        self.stdout.write(
            f"held questions: {report['pending_questions']} ({len(ranked)} distinct); "
            f"rules answer {len(covered)} now, {len(gaps)} still need you"
        )
        self.stdout.write("top questions that still need you:")
        for entry in gaps[:15]:
            self.stdout.write(f"  {entry['times']:3}x  {entry['question'][:90]}"
                              + (f"  [rule {entry['rule']}]" if entry["rule"] else ""))
        self.stdout.write(f"report: {out}")

        if not options["apply"]:
            self.stdout.write(self.style.WARNING("report only; pass --apply to archive"))
            return

        backup = db.with_name(f"{db.name}.backup.{stamp}")
        shutil.copy2(db, backup)
        conn = sqlite3.connect(db)
        try:
            with conn:
                changed = conn.execute(
                    f"""update applied_jobs_tracking
                        set note = '[archived ' || ? || ' from ' || status || '] ' || coalesce(note, ''),
                            status = 'archived', updated_at = ?
                        where status in ({','.join('?' * len(ARCHIVABLE))})""",
                    (stamp[:8], datetime.now(timezone.utc).isoformat(), *ARCHIVABLE),
                ).rowcount
        finally:
            conn.close()
        expired = PendingUserQuestion.objects.filter(status=PendingUserQuestion.Status.PENDING).update(
            status=PendingUserQuestion.Status.EXPIRED
        )
        self.stdout.write(self.style.SUCCESS(
            f"archived {changed} job(s); expired {expired} pending question(s); backup: {backup}"
        ))
