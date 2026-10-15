"""ATS registry tests: factory lookup without if/elif chains."""

from __future__ import annotations

import pytest

from apps.discovery.ats.base import ATSProvider, ATSProviderRegistry


class _Stub(ATSProvider):
    name = "stub"

    def discover_jobs(self, company, identifier):
        return []

    def normalize_posting(self, posting, *, company, identifier):
        return None


def test_builtin_providers_registered():
    from apps.discovery.ats import base as _  # noqa: F401
    import apps.discovery.ats.greenhouse  # noqa: F401
    import apps.discovery.ats.lever  # noqa: F401
    import apps.discovery.ats.ashby  # noqa: F401
    from apps.discovery.ats.base import get_ats_registry

    registry = get_ats_registry()
    assert set(registry.names) >= {"greenhouse", "lever", "ashby"}
    for name in ("greenhouse", "lever", "ashby"):
        provider = registry.get(name)
        assert isinstance(provider, ATSProvider)
        assert provider.name == name


def test_unknown_provider_raises_helpful_error():
    registry = ATSProviderRegistry()
    registry.register("stub", _Stub)
    with pytest.raises(KeyError, match="Available"):
        registry.get("workday")


def test_registration_is_data_not_branching():
    registry = ATSProviderRegistry()
    registry.register("stub", _Stub)
    registry.register("Workable", _Stub)
    assert registry.names == ["stub", "workable"]
    # Case-insensitive lookup; each get() builds a fresh instance.
    assert registry.get("STUB").name == "stub"
    assert registry.get("stub") is not registry.get("stub")


def test_get_alias_matches_spec():
    registry = ATSProviderRegistry()
    registry.register("stub", _Stub)
    assert isinstance(registry.provider("stub"), ATSProvider)


def test_future_provider_needs_no_worker_change():
    """Adding workday later = implement + register; worker untouched."""
    registry = ATSProviderRegistry()
    registry.register("stub", _Stub)

    class WorkdayStub(_Stub):
        name = "workday"

    registry.register("workday", WorkdayStub)
    assert registry.get("workday").name == "workday"
