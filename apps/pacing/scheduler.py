"""Persistent application scheduler.

Survives process restarts. RUNNING entries discovered at startup
are demoted to UNKNOWN so submission state can be verified
externally before any resume decision.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

STATUSES = (
    "QUEUED",
    "READY",
    "RUNNING",
    "WAITING",
    "RETRY",
    "BLOCKED",
    "COMPLETED",
    "FAILED",
    "UNKNOWN",
)


@dataclass
class SchedulerEntry:
    application_id: str
    job_id: str
    provider: str
    status: str = "QUEUED"
    attempt_count: int = 0
    last_attempt_at: float | None = None
    next_attempt_at: float | None = None
    last_error: str = ""
    submission_id: str = ""
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    idempotency_key: str = ""

    def to_row(self) -> tuple:
        return (
            self.application_id,
            self.job_id,
            self.provider,
            self.status,
            self.attempt_count,
            self.last_attempt_at,
            self.next_attempt_at,
            self.last_error,
            self.submission_id,
            self.created_at,
            self.updated_at,
            self.idempotency_key,
        )

    @classmethod
    def from_row(cls, row: tuple) -> "SchedulerEntry":
        return cls(
            application_id=row[0],
            job_id=row[1],
            provider=row[2],
            status=row[3],
            attempt_count=int(row[4]),
            last_attempt_at=row[5],
            next_attempt_at=row[6],
            last_error=row[7] or "",
            submission_id=row[8] or "",
            created_at=row[9],
            updated_at=row[10],
            idempotency_key=row[11] or "",
        )


class ApplicationScheduler:
    def __init__(self, db_path: str | Path = "data/application_scheduler.db") -> None:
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
                CREATE TABLE IF NOT EXISTS application_queue (
                    application_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    last_attempt_at REAL,
                    next_attempt_at REAL,
                    last_error TEXT,
                    submission_id TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    idempotency_key TEXT
                )
                """
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "ux_scheduler_idempotency ON application_queue(idempotency_key)"
            )
            conn.commit()

    def enqueue(self, entry: SchedulerEntry) -> SchedulerEntry:
        entry.updated_at = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO application_queue VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                entry.to_row(),
            )
            conn.commit()
        return entry

    def enqueue_if_absent(self, entry: SchedulerEntry) -> bool:
        """True when enqueued; False when the idempotency key exists."""
        try:
            self.enqueue(entry)
            return True
        except sqlite3.IntegrityError:
            return False

    def get(self, application_id: str) -> SchedulerEntry | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM application_queue WHERE application_id=?",
                (application_id,),
            ).fetchone()
        return SchedulerEntry.from_row(row) if row else None

    def update(self, entry: SchedulerEntry) -> None:
        entry.updated_at = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE application_queue SET job_id=?, provider=?, status=?, "
                "attempt_count=?, last_attempt_at=?, next_attempt_at=?, "
                "last_error=?, submission_id=?, created_at=?, updated_at=?, "
                "idempotency_key=? WHERE application_id=?",
                (
                    entry.job_id,
                    entry.provider,
                    entry.status,
                    entry.attempt_count,
                    entry.last_attempt_at,
                    entry.next_attempt_at,
                    entry.last_error,
                    entry.submission_id,
                    entry.created_at,
                    entry.updated_at,
                    entry.idempotency_key,
                    entry.application_id,
                ),
            )
            conn.commit()

    def list_by_status(self, status: str) -> list[SchedulerEntry]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM application_queue WHERE status=? "
                "ORDER BY created_at",
                (status,),
            ).fetchall()
        return [SchedulerEntry.from_row(r) for r in rows]

    def due(self, now: float | None = None) -> list[SchedulerEntry]:
        now = now if now is not None else time.time()
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM application_queue WHERE status IN ('QUEUED','RETRY') "
                "AND (next_attempt_at IS NULL OR next_attempt_at <= ?) "
                "ORDER BY created_at",
                (now,),
            ).fetchall()
        return [SchedulerEntry.from_row(r) for r in rows]

    def recover_interrupted(self) -> list[SchedulerEntry]:
        """Mark RUNNING entries UNKNOWN after a restart."""
        interrupted = self.list_by_status("RUNNING")
        for entry in interrupted:
            entry.status = "UNKNOWN"
            entry.last_error = "process restart recovery"
            self.update(entry)
        return interrupted

    def schedule_retry(
        self,
        application_id: str,
        *,
        delay_seconds: float,
        error: str,
    ) -> SchedulerEntry | None:
        entry = self.get(application_id)
        if entry is None:
            return None
        entry.status = "RETRY"
        entry.attempt_count += 1
        entry.last_attempt_at = time.time()
        entry.next_attempt_at = time.time() + delay_seconds
        entry.last_error = error
        self.update(entry)
        return entry

    def block(self, application_id: str, *, reason: str) -> None:
        entry = self.get(application_id)
        if entry:
            entry.status = "BLOCKED"
            entry.last_error = reason
            self.update(entry)
