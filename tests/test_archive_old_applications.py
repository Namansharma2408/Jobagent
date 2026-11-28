"""archive_old_applications: report by default, archive only with --apply."""

from __future__ import annotations

import sqlite3

import pytest
from django.core.management import call_command


def _db(path):
    conn = sqlite3.connect(path)
    conn.execute("create table applied_jobs_tracking (job_id text, status text, note text, updated_at text)")
    conn.executemany("insert into applied_jobs_tracking values (?, ?, ?, '')", [
        ("1", "needs_review", "CODE=PLAN_BLOCKED x"), ("2", "ready_to_submit", "ok"),
        ("3", "processing", None), ("4", "unknown", "clicked"), ("5", "confirmation_wait", ""), ("6", "applied", ""),
    ])
    conn.commit()
    conn.close()


def _statuses(path):
    conn = sqlite3.connect(path)
    try:
        return dict(conn.execute("select job_id, status from applied_jobs_tracking").fetchall())
    finally:
        conn.close()


@pytest.mark.django_db
def test_report_only_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _db(tmp_path / "j.db")
    call_command("archive_old_applications", "--db", str(tmp_path / "j.db"))
    assert _statuses(tmp_path / "j.db")["1"] == "needs_review"
    assert list((tmp_path / "data" / "learning").glob("archive-*.json"))


@pytest.mark.django_db
def test_apply_archives_held_jobs_but_never_uncertain_submissions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _db(tmp_path / "j.db")
    call_command("archive_old_applications", "--db", str(tmp_path / "j.db"), "--apply")
    statuses = _statuses(tmp_path / "j.db")
    assert statuses == {"1": "archived", "2": "archived", "3": "archived", "4": "unknown",
                        "5": "confirmation_wait", "6": "applied"}
    assert list(tmp_path.glob("j.db.backup.*"))
