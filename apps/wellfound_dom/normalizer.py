"""Normalization, scoring and eligibility helpers for Wellfound DOM listings."""

from __future__ import annotations

import re

from apps.wellfound_dom.dom_parser import RawListing

_SALARY_RE = re.compile(r"\$\s*(\d+(?:[.,]\d+)?)\s*([kK]?)")

_SKILL_KEYWORDS = (
    "python", "typescript", "javascript", "react", "node", "next.js", "django",
    "fastapi", "postgres", "sql", "aws", "docker", "kubernetes", "graphql",
    "java", "go", "rust", "flutter", "react native", "php", "ruby", "rails",
    "machine learning", "ai", "llm", "data pipeline", "tensorflow", "pytorch",
)

_EMPLOYMENT_PATTERNS = (
    ("internship", "internship"),
    ("contract", "contract"),
    ("part-time", "part-time"),
    ("full-time", "full-time"),
    ("full time", "full-time"),
    ("founder", "founder"),
    ("co-founder", "co-founder"),
)


def clean_text(text: str, limit: int = 20000) -> str:
    return re.sub(r"\s+", " ", text or "").strip()[:limit]


def parse_salary(salary_text: str) -> float | None:
    """Return a rough annualized USD number or None when unparseable."""
    if not salary_text:
        return None
    numbers: list[float] = []
    for amount, suffix in _SALARY_RE.findall(salary_text):
        try:
            value = float(amount.replace(",", ""))
        except ValueError:
            continue
        if suffix.lower() == "k":
            value *= 1000
        numbers.append(value)
    if not numbers:
        return None
    # A "$40k – $60k" range averages; a lone "$60k" is taken as-is.
    return sum(numbers) / len(numbers)


def detect_employment_type(text: str) -> str:
    lowered = (text or "").lower()
    for needle, label in _EMPLOYMENT_PATTERNS:
        if needle in lowered:
            return label
    return "full-time" if "full" in lowered else ""


def detect_workplace(text: str) -> str:
    lowered = (text or "").lower()
    if "remote" in lowered:
        return "remote"
    if "hybrid" in lowered:
        return "hybrid"
    if "onsite" in lowered or "on-site" in lowered:
        return "onsite"
    return ""


def extract_skills(text: str) -> list[str]:
    lowered = (text or "").lower()
    return [skill for skill in _SKILL_KEYWORDS if skill in lowered]


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]+", (text or "").lower()))


def score_listing(listing: RawListing | dict, keywords: list[str] | None = None, description: str = "") -> float:
    """Keyword-overlap score in [0, 100]. Deterministic, no network."""
    if isinstance(listing, dict):
        title = str(listing.get("title", ""))
        snippet = str(listing.get("description_snippet", ""))
        company = str(listing.get("company", ""))
    else:
        title, snippet, company = listing.title, listing.description_snippet, listing.company
    haystack = _tokens(f"{title} {snippet} {company} {description}")
    keys = [k.lower() for k in (keywords or []) if k]
    if not keys:
        # No keywords: base score on content richness.
        return 50.0 if len(f"{title}{snippet}{description}") > 100 else 20.0
    hits = sum(1 for key in keys if key in haystack or any(tok in key or key in tok for tok in haystack if len(tok) > 3))
    partial = sum(
        1 for key in keys
        for tok in _tokens(key)
        if len(tok) > 3 and tok in haystack
    )
    score = 100.0 * (hits + 0.25 * min(partial, len(keys))) / max(len(keys), 1)
    return round(min(100.0, score), 2)


def normalize_listing(raw: RawListing | dict, keywords: list[str] | None = None, description: str = "") -> dict:
    if isinstance(raw, dict):
        base = dict(raw)
        title = str(base.get("title", ""))
        snippet = str(base.get("description_snippet", ""))
    else:
        base = {
            "job_id": raw.job_id,
            "title": raw.title,
            "company": raw.company,
            "url": raw.url,
            "location": raw.location,
            "salary_text": raw.salary_text,
            "description_snippet": raw.description_snippet,
        }
        title, snippet = raw.title, raw.description_snippet
    text = f"{title} {snippet} {description}"
    base["parsed_salary"] = parse_salary(str(base.get("salary_text", "")))
    base["employment_type"] = detect_employment_type(text)
    base["workplace"] = detect_workplace(f"{base.get('location', '')} {text}")
    base["skills"] = extract_skills(text)
    base["description"] = description or snippet
    base["score"] = score_listing(raw, keywords=keywords, description=description)
    return base


def is_eligible(
    listing: dict,
    min_score: float = 0.0,
    allow_partial_description: bool = True,
    min_description_chars: int = 200,
) -> tuple[bool, str]:
    """Return (eligible, reason). Partial descriptions allowed by default."""
    score = float(listing.get("score", 0.0) or 0.0)
    if score < float(min_score or 0.0):
        return False, f"score {score} below minimum {min_score}"
    desc_len = len(str(listing.get("description", "") or ""))
    if desc_len < min_description_chars and not allow_partial_description:
        return False, f"description too short ({desc_len} chars)"
    if not str(listing.get("title", "") or "").strip():
        return False, "missing title"
    return True, "eligible"
