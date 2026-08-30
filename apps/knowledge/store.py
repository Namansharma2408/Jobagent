from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any


class KnowledgeStore:
    """
    Persistent knowledge store for form answers.

    Important distinction:

    1. Trusted answers
       - profile-derived
       - manually supplied
       - deterministic
       - previously verified

    2. Unknown questions
       - questions we encountered but could not resolve

    3. Generated answers
       - deliberately NOT treated as permanent factual truth
       - may be saved with metadata for later regression/learning
    """

    def __init__(
        self,
        path: str | Path = "config/knowledge.json",
    ) -> None:
        self.path = Path(path)

    # ------------------------------------------------------------------
    # File handling
    # ------------------------------------------------------------------

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "version": 2,
                "updated_at": None,
                "answers": {},
                "unknown_questions": {},
            }

        try:
            data = json.loads(
                self.path.read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            json.JSONDecodeError,
            TypeError,
        ) as exc:
            print(
                "[knowledge] load failed: "
                f"{type(exc).__name__}: {exc}"
            )

            return {
                "version": 2,
                "updated_at": None,
                "answers": {},
                "unknown_questions": {},
            }

        if not isinstance(
            data,
            dict,
        ):
            return {
                "version": 2,
                "updated_at": None,
                "answers": {},
                "unknown_questions": {},
            }

        if not isinstance(
            data.get("answers"),
            dict,
        ):
            data["answers"] = {}

        if not isinstance(
            data.get("unknown_questions"),
            dict,
        ):
            data["unknown_questions"] = {}

        return data

    def _save(
        self,
        data: dict[str, Any],
    ) -> None:

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        data["version"] = max(
            int(data.get("version", 1)),
            2,
        )

        data["updated_at"] = (
            time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(),
            )
        )

        temporary = self.path.with_suffix(
            self.path.suffix + ".tmp"
        )

        temporary.write_text(
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

        temporary.replace(
            self.path
        )

    # ------------------------------------------------------------------
    # Canonicalization
    # ------------------------------------------------------------------

    @staticmethod
    def canonical(
        question: str,
    ) -> str:

        text = str(
            question or ""
        ).lower().strip()

        text = re.sub(
            r"[^a-z0-9]+",
            "_",
            text,
        )

        return text.strip("_")

    @staticmethod
    def _normalize(
        value: str,
    ) -> str:

        return re.sub(
            r"\s+",
            " ",
            str(value or "")
            .strip()
            .lower(),
        )

    # ------------------------------------------------------------------
    # Read answer
    # ------------------------------------------------------------------

    def get_answer(
        self,
        question: str,
    ) -> str | None:

        question = str(
            question or ""
        ).strip()

        if not question:
            return None

        data = self._load()
        answers = data.get(
            "answers",
            {},
        )

        if not isinstance(
            answers,
            dict,
        ):
            return None

        canonical = self.canonical(
            question
        )

        # --------------------------------------------------------------
        # Direct canonical lookup.
        # --------------------------------------------------------------

        entry = answers.get(
            canonical
        )

        answer = self._extract_answer(
            entry
        )

        if answer:
            return answer

        # --------------------------------------------------------------
        # Exact normalized-question fallback.
        # --------------------------------------------------------------

        normalized = self._normalize(
            question
        )

        for key, entry in answers.items():

            if not isinstance(
                entry,
                dict,
            ):
                continue

            stored_question = (
                entry.get("question")
                or entry.get("canonical")
                or key
            )

            if (
                self._normalize(
                    str(stored_question)
                )
                != normalized
            ):
                continue

            answer = self._extract_answer(
                entry
            )

            if answer:
                return answer

        return None

    @staticmethod
    def _extract_answer(
        entry: Any,
    ) -> str | None:

        if isinstance(
            entry,
            str,
        ):
            value = entry.strip()

            return value or None

        if not isinstance(
            entry,
            dict,
        ):
            return None

        # --------------------------------------------------------------
        # Don't use an explicitly dynamic/generated-empty record.
        # --------------------------------------------------------------

        metadata = entry.get(
            "metadata",
            {},
        )

        if isinstance(
            metadata,
            dict,
        ):
            if metadata.get(
                "generate_dynamically"
            ):
                return None

            if metadata.get(
                "generated"
            ) and not metadata.get(
                "verified"
            ):
                return None

        for key in (
            "answer",
            "value",
            "suggested_answer",
        ):
            value = entry.get(
                key
            )

            if value is None:
                continue

            value = str(
                value
            ).strip()

            if value:
                return value

        return None

    # ------------------------------------------------------------------
    # Save trusted answer
    # ------------------------------------------------------------------

    def save(
        self,
        question: str,
        answer: str,
        *,
        source: str = "manual",
        confidence: float = 1.0,
        metadata: dict[str, Any] | None = None,
    ) -> None:

        question = str(
            question or ""
        ).strip()

        answer = str(
            answer or ""
        ).strip()

        if not question or not answer:
            return

        data = self._load()

        canonical = self.canonical(
            question
        )

        metadata = dict(
            metadata or {}
        )

        # --------------------------------------------------------------
        # NEVER store an Ollama-generated file answer.
        # --------------------------------------------------------------

        kind = str(
            metadata.get(
                "kind",
                "",
            )
        ).lower()

        if (
            kind == "file"
            and source.lower() in {
                "ollama",
                "llm",
                "generated",
            }
        ):
            print(
                "[knowledge] refusing generated FILE answer: "
                f"{question!r}"
            )
            return

        data["answers"][
            canonical
        ] = {
            "canonical": canonical,
            "question": question,
            "answer": answer,
            "source": source,
            "confidence": max(
                0.0,
                min(
                    1.0,
                    float(confidence),
                ),
            ),
            "updated_at": (
                time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ",
                    time.gmtime(),
                )
            ),
            "metadata": metadata,
        }

        # A successfully resolved answer should no longer be unknown.
        data[
            "unknown_questions"
        ].pop(
            canonical,
            None,
        )

        self._save(
            data
        )

    # ------------------------------------------------------------------
    # Save generated answer separately
    # ------------------------------------------------------------------

    def save_generated(
        self,
        question: str,
        answer: str,
        *,
        confidence: float = 0.0,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Store a generated answer without treating it as trusted truth.

        This is intentionally NOT placed into `answers`.

        It will be useful later for the regression/learning system.
        """

        question = str(
            question or ""
        ).strip()

        answer = str(
            answer or ""
        ).strip()

        if not question or not answer:
            return

        data = self._load()

        generated = data.setdefault(
            "generated_answers",
            {},
        )

        if not isinstance(
            generated,
            dict,
        ):
            generated = {}
            data["generated_answers"] = generated

        canonical = self.canonical(
            question
        )

        entry = generated.get(
            canonical
        )

        if not isinstance(
            entry,
            dict,
        ):
            entry = {
                "canonical": canonical,
                "question": question,
                "variants": [],
                "answers": [],
            }

        variants = entry.setdefault(
            "variants",
            [],
        )

        if question not in variants:
            variants.append(
                question
            )

        answers = entry.setdefault(
            "answers",
            [],
        )

        answers.append(
            {
                "answer": answer,
                "confidence": max(
                    0.0,
                    min(
                        1.0,
                        float(confidence),
                    ),
                ),
                "created_at": (
                    time.strftime(
                        "%Y-%m-%dT%H:%M:%SZ",
                        time.gmtime(),
                    )
                ),
                "metadata": dict(
                    metadata or {}
                ),
            }
        )

        generated[
            canonical
        ] = entry

        self._save(
            data
        )

    # ------------------------------------------------------------------
    # Unknown questions
    # ------------------------------------------------------------------

    def record_unknown(
        self,
        question: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> None:

        question = str(
            question or ""
        ).strip()

        if not question:
            return

        data = self._load()

        canonical = self.canonical(
            question
        )

        unknown = data[
            "unknown_questions"
        ]

        now = (
            time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(),
            )
        )

        existing = unknown.get(
            canonical
        )

        if not isinstance(
            existing,
            dict,
        ):
            unknown[
                canonical
            ] = {
                "canonical": canonical,
                "question": question,
                "status": "needs_resolution",
                "suggested_answer": "",
                "confidence": 0.0,
                "times_seen": 1,
                "first_seen": now,
                "last_seen": now,
                "variants": [
                    question
                ],
                "metadata": dict(
                    metadata or {}
                ),
            }
        else:
            existing[
                "times_seen"
            ] = int(
                existing.get(
                    "times_seen",
                    0,
                )
            ) + 1

            existing[
                "last_seen"
            ] = now

            variants = existing.setdefault(
                "variants",
                [],
            )

            if question not in variants:
                variants.append(
                    question
                )

            if metadata:
                existing.setdefault(
                    "metadata",
                    {},
                ).update(
                    metadata
                )

        self._save(
            data
        )

        print(
            "[knowledge] unknown question recorded: "
            f"{canonical}"
        )

    # ------------------------------------------------------------------
    # Compatibility helpers
    # ------------------------------------------------------------------

    def answer_exists(
        self,
        question: str,
    ) -> bool:
        return (
            self.get_answer(
                question
            )
            is not None
        )

    def clear_answer(
        self,
        question: str,
    ) -> None:

        data = self._load()

        canonical = self.canonical(
            question
        )

        data[
            "answers"
        ].pop(
            canonical,
            None,
        )

        self._save(
            data
        )