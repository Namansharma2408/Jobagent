"""Deterministic artifact layout writer + timeline logger."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class Timeline:
    def __init__(self) -> None:
        self.start = time.monotonic()
        self.events: list[dict[str, Any]] = []

    def log(self, event: str, detail: str = "") -> None:
        elapsed = time.monotonic() - self.start
        self.events.append({
            "t": round(elapsed, 2),
            "event": event,
            "detail": (detail or "")[:500],
        })

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(e) for e in self.events)


def ensure_job_dir(root: Path, provider: str, job_id: int) -> Path:
    path = root / provider / f"job_{job_id}"
    for sub in ("screenshots", "dom", "forms"):
        (path / sub).mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False)[:2_000_000],
                    encoding="utf-8")


def write_jsonl(path: Path, rows: list[Any], *, cap: int = 5000) -> None:
    lines = [json.dumps(r, ensure_ascii=False)[:5000] for r in rows[:cap]]
    path.write_text("\n".join(lines), encoding="utf-8")
