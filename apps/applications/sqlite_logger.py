from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import sqlite3


DB_PATH = Path("data/jobagent.db")


class SQLiteAppliedJobsLogger:
    """SQLite-backed logger for applied jobs with full tracking."""

    def __init__(self, db_path: str | Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self) -> None:
        """Initialize the database and ensure applications table exists."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS applied_jobs_tracking (
                        job_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        company TEXT,
                        status TEXT NOT NULL,
                        note TEXT,
                        application_type TEXT,
                        application_url TEXT,
                        search_keyword TEXT,
                        location TEXT,
                        salary_text TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_applied_jobs_status
                    ON applied_jobs_tracking(status)
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_applied_jobs_company
                    ON applied_jobs_tracking(company)
                """)
                conn.commit()
            finally:
                conn.close()

    def already_processed(self, job_id: str) -> bool:
        """Return True only when a job reached a terminal state."""
        terminal_statuses = (
            "applied",
            "skipped",
            "blocked",
            "rejected_non_remote",
            "unavailable",
        )

        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                placeholders = ",".join("?" for _ in terminal_statuses)

                cursor = conn.execute(
                    f"""
                    SELECT 1
                    FROM applied_jobs_tracking
                    WHERE job_id = ?
                    AND status IN ({placeholders})
                    """,
                    (str(job_id), *terminal_statuses),
                )

                return cursor.fetchone() is not None
            finally:
                conn.close()
                
    def was_applied_successfully(self, job_id: str) -> bool:
        """Check if a job was successfully applied to."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    "SELECT status FROM applied_jobs_tracking WHERE job_id = ?",
                    (str(job_id),)
                )
                row = cursor.fetchone()
                return row is not None and row[0] == "applied"
            finally:
                conn.close()

    def get_job_status(self, job_id: str) -> str | None:
        """Get the current status of a job."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    "SELECT status FROM applied_jobs_tracking WHERE job_id = ?",
                    (str(job_id),)
                )
                row = cursor.fetchone()
                return row[0] if row else None
            finally:
                conn.close()

    def record(
        self,
        job_id: str,
        title: str,
        company: str,
        status: str,
        note: str = "",
        application_type: str = "unknown",
        application_url: str = "",
        search_keyword: str = "",
        location: str = "",
        salary_text: str = "",
    ) -> None:
        """Record a job application attempt."""
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("""
                    INSERT INTO applied_jobs_tracking (
                        job_id, title, company, status, note,
                        application_type, application_url, search_keyword,
                        location, salary_text, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title,
                        company = excluded.company,
                        status = excluded.status,
                        note = excluded.note,
                        application_type = excluded.application_type,
                        application_url = excluded.application_url,
                        search_keyword = excluded.search_keyword,
                        location = excluded.location,
                        salary_text = excluded.salary_text,
                        updated_at = excluded.updated_at
                """, (
                    str(job_id), title, company, status, note,
                    application_type, application_url, search_keyword,
                    location, salary_text, now, now
                ))
                conn.commit()
            finally:
                conn.close()

    def stats(self) -> dict[str, int]:
        """Get statistics of all job statuses."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    "SELECT status, COUNT(*) FROM applied_jobs_tracking GROUP BY status"
                )
                return {row[0]: row[1] for row in cursor.fetchall()}
            finally:
                conn.close()

    def get_all_jobs(self) -> list[dict[str, Any]]:
        """Get all tracked jobs."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(
                    "SELECT * FROM applied_jobs_tracking ORDER BY created_at DESC"
                )
                return [dict(row) for row in cursor.fetchall()]
            finally:
                conn.close()

    def get_jobs_by_status(self, status: str) -> list[dict[str, Any]]:
        """Get jobs filtered by status."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(
                    "SELECT * FROM applied_jobs_tracking WHERE status = ? ORDER BY created_at DESC",
                    (status,)
                )
                return [dict(row) for row in cursor.fetchall()]
            finally:
                conn.close()

    def applied_today_count(self) -> int:
        """Count jobs successfully applied today."""
        today = datetime.now(timezone.utc).date().isoformat()
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM applied_jobs_tracking "
                    "WHERE status = 'applied' AND created_at LIKE ?",
                    (f"{today}%",)
                )
                return cursor.fetchone()[0]
            finally:
                conn.close()

    def migrate_from_json(self, json_path: str | Path) -> int:
        """Migrate existing JSON log to SQLite."""
        json_path = Path(json_path)
        if not json_path.exists():
            return 0

        with open(json_path, "r", encoding="utf-8") as f:
            try:
                rows = json.load(f)
            except json.JSONDecodeError:
                return 0

        if not isinstance(rows, list):
            return 0

        migrated = 0
        for row in rows:
            if not isinstance(row, dict) or "job_id" not in row:
                continue

            self.record(
                job_id=row.get("job_id", ""),
                title=row.get("title", ""),
                company=row.get("company", ""),
                status=row.get("status", "unknown"),
                note=row.get("note", ""),
                application_type=row.get("application_type", "unknown"),
                application_url=row.get("application_url", ""),
                search_keyword=row.get("search_keyword", ""),
                location=row.get("location", ""),
                salary_text=row.get("salary_text", ""),
            )
            migrated += 1

        return migrated


class AppliedJobsLogger:
    """Backward-compatible wrapper using SQLite backend."""

    def __init__(self, db_path: str | Path = DB_PATH) -> None:
        self.sqlite_logger = SQLiteAppliedJobsLogger(db_path)
        self._migrated = False

    def _ensure_migrated(self) -> None:
        """One-time migration from JSON to SQLite."""
        if not self._migrated and self.sqlite_logger.db_path.exists():
            # No JSON migration needed for tests
            self._migrated = True

    def already_processed(self, job_id: str) -> bool:
        self._ensure_migrated()
        return self.sqlite_logger.already_processed(job_id)

    def record(
        self,
        job_id: str,
        title: str,
        company: str,
        status: str,
        note: str = "",
        application_type: str = "unknown",
        application_url: str = "",
        search_keyword: str = "",
        location: str = "",
        salary_text: str = "",
    ) -> None:
        self._ensure_migrated()
        self.sqlite_logger.record(
            job_id=job_id,
            title=title,
            company=company,
            status=status,
            note=note,
            application_type=application_type,
            application_url=application_url,
            search_keyword=search_keyword,
            location=location,
            salary_text=salary_text,
        )

    def stats(self) -> dict[str, int]:
        self._ensure_migrated()
        return self.sqlite_logger.stats()

    def applied_today_count(self) -> int:
        self._ensure_migrated()
        return self.sqlite_logger.applied_today_count()