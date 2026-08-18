from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


CACHE_PATH = Path(
    "config/answer_cache.json"
)


class AnswerCache:

    def __init__(
        self,
        path: Path = CACHE_PATH,
    ):

        self.path = path

        if path.exists():

            try:

                self.data = json.loads(
                    path.read_text(
                        encoding="utf-8"
                    )
                )

            except Exception:

                self.data = {}

        else:

            self.data = {}

    # ========================================================
    # Lookup
    # ========================================================

    def get(
        self,
        question: str,
    ) -> dict | None:

        key = self._key(
            question
        )

        return self.data.get(
            key
        )

    # ========================================================
    # Store
    # ========================================================

    def put(
        self,
        *,
        question: str,
        canonical: str | None,
        answer,
        confidence: float,
        provider: str,
    ):

        key = self._key(
            question
        )

        self.data[key] = {
            "question": question,
            "canonical": canonical,
            "answer": answer,
            "confidence": confidence,
            "provider": provider,
        }

        self._save()

    # ========================================================
    # Normalization
    # ========================================================

    @staticmethod
    def _normalize(
        question: str,
    ) -> str:

        text = question.lower()

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        text = re.sub(
            r"[^\w\s]",
            "",
            text,
        )

        return text.strip()

    @classmethod
    def _key(
        cls,
        question: str,
    ) -> str:

        normalized = cls._normalize(
            question
        )

        return hashlib.sha256(
            normalized.encode(
                "utf-8"
            )
        ).hexdigest()

    # ========================================================
    # Persistence
    # ========================================================

    def _save(self):

        self.path.write_text(
            json.dumps(
                self.data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )