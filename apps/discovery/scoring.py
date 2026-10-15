"""Deterministic scoring; no LLM required."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class JobScore:
    total: float
    meets_threshold: bool
    breakdown: dict[str, float] = field(default_factory=dict)


def score_job(job, *, keywords: tuple[str, ...] = (), threshold: float = 75.0) -> JobScore:
    breakdown: dict[str, float] = {}

    title = (job.title or "").lower()
    description = (job.description or "").lower()

    matched = sum(1 for kw in keywords if kw.lower() in title)
    breakdown["title_match"] = min(25.0, 25.0 * matched / max(len(keywords), 1)) if keywords else 25.0

    skill_hits = sum(1 for skill in (job.skills or []) if skill)
    breakdown["skills"] = min(25.0, 5.0 * skill_hits)

    breakdown["remote"] = 15.0 if job.remote else 0.0

    breakdown["salary"] = (
        15.0 if (job.salary_min is not None or job.salary_max is not None) else 0.0
    )

    breakdown["employment_type"] = 10.0 if job.employment_type else 0.0

    breakdown["description_quality"] = (
        10.0 if description and len(description) > 200 else 0.0
    )

    total = round(sum(breakdown.values()), 2)
    return JobScore(total=total, meets_threshold=total >= threshold, breakdown=breakdown)
