"""Persistent, per-source backoff state for polite browser navigation."""

from __future__ import annotations

import sqlite3
import threading
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path


DEFAULT_DB_PATH = Path("data/jobagent.db")
_LOCK = threading.Lock()


class SourceRateLimited(RuntimeError):
    def __init__(self, source: str, retry_after_seconds: float) -> None:
        self.source = source
        self.retry_after_seconds = max(0.0, retry_after_seconds)
        super().__init__(
            f"Source {source} is paused for "
            f"{self.retry_after_seconds:.0f}s after HTTP 429."
        )


class SourceRateLimiter:
    """Persist request and 429 counters and stop requests during backoff."""

    MAX_BACKOFF_SECONDS = 1800
    REPEATED_429_PAUSE_SECONDS = 3600

    def __init__(
        self,
        source: str,
        db_path: str | Path = DEFAULT_DB_PATH,
    ) -> None:
        self.source = (source or "unknown").strip().lower()
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path, timeout=10)

    def _init_db(self) -> None:
        with _LOCK:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS source_rate_limits (
                        source TEXT PRIMARY KEY,
                        request_count INTEGER NOT NULL DEFAULT 0,
                        rate_limited_count INTEGER NOT NULL DEFAULT 0,
                        consecutive_429 INTEGER NOT NULL DEFAULT 0,
                        last_request REAL,
                        last_success REAL,
                        backoff_until REAL NOT NULL DEFAULT 0,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def _row(self, conn):
        return conn.execute(
            "SELECT request_count, rate_limited_count, consecutive_429, "
            "last_request, last_success, backoff_until "
            "FROM source_rate_limits WHERE source = ?",
            (self.source,),
        ).fetchone()

    def before_request(self) -> None:
        self.ensure_available()
        now = time.time()
        with _LOCK:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO source_rate_limits (
                        source, request_count, last_request, updated_at
                    ) VALUES (?, 1, ?, ?)
                    ON CONFLICT(source) DO UPDATE SET
                        request_count = request_count + 1,
                        last_request = excluded.last_request,
                        updated_at = excluded.updated_at
                    """,
                    (
                        self.source,
                        now,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def ensure_available(self) -> None:
        now = time.time()
        with _LOCK:
            conn = self._connect()
            try:
                row = self._row(conn)
                backoff_until = float(row[5]) if row else 0.0
                if backoff_until > now:
                    raise SourceRateLimited(
                        self.source,
                        backoff_until - now,
                    )
            finally:
                conn.close()

    @staticmethod
    def _retry_after_seconds(value: str | None, now: float) -> float | None:
        if not value:
            return None
        try:
            return max(0.0, float(value.strip()))
        except (ValueError, TypeError):
            try:
                retry_at = parsedate_to_datetime(value)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                return max(0.0, retry_at.timestamp() - now)
            except (TypeError, ValueError, OverflowError):
                return None

    def record_response(
        self,
        status: int | None,
        retry_after: str | None = None,
    ) -> None:
        if status is None:
            return
        now = time.time()
        with _LOCK:
            conn = self._connect()
            try:
                row = self._row(conn)
                request_count = int(row[0]) if row else 0
                limited_count = int(row[1]) if row else 0
                consecutive = int(row[2]) if row else 0
                backoff_until = float(row[5]) if row else 0.0

                if status == 429:
                    limited_count += 1
                    consecutive += 1
                    delay = self._retry_after_seconds(retry_after, now)
                    if delay is None:
                        delay = min(
                            30 * (2 ** (consecutive - 1)),
                            self.MAX_BACKOFF_SECONDS,
                        )
                    if consecutive >= 3:
                        delay = max(delay, self.REPEATED_429_PAUSE_SECONDS)
                    backoff_until = max(backoff_until, now + delay)
                    success = row[4] if row else None
                else:
                    consecutive = 0
                    backoff_until = 0.0
                    success = now if 200 <= status < 400 else (
                        row[4] if row else None
                    )

                conn.execute(
                    """
                    INSERT INTO source_rate_limits (
                        source, request_count, rate_limited_count,
                        consecutive_429, last_success, backoff_until,
                        updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source) DO UPDATE SET
                        request_count = MAX(request_count, excluded.request_count),
                        rate_limited_count = excluded.rate_limited_count,
                        consecutive_429 = excluded.consecutive_429,
                        last_success = excluded.last_success,
                        backoff_until = excluded.backoff_until,
                        updated_at = excluded.updated_at
                    """,
                    (
                        self.source,
                        request_count,
                        limited_count,
                        consecutive,
                        success,
                        backoff_until,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def stats(self) -> dict[str, int | float | None]:
        with _LOCK:
            conn = self._connect()
            try:
                row = self._row(conn)
                if not row:
                    return {
                        "requests": 0,
                        "429_count": 0,
                        "last_request": None,
                        "last_success": None,
                        "backoff_until": None,
                    }
                return {
                    "requests": int(row[0]),
                    "429_count": int(row[1]),
                    "last_request": row[3],
                    "last_success": row[4],
                    "backoff_until": row[5] or None,
                }
            finally:
                conn.close()
