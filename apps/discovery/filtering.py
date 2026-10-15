"""Hard filters evaluated before scoring/persistence of READY state."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class FilterResult:
    accepted: bool
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FilterConfig:
    remote_only: bool = False
    excluded_titles: tuple[str, ...] = ()
    required_employment_types: tuple[str, ...] = ()
    excluded_companies: tuple[str, ...] = ()


def evaluate_filters(job, config: FilterConfig) -> FilterResult:
    reasons: list[str] = []

    if config.remote_only and job.remote is False:
        reasons.append("not_remote")

    title = (job.title or "").lower()
    for token in config.excluded_titles:
        if token.lower() in title:
            reasons.append(f"excluded_title:{token}")

    if config.required_employment_types:
        wanted = {t.lower() for t in config.required_employment_types}
        actual = (job.employment_type or "").lower()
        if actual and actual not in wanted:
            reasons.append("employment_type_mismatch")

    if config.excluded_companies:
        company = (job.company or "").lower()
        for blocked in config.excluded_companies:
            if blocked.lower() in company:
                reasons.append(f"excluded_company:{blocked}")

    return FilterResult(accepted=not reasons, reasons=reasons)
