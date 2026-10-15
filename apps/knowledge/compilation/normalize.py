from __future__ import annotations

import re
import unicodedata

_ABBREVIATIONS = [
    (r"\byrs?\b", "years"),
    (r"\bexp\b", "experience"),
    (r"\bpm\b", "per month"),
    (r"\bp\.?m\.?\b", "per month"),
    (r"\bhrs?\b", "hours"),
    (r"\bctc\b", "ctc"),
]

_PUNCT_RE = re.compile(r"[^a-z0-9\s]")
_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "")
    t = t.replace("’", "'").replace("‘", "'").replace("`", "'")
    t = t.lower()
    t = _PUNCT_RE.sub(" ", t)
    for pat, rep in _ABBREVIATIONS:
        t = re.sub(pat, rep, t)
    t = _WS_RE.sub(" ", t).strip()
    return t
