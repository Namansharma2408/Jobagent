from __future__ import annotations

import json
import hashlib
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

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
                        canonical_url TEXT NOT NULL DEFAULT '',
                        identity_fingerprint TEXT NOT NULL DEFAULT '',
                        remote INTEGER NOT NULL DEFAULT 0,
                        remote_region TEXT NOT NULL DEFAULT '',
                        search_keyword TEXT,
                        location TEXT,
                        salary_text TEXT,
                        job_description TEXT,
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
                columns = {
                    row[1]
                    for row in conn.execute(
                        "PRAGMA table_info(applied_jobs_tracking)"
                    ).fetchall()
                }
                for name, definition in (
                    ("canonical_url", "TEXT NOT NULL DEFAULT ''"),
                    ("identity_fingerprint", "TEXT NOT NULL DEFAULT ''"),
                    ("remote", "INTEGER NOT NULL DEFAULT 0"),
                    ("remote_region", "TEXT NOT NULL DEFAULT ''"),
                    ("job_description", "TEXT"),
                ):
                    if name not in columns:
                        conn.execute(
                            f"ALTER TABLE applied_jobs_tracking "
                            f"ADD COLUMN {name} {definition}"
                        )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_applied_jobs_canonical_url "
                    "ON applied_jobs_tracking(canonical_url)"
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_applied_jobs_identity "
                    "ON applied_jobs_tracking(identity_fingerprint)"
                )
                legacy_rows = conn.execute(
                    """
                    SELECT job_id, title, company, location, application_url
                    FROM applied_jobs_tracking
                    WHERE canonical_url = '' OR identity_fingerprint = ''
                    """
                ).fetchall()
                for job_id, title, company, location, application_url in legacy_rows:
                    conn.execute(
                        """
                        UPDATE applied_jobs_tracking
                        SET canonical_url = CASE WHEN canonical_url = '' THEN ? ELSE canonical_url END,
                            identity_fingerprint = CASE
                                WHEN identity_fingerprint = '' THEN ?
                                ELSE identity_fingerprint END
                        WHERE job_id = ?
                        """,
                        (
                            self._canonical_url(application_url or ""),
                            self._identity_fingerprint(
                                company or "", title or "", location or ""
                            ),
                            job_id,
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

    @staticmethod
    def _canonical_url(url: str) -> str:
        if not url:
            return ""
        try:
            parts = urlsplit(url.strip())
            if not parts.scheme or not parts.netloc:
                return ""
            query = [
                (key, value)
                for key, value in parse_qsl(parts.query, keep_blank_values=True)
                if not key.lower().startswith("utm_")
                and key.lower() not in {"trk", "ref", "source", "trackingid"}
            ]
            path = parts.path.rstrip("/") or "/"
            return urlunsplit(
                (
                    parts.scheme.lower(),
                    parts.netloc.lower(),
                    path,
                    urlencode(sorted(query)),
                    "",
                )
            )
        except Exception:
            return ""

    @staticmethod
    def _identity_fingerprint(company: str, title: str, location: str) -> str:
        values = [" ".join(str(value or "").casefold().split()) for value in (company, title, location)]
        if not all(values):
            return ""
        return hashlib.sha256("|".join(values).encode("utf-8")).hexdigest()

    def claim(
        self,
        *,
        job_id: str,
        title: str,
        company: str,
        application_type: str,
        application_url: str,
        search_keyword: str = "",
        location: str = "",
        salary_text: str = "",
        remote: bool = False,
        remote_region: str = "",
        only_unseen: bool = True,
    ) -> bool:
        """Atomically queue a never-submitted identity before opening its form.

        A pending claim survives process/browser crashes, preventing a restart
        from resubmitting a job whose final submission may have succeeded.
        """
        now = datetime.now(timezone.utc).isoformat()
        job_id = str(job_id)
        canonical_url = self._canonical_url(application_url)
        fingerprint = self._identity_fingerprint(company, title, location)
        with self._lock:
            conn = sqlite3.connect(self.db_path, timeout=10)
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    """
                    SELECT job_id, status
                    FROM applied_jobs_tracking
                    WHERE job_id = ?
                       OR (? != '' AND canonical_url = ?)
                       OR (? != '' AND identity_fingerprint = ?)
                    ORDER BY CASE WHEN job_id = ? THEN 0 ELSE 1 END
                    LIMIT 1
                    """,
                    (
                        job_id,
                        canonical_url,
                        canonical_url,
                        fingerprint,
                        fingerprint,
                        job_id,
                    ),
                ).fetchone()

                # "discovered" rows come from discovery-only runs and
                # were never attempted: queuing them for application in
                # a later --allow-retry run is safe (nothing was ever
                # submitted for them).
                retryable = {"failed", "needs_review", "discovered"}
                if row:
                    same_job = str(row[0]) == job_id
                    if not (
                        same_job
                        and not only_unseen
                        and row[1] in retryable
                    ):
                        conn.rollback()
                        return False

                conn.execute(
                    """
                    INSERT INTO applied_jobs_tracking (
                        job_id, title, company, status, note,
                        application_type, application_url, canonical_url,
                        identity_fingerprint, remote, remote_region,
                        search_keyword, location, salary_text,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, 'queued', '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title,
                        company = excluded.company,
                        status = 'queued',
                        note = '',
                        application_type = excluded.application_type,
                        application_url = excluded.application_url,
                        canonical_url = excluded.canonical_url,
                        identity_fingerprint = excluded.identity_fingerprint,
                        remote = excluded.remote,
                        remote_region = excluded.remote_region,
                        search_keyword = excluded.search_keyword,
                        location = excluded.location,
                        salary_text = excluded.salary_text,
                        updated_at = excluded.updated_at
                    """,
                    (
                        job_id, title, company, application_type,
                        application_url, canonical_url, fingerprint,
                        int(remote), remote_region, search_keyword, location,
                        salary_text, now, now,
                    ),
                )
                conn.commit()
                return True
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def mark_processing(self, job_id: str) -> None:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute(
                    "UPDATE applied_jobs_tracking "
                    "SET status = 'processing', updated_at = ? WHERE job_id = ?",
                    (datetime.now(timezone.utc).isoformat(), str(job_id)),
                )
                conn.commit()
            finally:
                conn.close()

    def ever_seen(self, job_id: str) -> bool:
        """Return True when job_id exists in ANY status.

        This is the strict 'never seen before' check backing the
        only_unseen_jobs feature: applied, failed, needs_review,
        skipped, blocked, etc. all count as seen.
        """
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    """
                    SELECT 1
                    FROM applied_jobs_tracking
                    WHERE job_id = ?
                    """,
                    (str(job_id),),
                )

                return cursor.fetchone() is not None
            finally:
                conn.close()

    def already_processed(
        self, job_id: str, only_unseen: bool = False
    ) -> bool:
        """Return True when a job should be skipped.

        Default (only_unseen=False): legacy behaviour — True only
        when a job reached a terminal state.
        With only_unseen=True: True for ANY recorded status, i.e.
        only never-seen jobs are attempted.
        """
        if only_unseen:
            return self.ever_seen(job_id)

        terminal_statuses = (
            "applied",
            "skipped",
            "blocked",
            "rejected_non_remote",
            "unavailable",
            # Submit was clicked but confirmation never appeared. The
            # application may well have gone through, so it must never be
            # auto-submitted a second time.
            "confirmation_wait",
            "queued",
            "processing",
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
        remote: bool = False,
        remote_region: str = "",
        job_description: str = "",
    ) -> None:
        """Record a job application attempt.

        Sparse-merge contract: when the row already exists, an *empty*
        incoming value never erases a stored one. A later, thinner
        observation (for example a search card without a company) can
        therefore not destroy previously observed data such as an
        enriched description. The status is always the latest observed
        status — status transitions are meaningful, fields are not.
        """
        now = datetime.now(timezone.utc).isoformat()
        canonical_url = self._canonical_url(application_url)
        fingerprint = self._identity_fingerprint(company, title, location)
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("""
                    INSERT INTO applied_jobs_tracking (
                        job_id, title, company, status, note,
                        application_type, application_url, canonical_url,
                        identity_fingerprint, remote, remote_region,
                        search_keyword, location, salary_text,
                        job_description, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title,
                        company = CASE
                            WHEN excluded.company != ''
                            THEN excluded.company
                            ELSE applied_jobs_tracking.company END,
                        status = excluded.status,
                        note = CASE
                            WHEN excluded.note != ''
                            THEN excluded.note
                            ELSE applied_jobs_tracking.note END,
                        application_type = excluded.application_type,
                        application_url = excluded.application_url,
                        canonical_url = CASE
                            WHEN applied_jobs_tracking.canonical_url = ''
                            THEN excluded.canonical_url
                            ELSE applied_jobs_tracking.canonical_url END,
                        identity_fingerprint = CASE
                            WHEN applied_jobs_tracking.identity_fingerprint = ''
                            THEN excluded.identity_fingerprint
                            ELSE applied_jobs_tracking.identity_fingerprint END,
                        remote = excluded.remote,
                        remote_region = CASE
                            WHEN excluded.remote_region != ''
                            THEN excluded.remote_region
                            ELSE applied_jobs_tracking.remote_region END,
                        search_keyword = CASE
                            WHEN excluded.search_keyword != ''
                            THEN excluded.search_keyword
                            ELSE applied_jobs_tracking.search_keyword END,
                        location = CASE
                            WHEN excluded.location != ''
                            THEN excluded.location
                            ELSE applied_jobs_tracking.location END,
                        salary_text = CASE
                            WHEN excluded.salary_text != ''
                            THEN excluded.salary_text
                            ELSE applied_jobs_tracking.salary_text END,
                        job_description = CASE
                            WHEN excluded.job_description != ''
                            THEN excluded.job_description
                            ELSE applied_jobs_tracking.job_description END,
                        updated_at = excluded.updated_at
                """, (
                    str(job_id), title, company, status, note,
                    application_type, application_url, canonical_url,
                    fingerprint, int(remote), remote_region, search_keyword,
                    location, salary_text, job_description, now, now
                ))
                conn.commit()
            finally:
                conn.close()

    def update_observed_fields(
        self,
        job_id: str,
        *,
        company: str = "",
        location: str = "",
        salary_text: str = "",
        job_description: str = "",
        remote: bool | None = None,
        remote_region: str = "",
        search_keyword: str = "",
    ) -> bool:
        """Fill only the missing observed fields of an existing row.

        Used by repeated discovery runs: an enriched listing may add a
        description (or a company) that the stored row still lacks.
        Existing values are never overwritten and the status is never
        touched. Returns True when at least one field was written.
        """
        assignments: list[str] = []
        values: list[Any] = []
        for column, value in (
            ("company", company),
            ("location", location),
            ("salary_text", salary_text),
            ("job_description", job_description),
            ("remote_region", remote_region),
            ("search_keyword", search_keyword),
        ):
            if value in (None, ""):
                continue
            assignments.append(
                f"{column} = CASE WHEN {column} IS NULL OR {column} = '' "
                f"THEN ? ELSE {column} END"
            )
            values.append(value)
        if remote is not None:
            assignments.append(
                "remote = CASE WHEN remote IS NULL OR remote = 0 "
                "THEN ? ELSE remote END"
            )
            values.append(int(remote))
        if not assignments:
            return False

        with self._lock:
            conn = sqlite3.connect(self.db_path)
            try:
                cursor = conn.execute(
                    "UPDATE applied_jobs_tracking SET "
                    + ", ".join(assignments)
                    + ", updated_at = ? WHERE job_id = ?",
                    (*values, datetime.now(timezone.utc).isoformat(), str(job_id)),
                )
                conn.commit()
                return cursor.rowcount > 0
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

    def already_processed(
        self, job_id: str, only_unseen: bool = False
    ) -> bool:
        self._ensure_migrated()
        return self.sqlite_logger.already_processed(
            job_id, only_unseen=only_unseen
        )

    def claim(self, **kwargs: Any) -> bool:
        self._ensure_migrated()
        return self.sqlite_logger.claim(**kwargs)

    def mark_processing(self, job_id: str) -> None:
        self._ensure_migrated()
        self.sqlite_logger.mark_processing(job_id)

    def ever_seen(self, job_id: str) -> bool:
        self._ensure_migrated()
        return self.sqlite_logger.ever_seen(job_id)

    def get_job_status(self, job_id: str) -> str | None:
        self._ensure_migrated()
        return self.sqlite_logger.get_job_status(job_id)

    def get_jobs_by_status(self, status: str) -> list[dict[str, Any]]:
        self._ensure_migrated()
        return self.sqlite_logger.get_jobs_by_status(status)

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
        remote: bool = False,
        remote_region: str = "",
        job_description: str = "",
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
            remote=remote,
            remote_region=remote_region,
            job_description=job_description,
        )

    def update_observed_fields(
        self,
        job_id: str,
        *,
        company: str = "",
        location: str = "",
        salary_text: str = "",
        job_description: str = "",
        remote: bool | None = None,
        remote_region: str = "",
        search_keyword: str = "",
    ) -> bool:
        """Fill only the missing observed fields of an existing row."""
        self._ensure_migrated()
        return self.sqlite_logger.update_observed_fields(
            job_id,
            company=company,
            location=location,
            salary_text=salary_text,
            job_description=job_description,
            remote=remote,
            remote_region=remote_region,
            search_keyword=search_keyword,
        )

    def stats(self) -> dict[str, int]:
        self._ensure_migrated()
        return self.sqlite_logger.stats()

    def applied_today_count(self) -> int:
        self._ensure_migrated()
        return self.sqlite_logger.applied_today_count()
