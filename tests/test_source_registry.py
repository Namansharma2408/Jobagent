"""Source-registry tests: CRUD, enable/disable, selection, health schema."""

from __future__ import annotations

import pytest

from apps.discovery.models import JobSource
from apps.discovery.sources.registry import (
    create_source,
    disable_source,
    enable_source,
    list_sources,
    select_sources,
    update_source,
)
from apps.discovery.sources.search import SearchRequest


def _source(name="Acme", provider="greenhouse", identifier="acme", **over):
    params = dict(
        name=name,
        source_type="ats_company",
        provider=provider,
        identifier=identifier,
        discovery_method="public_json",
    )
    params.update(over)
    return create_source(**params)


@pytest.mark.django_db
def test_create_and_retrieve_source():
    source = _source()
    assert source.pk is not None
    fetched = JobSource.objects.get(pk=source.pk)
    assert fetched.provider == "greenhouse"
    assert fetched.health_status == "healthy"
    assert fetched.enabled is True
    assert fetched.consecutive_failures == 0


@pytest.mark.django_db
def test_provider_is_normalized_lowercase():
    source = _source(provider="Lever", identifier="Acme-Site")
    assert source.provider == "lever"


@pytest.mark.django_db
def test_duplicate_provider_identifier_rejected():
    _source(provider="greenhouse", identifier="acme")
    with pytest.raises(Exception):
        _source(name="Acme Clone", provider="greenhouse", identifier="acme")


@pytest.mark.django_db
def test_enable_disable_roundtrip():
    source = _source()
    disable_source(source.pk)
    source.refresh_from_db()
    assert source.enabled is False
    assert source.health_status == "disabled"
    enable_source(source.pk)
    source.refresh_from_db()
    assert source.enabled is True
    assert source.health_status == "healthy"


@pytest.mark.django_db
def test_disabled_sources_never_selected():
    _source(name="Off", identifier="off", enabled=False)
    result = select_sources(SearchRequest(query="engineer"))
    assert [s.name for s in result.sources] == []


@pytest.mark.django_db
def test_unknown_provider_skipped_with_reason():
    _source(name="Future", provider="workday", identifier="future")
    result = select_sources(SearchRequest(query="engineer"))
    assert result.sources == []
    assert len(result.skipped) == 1
    assert "unknown provider" in result.skipped[0][1]


@pytest.mark.django_db
def test_country_filtering_and_global_sources():
    _source(name="US Only", identifier="us", countries=["United States"])
    _source(name="Global", identifier="glob", countries=[])
    result = select_sources(SearchRequest(countries=["Germany"]))
    assert [s.name for s in result.sources] == ["Global"]
    assert any("country mismatch" in reason for _, reason in result.skipped)

    result = select_sources(SearchRequest(countries=["United States"]))
    assert {s.name for s in result.sources} == {"US Only", "Global"}


@pytest.mark.django_db
def test_priority_orders_selection():
    _source(name="Slow", identifier="slow", priority=200)
    _source(name="Fast", identifier="fast", priority=10)
    result = select_sources(SearchRequest())
    assert [s.name for s in result.sources] == ["Fast", "Slow"]


@pytest.mark.django_db
def test_provider_filter_and_global_source_type():
    _source(name="Board", provider="lever", identifier="board")
    _source(name="Feed", provider="ashby", identifier="",
            source_type="job_board", discovery_method="public_api")
    result = select_sources(SearchRequest(), provider="ashby")
    assert [s.name for s in result.sources] == ["Feed"]


@pytest.mark.django_db
def test_update_source_fields():
    source = _source()
    update_source(source.pk, priority=5, region="Europe")
    source.refresh_from_db()
    assert source.priority == 5
    assert source.region == "Europe"


@pytest.mark.django_db
def test_list_sources_orders_by_priority_then_name():
    _source(name="B", identifier="b", priority=100)
    _source(name="A", identifier="a", priority=100)
    rows = list_sources()
    assert [r.name for r in rows] == ["A", "B"]


def test_search_request_capability_hints():
    search = SearchRequest(query="engineer", countries=["Germany"], remote=True)
    needed = search.requires_capability()
    assert {"keyword_search", "location_filter", "remote_filter"} <= needed
    assert SearchRequest().requires_capability() == set()
