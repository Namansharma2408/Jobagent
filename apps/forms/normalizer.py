from __future__ import annotations

import re
import unicodedata
from typing import Iterable


def clean_text(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ")).strip()


def normalize(value: object) -> str:
    text = clean_text(value).lower()
    text = re.sub(r"\s*\*\s*$", "", text)
    text = re.sub(r"\b(required|optional)\b", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" .:")


def legacy_canonicalize(value: object) -> str:
    """Pre-2026-11 canonical form: drops every non-ASCII character.

    Kept only so keys stored with it (knowledge.json) still match."""
    text = normalize(value)
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return re.sub(r"_+", "_", text).strip("_")[:240]


def canonicalize(value: object) -> str:
    """Stable snake_case key for a question.

    Accented Latin letters are folded (inglés -> ingles) instead of being
    dropped (the old form produced "ingl_s"), and scripts without Latin
    letters (邮箱地址, メールアドレス) keep their characters instead of
    collapsing to an empty key that collided across every such question.
    ASCII input produces exactly the same key as before.
    """
    text = normalize(value)
    folded = "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    )
    key = re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", folded)).strip("_")
    if not key:
        key = re.sub(r"_+", "_", re.sub(r"[\W_]+", "_", text)).strip("_")
    return key[:240]


def matches_alias(text: str, aliases: Iterable[str]) -> bool:
    normalized = normalize(text)
    for alias in aliases:
        candidate = normalize(alias)
        if normalized == candidate:
            return True
        if re.search(rf"(?<![a-z0-9]){re.escape(candidate)}(?![a-z0-9])", normalized):
            return True
    return False
