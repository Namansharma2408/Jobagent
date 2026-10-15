"""Idempotency: never submit the same application twice."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


def build_idempotency_key(
    provider: str, job_id: str, applicant_id: str
) -> str:
    raw = (
        f"{(provider or '').strip().lower()}|"
        f"{(job_id or '').strip().lower()}|"
        f"{(applicant_id or '').strip().lower()}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class SubmissionRecord:
    pass


class IdempotencyStore:
    """Durable (sqlite) record of submitted applications."""

    def __init__(self, db_path: str | Path = "data/jobagent.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path, timeout=10)

    def _init(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS application_submissions (
                    idempotency_key TEXT PRIMARY KEY,
                    provider TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    applicant_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    submission_id TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    metadata_json TEXT
                )
                """
            )
            conn.commit()

    def already_submitted(
        self, provider: str, job_id: str, applicant_id: str
    ) -> bool:
        key = build_idempotency_key(provider, job_id, applicant_id)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM application_submissions "
                "WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return bool(row) and row[0] in ("SUBMITTED", "UNKNOWN_SUBMISSION_STATE")

    def get_status(
        self, provider: str, job_id: str, applicant_id: str
    ) -> str | None:
        key = build_idempotency_key(provider, job_id, applicant_id)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM application_submissions "
                "WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return row[0] if row else None

    def record_submission_started(
        self,
        provider: str,
        job_id: str,
        applicant_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        key = build_idempotency_key(provider, job_id, applicant_id)
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO application_submissions (
                    idempotency_key, provider, job_id, applicant_id,
                    status, created_at, updated_at, metadata_json
                ) VALUES (?, ?, ?, ?, 'SUBMITTING', ?, ?, ?)
                ON CONFLICT(idempotency_key) DO UPDATE SET
                    status=excluded.status, updated_at=excluded.updated_at
                """,
                (
                    key,
                    provider,
                    job_id,
                    applicant_id,
                    now,
                    now,
                    json.dumps(metadata or {}),
                ),
            )
            conn.commit()
        return key

    def mark_submitted(
        self,
        provider: str,
        job_id: str,
        applicant_id: str,
        *,
        submission_id: str = "",
    ) -> None:
        key = build_idempotency_key(provider, job_id, applicant_id)
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE application_submissions SET status='SUBMITTED', "
                "submission_id=?, updated_at=? WHERE idempotency_key=?",
                (submission_id, now, key),
            )
            conn.commit()

    def mark_unknown(
        self, provider: str, job_id: str, applicant_id: str
    ) -> None:
        """Submission may have occurred but is unconfirmed.

        The entry is treated as already-submitted for duplicate
        protection purposes until verified externally.
        """
        key = build_idempotency_key(provider, job_id, applicant_id)
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO application_submissions (
                    idempotency_key, provider, job_id, applicant_id,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'UNKNOWN_SUBMISSION_STATE', ?, ?)
                ON CONFLICT(idempotency_key) DO UPDATE SET
                    status='UNKNOWN_SUBMISSION_STATE', updated_at=excluded.updated_at
                """,
                (key, provider, job_id, applicant_id, now, now),
            )
            conn.commit()

    def clear(self, provider: str, job_id: str, applicant_id: str) -> None:
        key = build_idempotency_key(provider, job_id, applicant_id)
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM application_submissions WHERE idempotency_key=?",
                (key,),
            )
            conn.commit()

    def duplicate_prevention_count(self) -> int:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM application_submissions "
                "WHERE status IN ('SUBMITTED','UNKNOWN_SUBMISSION_STATE')"
            ).fetchone()
        return int(row[0])
