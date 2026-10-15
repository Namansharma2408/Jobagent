from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


CACHE_PATH = Path(
    "config/answer_cache.json"
)

# Versioned entries only: v1 (question-only key, no context) entries are
# never trusted. Bump when the key format or eligibility rules change.
CACHE_VERSION = 2

# Answers that must NEVER be cached: legal declarations, consent /
# attestations, non-compete, and demographic answers could change meaning
# across employers/applications, and reusing them without re-derivation
# risks false declarations. Sourcing answers ("how did you hear ...")
# are employer-dependent and also excluded.
_SENSITIVE_RE = re.compile(
    r"consent|attest|certif|declare|privacy polic|terms|non.?compete"
    r"|non.?solicit|arbitration|background.?check|conflict.?of.?interest"
    r"|veteran|disabilit|gender|race|ethnic|religion|pronoun"
    r"|how did you hear|referral source|application source"
    r"|where did you (hear|find)|sponsor|authoriz|clearance|criminal"
    # The profile has no middle name: a cached middle-name answer can
    # only be a full-name misfire or an LLM invention. Never cache it.
    r"|\bmiddle\b",
    re.IGNORECASE,
)


def is_sensitive(question: str) -> bool:
    """True when an answer must always be re-derived, never cached."""
    return bool(_SENSITIVE_RE.search(question or ""))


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
    # Lookup (context-scoped, versioned)
    # ========================================================

    def get(
        self,
        question: str,
        *,
        kind: str = "",
        options: tuple = (),
        employer: str = "",
    ) -> dict | None:
        """Return a cached entry only when version, kind, options, and
        employer context all match. Sensitive questions never hit."""
        if is_sensitive(question):
            return None
        key = self._key(question, kind=kind, options=options,
                        employer=employer)
        entry = self.data.get(key)
        if not isinstance(entry, dict):
            return None
        if entry.get("v") != CACHE_VERSION:
            return None
        if entry.get("sensitive"):
            return None
        return entry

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
        kind: str = "",
        options: tuple = (),
        employer: str = "",
    ) -> bool:
        """Store a verified answer. Returns False (no store) for
        sensitive questions or low confidence — never raise."""
        try:
            if is_sensitive(question):
                return False
            if confidence is None or float(confidence) < 0.9:
                return False
            key = self._key(question, kind=kind, options=options,
                            employer=employer)
            self.data[key] = {
                "v": CACHE_VERSION,
                "question": question,
                "canonical": canonical,
                "answer": answer,
                "confidence": confidence,
                "provider": provider,
                "kind": kind,
                "employer": employer,
            }
            self._save()
            return True
        except Exception:
            return False

    def invalidate(self) -> None:
        """Drop all entries (profile change, policy update, testing)."""
        self.data = {}
        try:
            self._save()
        except Exception:
            pass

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
        *,
        kind: str = "",
        options: tuple = (),
        employer: str = "",
    ) -> str:
        """Context-scoped key: normalized question + control kind +
        sorted option labels + employer. Meaning-dependent answers
        never collide across contexts."""
        normalized = cls._normalize(question)
        try:
            opts = "|".join(sorted(
                str(o).strip().lower() for o in (options or ())))
        except Exception:
            opts = ""
        blob = "\x00".join([
            normalized,
            str(kind or "").strip().lower(),
            opts,
            str(employer or "").strip().lower(),
        ])
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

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