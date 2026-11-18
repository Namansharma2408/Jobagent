"""Typed, validated search filters for Indeed discovery.

Only filters that are verified to be applied at the Indeed search-URL level
are included here. Locally evaluated criteria (experience, skills, work
authorization, posting freshness) live in the eligibility/scoring layer and
must not be claimed as website-level filters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class IndeedSearchFilters:
    keywords: str = ""
    location: str = ""
    remote_only: bool = False
    max_pages: int = 1

    def __post_init__(self) -> None:
        if not (self.keywords or "").strip() and not (self.location or "").strip():
            raise ValueError("IndeedSearchFilters requires keywords or location")
        if self.max_pages < 1 or self.max_pages > 10:
            raise ValueError("max_pages must be between 1 and 10")
        if self.remote_only not in (True, False):
            raise ValueError("remote_only must be a bool")

    def to_search_url_params(self) -> dict[str, str]:
        params = {"q": self.keywords.strip(), "l": self.location.strip()}
        return params

    @classmethod
    def from_iterable(cls, keywords: Iterable[str], location: str, **kwargs) -> "IndeedSearchFilters":
        return cls(keywords=", ".join(k.strip() for k in keywords if k.strip()), location=location, **kwargs)
