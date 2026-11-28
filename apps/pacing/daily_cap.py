"""Self-adjusting daily submission cap per board.

LinkedIn does not publish its Easy Apply daily limit. The cap finds it
from observation instead:

* each day starts with ``cap`` submissions allowed;
* when the board shows its daily-limit message, the count reached that
  day is an upper bound (``limit_seen``) and the run stops;
* the next day's cap is ``target_share`` (80%) of the lowest limit seen;
* a day that used its whole cap without a limit message raises the cap
  by ``growth`` (20%), never past ``target_share`` of a known limit and
  never past ``max_cap``.

Only verified submissions count. Dry runs never touch the cap. State is
kept in ``data/daily_caps.json`` (git-ignored ``data/``).
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

_DEFAULTS: dict[str, Any] = {
    "start_cap": 20,
    "min_cap": 5,
    "max_cap": 150,
    "growth": 1.2,
    "target_share": 0.8,
}
STATE_PATH = Path("data/daily_caps.json")


def load_settings(board: str, path: Path | None = None) -> dict[str, Any]:
    settings = dict(_DEFAULTS)
    try:
        import yaml

        cfg = path or Path(os.environ.get("JOBAGENT_AUTOMATION_CONFIG", "config/automation.yaml"))
        raw = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
        section = ((raw.get("daily_caps") or {}).get(board)) or {}
        if isinstance(section, dict):
            settings.update({k: v for k, v in section.items() if k in _DEFAULTS or k == "enabled"})
    except Exception:
        pass
    return settings


@dataclass
class DailyCap:
    board: str
    settings: dict[str, Any] = field(default_factory=dict)
    path: Path = STATE_PATH
    today: str = ""
    state: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, board: str, *, path: Path | None = None, today: date | None = None,
             settings: dict[str, Any] | None = None) -> "DailyCap":
        cap = cls(board=board, settings=settings or load_settings(board), path=path or STATE_PATH,
                  today=(today or date.today()).isoformat())
        try:
            everything = json.loads(cap.path.read_text(encoding="utf-8"))
        except Exception:
            everything = {}
        cap.state = dict(everything.get(board) or {})
        cap._roll_over()
        return cap

    # ------------------------------------------------------------ state

    def _roll_over(self) -> None:
        s = self.settings
        state = self.state
        if not state:
            self.state = {"day": self.today, "cap": int(s["start_cap"]), "count": 0,
                          "hit_today": False, "limit_seen": None, "history": []}
            return
        if state.get("day") == self.today:
            return
        count, cap = int(state.get("count", 0)), int(state.get("cap", s["start_cap"]))
        limit_seen = state.get("limit_seen")
        if state.get("hit_today"):
            new_cap = math.floor(float(s["target_share"]) * count)
        elif count >= cap:
            new_cap = math.ceil(cap * float(s["growth"]))
            if limit_seen:
                new_cap = min(new_cap, math.floor(float(s["target_share"]) * int(limit_seen)))
        else:
            new_cap = cap
        new_cap = max(int(s["min_cap"]), min(int(s["max_cap"]), int(new_cap)))
        history = list(state.get("history", []))[-29:]
        history.append({"day": state.get("day"), "cap": cap, "count": count, "hit": bool(state.get("hit_today"))})
        self.state = {"day": self.today, "cap": new_cap, "count": 0, "hit_today": False,
                      "limit_seen": limit_seen, "history": history}

    def _save(self) -> None:
        try:
            everything = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            everything = {}
        everything[self.board] = self.state
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(everything, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    # ------------------------------------------------------------ API

    @property
    def enabled(self) -> bool:
        return bool(self.settings.get("enabled", True))

    @property
    def cap(self) -> int:
        return int(self.state["cap"])

    @property
    def count(self) -> int:
        return int(self.state["count"])

    def remaining(self) -> int:
        if not self.enabled:
            return 10**9
        if self.state.get("hit_today"):
            return 0
        return max(0, self.cap - self.count)

    def record_submission(self) -> None:
        self.state["count"] = self.count + 1
        self._save()

    def record_limit_hit(self) -> None:
        """The board said "daily limit reached" after ``count`` submissions."""
        self.state["hit_today"] = True
        seen = self.state.get("limit_seen")
        if self.count > 0:  # a hit before any submission today says nothing about the limit
            self.state["limit_seen"] = min(int(seen), self.count) if seen else self.count
        self._save()

    def describe(self) -> str:
        limit = self.state.get("limit_seen")
        return (f"{self.board} daily cap {self.count}/{self.cap}"
                + (f" (limit seen at {limit})" if limit else "")
                + (" — limit reached today" if self.state.get("hit_today") else ""))
