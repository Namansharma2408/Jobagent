from __future__ import annotations

import re
from typing import Iterable


def clean_text(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "").replace("\xa0", " ")).strip()


def normalize(value: object) -> str:
    text = clean_text(value).lower()
    text = re.sub(r"\s*\*\s*$", "", text)
    text = re.sub(r"\b(required|optional)\b", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" .:")


def canonicalize(value: object) -> str:
    text = normalize(value)
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return re.sub(r"_+", "_", text).strip("_")[:240]


def matches_alias(text: str, aliases: Iterable[str]) -> bool:
    normalized = normalize(text)
    for alias in aliases:
        candidate = normalize(alias)
        if normalized == candidate:
            return True
        if re.search(rf"(?<![a-z0-9]){re.escape(candidate)}(?![a-z0-9])", normalized):
            return True
    return False
