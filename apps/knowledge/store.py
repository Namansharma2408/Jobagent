from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any
from apps.forms.normalizer import (
    canonicalize,
    legacy_canonicalize,
    matches_alias,
    normalize,
)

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
        self._cached_data: dict[str, Any] | None = None
        self._cached_mtime: float | None = None
        
        # In-memory indexes (built on load, invalidated on mtime change)
        self._index_built: bool = False
        self._index_canonical: dict[str, dict] = {}
        self._index_normalized: dict[str, list[str]] = defaultdict(list)
        self._index_alias: dict[str, list[str]] = defaultdict(list)
        self._index_category: dict[str, list[str]] = defaultdict(list)
        self._index_field_kind: dict[str, list[str]] = defaultdict(list)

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
            mtime = self.path.stat().st_mtime
            if (
                self._cached_data is not None
                and self._cached_mtime == mtime
            ):
                return self._cached_data
        except OSError:
            mtime = None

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

        self._cached_data = data
        try:
            self._cached_mtime = self.path.stat().st_mtime
        except OSError:
            self._cached_mtime = mtime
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

        # Validate the written data by reading it back
        try:
            validated = json.loads(temporary.read_text(encoding="utf-8"))
            if not isinstance(validated, dict):
                raise ValueError("Written data is not a valid JSON object")
            if "answers" not in validated:
                raise ValueError("Written data missing 'answers' key")
        except (json.JSONDecodeError, ValueError) as exc:
            # Clean up temp file and raise
            try:
                temporary.unlink(missing_ok=True)
            except Exception:
                pass
            raise RuntimeError(f"Atomic write validation failed: {exc}") from exc

        temporary.replace(
            self.path
        )

        self._cached_data = data
        try:
            self._cached_mtime = self.path.stat().st_mtime
        except OSError:
            self._cached_data = None
            self._cached_mtime = None
        
        # Invalidate indexes on data change
        self._index_built = False

    def _build_indexes(self, data: dict[str, Any]) -> None:
        """Build in-memory indexes for fast retrieval."""
        self._index_canonical.clear()
        self._index_normalized.clear()
        self._index_alias.clear()
        self._index_category.clear()
        self._index_field_kind.clear()
        
        answers = data.get("answers", {})
        for canonical, entry in answers.items():
            if not isinstance(entry, dict):
                continue
            
            # Canonical index
            self._index_canonical[canonical] = entry
            
            # Normalized question index
            question = entry.get("question", "") or canonical
            normalized = self._normalize(question)
            self._index_normalized[normalized].append(canonical)
            
            # Alias index
            aliases = entry.get("metadata", {}).get("aliases", [])
            if isinstance(aliases, list):
                for alias in aliases:
                    alias_norm = self._normalize(alias)
                    self._index_alias[alias_norm].append(canonical)
            
            # Category index
            category = entry.get("metadata", {}).get("category", "")
            if category:
                self._index_category[category].append(canonical)
            
            # Field kind index
            field_kind = entry.get("metadata", {}).get("kind", "")
            if field_kind:
                self._index_field_kind[field_kind].append(canonical)
        
        self._index_built = True

    def _ensure_indexes(self) -> dict[str, Any]:
        """Ensure indexes are built and return data."""
        data = self._load()
        if not self._index_built:
            self._build_indexes(data)
        return data

    # ------------------------------------------------------------------
    # Canonicalization
    # ------------------------------------------------------------------

    @staticmethod
    def canonical(question: str) -> str:
        return canonicalize(question)

    @staticmethod
    def _normalize(value: str) -> str:
        return normalize(value)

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

    # ------------------------------------------------------------------
    # Question-aware retrieval API (Phase 9)
    # ------------------------------------------------------------------

    def retrieve(
        self,
        question: str,
        category: str = "",
        field_kind: str = "",
        options: list[str] | None = None,
        context: str = "",
        top_k: int = 8,
    ) -> list[dict[str, Any]]:
        """
        Retrieve relevant trusted knowledge candidates.

        Priority:
            1. Exact canonical question
            2. Exact normalized question
            3. Explicit alias match
            4. Category match
            5. Field-kind match
            6. Option overlap

        Scores are retrieval scores, not confidence in the answer itself.
        """

        import time as _time

        start = _time.monotonic()

        data = self._ensure_indexes()
        answers = data.get("answers", {})

        if not isinstance(answers, dict) or not answers:
            return []

        question = str(question or "").strip()
        if not question:
            return []

        canonical_q = self.canonical(question)
        normalized_q = self._normalize(question)

        options_lower = {
            self._normalize(str(option))
            for option in (options or [])
            if str(option).strip()
        }

        candidates: dict[str, dict[str, Any]] = {}

        def add_candidate(
            canonical_key: str,
            entry: dict[str, Any],
            score: float,
            reason: str,
        ) -> None:
            answer = self._extract_answer(entry)

            if not answer:
                return

            existing = candidates.get(canonical_key)

            if existing is None:
                candidates[canonical_key] = {
                    "score": score,
                    "reasons": [reason],
                    "entry": entry,
                    "answer": answer,
                }
                return

            if score > existing["score"]:
                existing["score"] = score

            if reason not in existing["reasons"]:
                existing["reasons"].append(reason)

        # --------------------------------------------------------------
        # A. Exact canonical match
        # --------------------------------------------------------------

        entry = self._index_canonical.get(canonical_q)
        if entry is None:
            # Keys written before canonicalize() kept non-ASCII letters.
            entry = self._index_canonical.get(legacy_canonicalize(question))

        if isinstance(entry, dict):
            add_candidate(
                canonical_q,
                entry,
                100,
                "exact_canonical_match",
            )

        # --------------------------------------------------------------
        # B. Exact normalized question
        # --------------------------------------------------------------

        for canon in self._index_normalized.get(normalized_q, []):
            entry = answers.get(canon)

            if isinstance(entry, dict):
                add_candidate(
                    canon,
                    entry,
                    90,
                    "normalized_exact_match",
                )

        # --------------------------------------------------------------
        # C. Explicit alias match
        # --------------------------------------------------------------

        for alias_norm, canonicals in self._index_alias.items():
            if not alias_norm:
                continue

            alias_matches = (
                alias_norm == normalized_q
                or matches_alias(normalized_q, [alias_norm])
            )

            if not alias_matches:
                continue

            for canon in canonicals:
                entry = answers.get(canon)

                if isinstance(entry, dict):
                    add_candidate(
                        canon,
                        entry,
                        80,
                        "alias_match",
                    )

        # --------------------------------------------------------------
        # D. Category match
        # --------------------------------------------------------------

        if category:
            for canon in self._index_category.get(category, []):
                entry = answers.get(canon)

                if isinstance(entry, dict):
                    add_candidate(
                        canon,
                        entry,
                        60,
                        "category_match",
                    )

        # --------------------------------------------------------------
        # E. Field-kind match
        # --------------------------------------------------------------

        if field_kind:
            for canon in self._index_field_kind.get(field_kind, []):
                entry = answers.get(canon)

                if isinstance(entry, dict):
                    add_candidate(
                        canon,
                        entry,
                        40,
                        "field_kind_match",
                    )

        # --------------------------------------------------------------
        # F. Option overlap — Phase 4 item 28.
        #
        # Generic options (yes/no/...) overlap across UNRELATED
        # questions ("Do you have a driver's license? [Yes/No]" matched
        # an unrelated Yes/No entry). Ignore generic options and
        # require at least one SPECIFIC overlapping option. Capped
        # below alias_match (80) so lexical evidence always wins.
        # --------------------------------------------------------------

        _GENERIC_OPTIONS = {
            "yes", "no", "y", "n", "true", "false",
            "agree", "disagree", "maybe", "na", "n/a", "none",
            "other", "select", "please select", "choose",
        }

        if options_lower:
            specific_options = {
                opt
                for opt in options_lower
                if opt not in _GENERIC_OPTIONS and len(opt) >= 3
            }
            if specific_options:
                for canon, entry in answers.items():
                    if canon in candidates:
                        continue

                    if not isinstance(entry, dict):
                        continue

                    metadata = entry.get("metadata", {})

                    if not isinstance(metadata, dict):
                        continue

                    entry_options = metadata.get("options", [])

                    if not isinstance(entry_options, list):
                        continue

                    entry_options_lower = {
                        self._normalize(str(option))
                        for option in entry_options
                        if str(option).strip()
                    }
                    entry_specific = {
                        opt
                        for opt in entry_options_lower
                        if opt not in _GENERIC_OPTIONS and len(opt) >= 3
                    }

                    overlap = len(
                        entry_specific & specific_options
                    )

                    if overlap > 0:
                        add_candidate(
                            canon,
                            entry,
                            min(30 + min(overlap, 4) * 10, 70),
                            f"option_overlap:{overlap}",
                        )

        # --------------------------------------------------------------
        # Sort and return
        # --------------------------------------------------------------

        # Phase 4: tie-break by stored confidence (not alphabetical),
        # so a stale duplicate never beats a trusted entry at the
        # same score.
        def _tiebreak(item: tuple[str, dict]) -> tuple:
            canon, info = item
            try:
                conf = float((info.get("entry") or {}).get("confidence", 0.0))
            except (TypeError, ValueError):
                conf = 0.0
            return (-info["score"], -conf, canon)

        sorted_candidates = sorted(
            candidates.items(),
            key=_tiebreak,
        )[:max(1, top_k)]

        results: list[dict[str, Any]] = []

        for canon, info in sorted_candidates:
            entry = info["entry"]

            metadata = entry.get("metadata", {})

            if not isinstance(metadata, dict):
                metadata = {}

            results.append(
                {
                    "canonical": canon,
                    "question": entry.get(
                        "question",
                        "",
                    ),
                    "answer": info["answer"],
                    "source": entry.get(
                        "source",
                        "unknown",
                    ),
                    "confidence": entry.get(
                        "confidence",
                        1.0,
                    ),
                    "category": metadata.get(
                        "category",
                        "",
                    ),
                    "field_kind": metadata.get(
                        "kind",
                        "",
                    ),
                    "score": info["score"],
                    "retrieval_reason": ", ".join(
                        info["reasons"]
                    ),
                }
            )

        int(
            (_time.monotonic() - start) * 1000
        )

        return results
        
    # ------------------------------------------------------------------
    # Index management
    # ------------------------------------------------------------------
    
    def invalidate_indexes(self) -> None:
        """Force index rebuild on next access."""
        self._index_built = False