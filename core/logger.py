from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG_PATH = Path("data/applied_jobs.json")


class AppliedJobsLogger:
    def __init__(self, log_path: str | Path = DEFAULT_LOG_PATH) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._entries: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if not self.log_path.exists():
            return
        try:
            rows = json.loads(self.log_path.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise TypeError("log root must be a list")
            self._entries = {str(row["job_id"]): row for row in rows if isinstance(row, dict) and "job_id" in row}
        except (json.JSONDecodeError, OSError, TypeError, KeyError):
            print("[logger] Existing log could not be read; starting fresh.")
            self._entries = {}

    def _flush(self) -> None:
        rows = list(self._entries.values())
        tmp = self.log_path.with_suffix(self.log_path.suffix + ".tmp")
        tmp.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.log_path)

    def already_processed(self, job_id: str) -> bool:
        entry = self._entries.get(str(job_id))
        return bool(entry and entry.get("status") == "applied")

    def record(self, job_id: str, title: str, company: str, status: str, note: str = "",
               application_type: str = "unknown", application_url: str = "") -> None:
        with self._lock:
            self._entries[str(job_id)] = {
                "job_id": str(job_id), "title": title, "company": company,
                "status": status, "note": note, "application_type": application_type,
                "application_url": application_url, "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self._flush()

    def stats(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for row in self._entries.values():
            status = row.get("status", "unknown")
            counts[status] = counts.get(status, 0) + 1
        return counts

    def applied_today_count(self) -> int:
        today = datetime.now(timezone.utc).date().isoformat()
        return sum(1 for row in self._entries.values()
                   if row.get("status") == "applied" and row.get("timestamp", "").startswith(today))
