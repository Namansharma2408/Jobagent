from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class KnowledgeBase:
    """
    Human-editable persistent knowledge store.

    `answers` is authoritative. Manual edits should use:
        source = "user"
        confidence = 1.0
    """

    def __init__(
        self,
        path: str | Path = "config/knowledge.json",
    ) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.data = self._load()

    @staticmethod
    def _canonical(question: str) -> str:
        import re
        value = re.sub(r"\s+", " ", question or "").strip().lower()
        value = re.sub(r"[^a-z0-9]+", "_", value)
        value = re.sub(r"_+", "_", value)
        return value.strip("_")[:200]

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "version": 1,
                "updated_at": "",
                "answers": {},
                "unknown_questions": {},
            }

        try:
            data = json.loads(
                self.path.read_text(encoding="utf-8")
            )
            if not isinstance(data, dict):
                raise ValueError("Knowledge file must contain an object.")
        except Exception:
            data = {}

        data.setdefault("version", 1)
        data.setdefault("updated_at", "")
        data.setdefault("answers", {})
        data.setdefault("unknown_questions", {})
        return data

    def _flush(self) -> None:
        self.data["updated_at"] = (
            datetime.now(timezone.utc).isoformat()
        )
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                self.data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        tmp.replace(self.path)

    def get_answer(self, question: str) -> str | None:
        canonical = self._canonical(question)
        answers = self.data.get("answers", {})

        entry = answers.get(canonical)

        if isinstance(entry, str):
            return entry.strip() or None

        if isinstance(entry, dict):
            value = (
                entry.get("answer")
                or entry.get("value")
                or entry.get("suggested_answer")
            )
            return str(value).strip() if value else None

        # Fuzzy equality against stored human-readable questions.
        normalized = " ".join(
            str(question).lower().split()
        )
        for key, item in answers.items():
            if not isinstance(item, dict):
                continue
            stored_question = item.get("question") or key
            if " ".join(
                str(stored_question).lower().split()
            ) == normalized:
                value = (
                    item.get("answer")
                    or item.get("value")
                    or item.get("suggested_answer")
                )
                if value:
                    return str(value).strip()

        return None

    def save_answer(
        self,
        question: str,
        answer: str,
        *,
        source: str = "ollama",
        confidence: float = 0.0,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        question = str(question or "").strip()
        answer = str(answer or "").strip()

        if not question or not answer:
            return

        canonical = self._canonical(question)

        with self._lock:
            self.data["answers"][canonical] = {
                "canonical": canonical,
                "question": question,
                "answer": answer,
                "source": source,
                "confidence": float(confidence),
                "updated_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "metadata": metadata or {},
            }

            self.data["unknown_questions"].pop(
                canonical,
                None,
            )

            self._flush()

    def record_unknown(
        self,
        question: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        question = str(question or "").strip()
        if not question:
            return

        canonical = self._canonical(question)
        now = datetime.now(timezone.utc).isoformat()

        with self._lock:
            existing = self.data["unknown_questions"].get(
                canonical
            )

            if not isinstance(existing, dict):
                self.data["unknown_questions"][canonical] = {
                    "canonical": canonical,
                    "question": question,
                    "status": "needs_resolution",
                    "suggested_answer": "",
                    "confidence": 0.0,
                    "times_seen": 1,
                    "first_seen": now,
                    "last_seen": now,
                    "variants": [question],
                    "metadata": metadata or {},
                }
            else:
                # Stored counters may be strings like '2.0'; never let
                # a malformed counter break unknown-question recording.
                try:
                    times_seen = int(
                        float(
                            existing.get(
                                "times_seen",
                                0,
                            )
                        )
                    )
                except (
                    TypeError,
                    ValueError,
                ):
                    times_seen = 0

                existing["times_seen"] = (
                    times_seen + 1
                )
                existing["last_seen"] = now
                variants = existing.setdefault(
                    "variants", []
                )
                if question not in variants:
                    variants.append(question)

                if metadata:
                    existing["metadata"] = metadata

            self._flush()
