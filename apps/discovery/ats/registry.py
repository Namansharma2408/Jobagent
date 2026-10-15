"""Backwards-compatible import path: the registry lives in base."""

from apps.discovery.ats.base import (
    ATSProviderRegistry,
    get_ats_registry,
    register_ats_provider,
)

__all__ = ["ATSProviderRegistry", "get_ats_registry", "register_ats_provider"]
