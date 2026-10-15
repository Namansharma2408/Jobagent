"""SearchRequest: what the caller wants, provider-agnostic.

No provider is required to support every field. Fields the provider API
cannot filter server-side are applied post-hoc by the discovery engine
to normalized jobs (missing data is kept, never dropped — a provider
that does not expose employment type must not lose jobs because the
search mentioned one).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchRequest:
    """Role / geography / work-mode criteria for one discovery run."""

    query: str = ""
    locations: tuple[str, ...] = ()
    countries: tuple[str, ...] = ()
    remote: bool | None = None
    employment_types: tuple[str, ...] = ()
    departments: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    max_results: int | None = None

    def __post_init__(self) -> None:
        # Accept lists from CLI call sites; keep the frozen-hashable shape.
        object.__setattr__(self, "locations", tuple(self.locations or ()))
        object.__setattr__(self, "countries", tuple(self.countries or ()))
        object.__setattr__(
            self, "employment_types", tuple(self.employment_types or ())
        )
        object.__setattr__(self, "departments", tuple(self.departments or ()))
        object.__setattr__(self, "keywords", tuple(self.keywords or ()))

    @property
    def search_keywords(self) -> tuple[str, ...]:
        """Terms used for title/description matching + scoring."""
        terms = [self.query, *self.keywords]
        return tuple(t for t in terms if t)

    def requires_capability(self) -> set[str]:
        """Capabilities this search would ideally filter on."""
        needed: set[str] = set()
        if self.locations or self.countries:
            needed.add("location_filter")
        if self.remote:
            needed.add("remote_filter")
        if self.employment_types:
            needed.add("employment_type_filter")
        if self.departments:
            needed.add("department_filter")
        if self.query or self.keywords:
            needed.add("keyword_search")
        return needed


def matches_search(job: object, search: SearchRequest) -> bool:
    """Post-hoc predicate: does a normalized job satisfy the search?

    ``job`` is a :class:`NormalizedJob`. Missing fields never exclude —
    only positive mismatches do.
    """
    title = (getattr(job, "title", "") or "").lower()
    description = (getattr(job, "description", "") or "").lower()
    location = (getattr(job, "location", "") or "").lower()
    haystack = f"{title} {description}"

    for term in search.search_keywords:
        if term.lower() not in haystack:
            return False

    for wanted in search.locations:
        if wanted.lower() not in location:
            return False
    for wanted in search.countries:
        if wanted.lower() not in location:
            return False

    if search.remote is True and getattr(job, "remote", None) is False:
        return False
    if search.remote is False and getattr(job, "remote", None) is True:
        return False

    if search.employment_types:
        actual = (getattr(job, "employment_type", "") or "").lower()
        if actual and actual not in {t.lower() for t in search.employment_types}:
            return False

    if search.departments:
        dept = (
            getattr(job, "department", "") or getattr(job, "team", "") or ""
        ).lower()
        if dept and not any(d.lower() in dept for d in search.departments):
            return False

    return True
