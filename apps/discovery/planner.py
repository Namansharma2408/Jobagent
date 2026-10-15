"""Explicit search planning: which provider gets which queries."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchQuery:
    provider: str
    keywords: tuple[str, ...]
    locations: tuple[str, ...] = ()
    remote_only: bool = False
    job_types: tuple[str, ...] = ()
    experience_levels: tuple[str, ...] = ()


def build_search_plan(config: dict) -> list[SearchQuery]:
    """Produce provider-specific queries from the runtime search config."""
    keywords = tuple(config.get("keywords") or ())
    locations = tuple(config.get("locations") or [config.get("location", "")] or [])
    locations = tuple(loc for loc in locations if loc)
    remote_only = bool(config.get("remote_only"))
    job_types = tuple(config.get("job_types") or ())
    experience_levels = tuple(config.get("experience_levels") or ())
    providers = config.get("providers") or ["linkedin"]

    return [
        SearchQuery(
            provider=provider,
            keywords=keywords,
            locations=locations,
            remote_only=remote_only,
            job_types=job_types,
            experience_levels=experience_levels,
        )
        for provider in providers
    ]
