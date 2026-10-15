"""Capability vocabulary + provider capability lookup.

Capabilities describe what a provider's normalized output can supply so
the engine knows what a source supports. No provider supports every
capability; the engine treats missing data as "keep", never "drop".
"""

from __future__ import annotations

CAPABILITY_NAMES = frozenset(
    {
        "keyword_search",
        "location_filter",
        "remote_filter",
        "employment_type_filter",
        "department_filter",
        "compensation",
        "published_at",
        "application_url",
    }
)


def provider_capabilities(provider_name: str) -> frozenset[str]:
    """Capabilities advertised by a registered provider (empty if unknown)."""
    from apps.discovery.ats.base import get_ats_registry

    try:
        provider = get_ats_registry().get((provider_name or "").strip().lower())
    except KeyError:
        return frozenset()
    return frozenset(getattr(provider, "capabilities", frozenset()))


def supports(provider_name: str, capability: str) -> bool:
    """Does ``provider_name`` advertise ``capability``?"""
    return capability in provider_capabilities(provider_name)
