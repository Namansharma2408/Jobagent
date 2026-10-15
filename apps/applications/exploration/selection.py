"""Diverse job selection for exploration (no duplicate jobs created)."""

from __future__ import annotations


def select_diverse(jobs: list, *, limit: int = 10) -> list:
    """Round-robin across companies, then fill by score order."""
    seen: set[str] = set()
    picked: list = []
    ordered = sorted(jobs, key=lambda j: (-(j.score or 0), j.company or "", str(j.pk)))
    for job in ordered:
        key = (job.company or "").strip().lower()
        if key in seen:
            continue
        seen.add(key)
        picked.append(job)
        if len(picked) >= limit:
            return picked
    for job in ordered:
        if job.pk not in {j.pk for j in picked}:
            picked.append(job)
            if len(picked) >= limit:
                break
    return picked
