"""SQLite-backed store for career page monitoring.

Two concerns live here:

1. The page registry: every career page URL with its company label,
   detected platform, health status and last-scan bookkeeping. It is
   synced from config/career_pages.txt on every run, so the txt file
   stays the human-editable source of truth while SQLite adds history.
2. The seen-jobs snapshot: a fingerprint of every job ever observed on
   a page, when it was first seen, and whether an application was
   attempted. A job is "new" when its fingerprint is not in this table
   at scan time.

The database intentionally uses the stdlib sqlite3 module (no ORM) to
match the lightweight style of the rest of the project.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_DB_PATH = Path("data/pages.db")

# Segments that never identify a company in a URL path.
GENERIC_PATH_SEGMENTS = {
    "job", "jobs",
    "career", "careers",
    "company", "companies",
    "en-us", "en-gb", "en-in", "en",
    "us", "in", "global",
    "search", "search-results",
    "experienced", "position", "positions",
    "listings", "listing", "open-positions",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS pages (
    url TEXT PRIMARY KEY,
    company TEXT NOT NULL DEFAULT '',
    platform TEXT NOT NULL DEFAULT 'generic',
    enabled INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'unknown',
    http_status INTEGER,
    last_error TEXT NOT NULL DEFAULT '',
    last_checked_at TEXT,
    last_job_count INTEGER NOT NULL DEFAULT 0,
    last_scan_at TEXT,
    consecutive_failures INTEGER NOT NULL DEFAULT 0,
    added_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS seen_jobs (
    job_key TEXT PRIMARY KEY,
    page_url TEXT NOT NULL,
    title TEXT NOT NULL,
    company TEXT NOT NULL DEFAULT '',
    job_url TEXT NOT NULL DEFAULT '',
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    times_seen INTEGER NOT NULL DEFAULT 1,
    applied_status TEXT,
    applied_at TEXT
);

CREATE INDEX IF NOT EXISTS ix_seen_jobs_page ON seen_jobs (page_url);
CREATE INDEX IF NOT EXISTS ix_seen_jobs_first_seen ON seen_jobs (first_seen_at);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", (title or "")).strip().lower()


def company_from_url(url: str) -> str:
    """Best-effort company slug from a career page URL.

    Prefers the first meaningful path segment
    (boards.greenhouse.io/acme -> acme), falls back to the tenant
    subdomain (acme.wd1.myworkdayjobs.com -> acme).
    """

    try:
        parsed = urlparse(url)
    except Exception:
        return ""

    segments = [
        segment.lower().rstrip("/")
        for segment in parsed.path.split("/")
        if segment
    ]

    for segment in segments:
        if segment not in GENERIC_PATH_SEGMENTS:
            return segment[:160]

    host = (parsed.hostname or "").lower()
    parts = [part for part in host.split(".") if part]

    skip = {"www", "jobs", "boards", "job-boards", "careers", "apply"}
    for index, part in enumerate(parts):
        if part in skip:
            continue
        if index == len(parts) - 1:
            break  # TLD-ish label (com / io / jobs)
        return part[:160]

    return ""


def job_fingerprint(
    platform: str,
    company: str,
    raw_id: str,
    title: str,
    href_or_url: str,
) -> str:
    """Stable identity for a posting across scans.

    ATS postings have stable hrefs (/jobs/<id>), so raw id + href path
    carries the identity; the normalized title keeps generic sites
    (where hrefs churn) detectable too.
    """

    path = re.split(r"[?#]", href_or_url or "", maxsplit=1)[0]
    basis = "|".join(
        (
            (platform or "").strip().lower(),
            normalize_title(company),
            (raw_id or "").strip(),
            normalize_title(title),
            path.strip().lower(),
        )
    )
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:16]


@dataclass
class PageEntry:
    url: str
    company: str = ""
    platform: str = "generic"


@dataclass
class SeenJob:
    job_key: str
    page_url: str
    title: str
    company: str
    job_url: str
    first_seen_at: str
    last_seen_at: str
    times_seen: int


class PagesStore:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ----------------------------------------------------
    # Page registry
    # ----------------------------------------------------

    def sync_registry(self, entries: list[PageEntry]) -> dict[str, int]:
        """Add unknown URLs, re-enable known ones, disable removed ones."""

        now = utc_now()
        added = 0
        updated = 0

        with self._lock:
            existing = {
                row["url"]: row
                for row in self._conn.execute(
                    "SELECT url FROM pages"
                ).fetchall()
            }

            wanted = set()
            for entry in entries:
                url = entry.url.rstrip("/")
                if not url or url in wanted:
                    continue
                wanted.add(url)

                if url not in existing:
                    self._conn.execute(
                        "INSERT INTO pages (url, company, platform, added_at)"
                        " VALUES (?, ?, ?, ?)",
                        (url, entry.company, entry.platform, now),
                    )
                    added += 1
                else:
                    self._conn.execute(
                        "UPDATE pages SET enabled = 1,"
                        " company = CASE WHEN ? != '' THEN ? ELSE company END,"
                        " platform = CASE WHEN ? != 'generic' THEN ? ELSE platform END"
                        " WHERE url = ?",
                        (entry.company, entry.company,
                         entry.platform, entry.platform, url),
                    )
                    updated += 1

            removed = 0
            for url in set(existing) - wanted:
                self._conn.execute(
                    "UPDATE pages SET enabled = 0 WHERE url = ?", (url,)
                )
                removed += 1

            self._conn.commit()

        return {"added": added, "updated": updated, "disabled": removed}

    def enabled_pages(self) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(
                "SELECT * FROM pages WHERE enabled = 1 ORDER BY url"
            ).fetchall()

    def all_pages(self) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(
                "SELECT * FROM pages ORDER BY enabled DESC, url"
            ).fetchall()

    def record_health(
        self,
        url: str,
        *,
        status: str,
        http_status: int | None = None,
        error: str = "",
        job_count: int | None = None,
        scanned: bool = False,
    ) -> None:
        """Persist the outcome of one page check/scan."""

        url = url.rstrip("/")
        ok = status == "ok"
        with self._lock:
            row = self._conn.execute(
                "SELECT consecutive_failures FROM pages WHERE url = ?", (url,)
            ).fetchone()
            failures = 0 if ok else ((row["consecutive_failures"] if row else 0) + 1)

            sets = [
                "status = ?",
                "last_error = ?",
                "last_checked_at = ?",
                "consecutive_failures = ?",
            ]
            params: list = [status, error[:500], utc_now(), failures]

            if http_status is not None:
                sets.append("http_status = ?")
                params.append(http_status)

            if job_count is not None:
                sets.append("last_job_count = ?")
                params.append(job_count)

            if scanned:
                sets.append("last_scan_at = ?")
                params.append(utc_now())

            params.append(url)
            self._conn.execute(
                f"UPDATE pages SET {', '.join(sets)} WHERE url = ?", params
            )
            self._conn.commit()

    def set_platform(self, url: str, platform: str) -> None:
        url = url.rstrip("/")
        with self._lock:
            self._conn.execute(
                "UPDATE pages SET platform = ? WHERE url = ?",
                (platform, url),
            )
            self._conn.commit()

    def health_summary(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        with self._lock:
            rows = self._conn.execute(
                "SELECT status, COUNT(*) AS n FROM pages WHERE enabled = 1"
                " GROUP BY status"
            ).fetchall()
        for row in rows:
            counts[row["status"]] = row["n"]
        return counts

    # ----------------------------------------------------
    # Seen jobs
    # ----------------------------------------------------

    def register_seen(self, job_key: str, *, page_url: str, title: str,
                      company: str, job_url: str) -> bool:
        """Record one observation. Returns True only for brand-new jobs."""

        now = utc_now()
        with self._lock:
            exists = self._conn.execute(
                "SELECT 1 FROM seen_jobs WHERE job_key = ?", (job_key,)
            ).fetchone()

            if exists is None:
                self._conn.execute(
                    "INSERT INTO seen_jobs (job_key, page_url, title, company,"
                    " job_url, first_seen_at, last_seen_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (job_key, page_url, title, company, job_url, now, now),
                )
                is_new = True
            else:
                self._conn.execute(
                    "UPDATE seen_jobs SET last_seen_at = ?,"
                    " times_seen = times_seen + 1 WHERE job_key = ?",
                    (now, job_key),
                )
                is_new = False

            self._conn.commit()

        return is_new

    def known_job_keys(self) -> set[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT job_key FROM seen_jobs"
            ).fetchall()
        return {row["job_key"] for row in rows}

    def mark_applied(self, job_key: str, status: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE seen_jobs SET applied_status = ?, applied_at = ?"
                " WHERE job_key = ?",
                (status, utc_now(), job_key),
            )
            self._conn.commit()

    def new_jobs_since(self, since_iso: str) -> list[SeenJob]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM seen_jobs WHERE first_seen_at >= ?"
                " ORDER BY first_seen_at DESC",
                (since_iso,),
            ).fetchall()
        return [self._row_to_seen(row) for row in rows]

    def recent_jobs(self, limit: int = 25) -> list[SeenJob]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM seen_jobs ORDER BY first_seen_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_seen(row) for row in rows]

    @staticmethod
    def _row_to_seen(row: sqlite3.Row) -> SeenJob:
        return SeenJob(
            job_key=row["job_key"],
            page_url=row["page_url"],
            title=row["title"],
            company=row["company"],
            job_url=row["job_url"],
            first_seen_at=row["first_seen_at"],
            last_seen_at=row["last_seen_at"],
            times_seen=row["times_seen"],
        )

    # ----------------------------------------------------
    # Meta
    # ----------------------------------------------------

    def get_meta(self, key: str) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM meta WHERE key = ?", (key,)
            ).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?)"
                " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
            self._conn.commit()
