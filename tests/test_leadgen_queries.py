"""Search plan generation: narrow queries, dialects and global coverage."""

from __future__ import annotations


from apps.leadgen.geo import countries_by_region, region_for_country
from apps.leadgen.models import PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C
from apps.leadgen.queries import (
    TITLE_FAMILIES,
    build_filters,
    plan_queries,
    render_query,
    sanitize_query_text,
)


def test_every_persona_has_narrow_title_families():
    for persona in (PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C):
        families = TITLE_FAMILIES[persona]
        assert len(families) >= 2
        for family in families:
            # A family is a small group of synonyms, never one huge query.
            assert 1 <= len(family) <= 6


def test_linkedin_dialect_renders_a_boolean_group():
    entry = plan_queries(
        personas=[PERSONA_TIER_A],
        countries=["Germany"],
        dialect="linkedin",
    )[0]
    text = render_query(entry)
    assert text.startswith("(")
    assert " OR " in text
    assert '"' in text


def test_queries_do_not_merge_every_title_into_one_expression():
    entries = plan_queries(
        personas=[PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C],
        countries=["Germany"],
        dialect="linkedin",
    )
    assert len(entries) > 3
    for entry in entries:
        assert len(entry.title_group) <= 6


def test_native_filters_are_used_instead_of_boolean_text():
    entry = plan_queries(
        personas=[PERSONA_TIER_A],
        countries=["India"],
        industries=["Software & SaaS"],
        size_bands=["50-200"],
        dimensions=("persona", "country", "title_group", "industry", "size_band"),
        dialect="linkedin",
    )[0]
    filters = build_filters(entry)
    assert filters["location"] == "India"
    assert filters["industry"] == "Software & SaaS"
    assert filters["company_size"] == "50-200"
    assert filters["current_title"]
    # Seniority is a native filter too.
    assert "manager" in filters["seniority"]
    # The geography must not be encoded in the Boolean text.
    assert "India" not in render_query(entry)


def test_plain_dialect_drops_unsupported_native_filters():
    entry = plan_queries(
        personas=[PERSONA_TIER_A],
        countries=["India"],
        industries=["Software & SaaS"],
        dialect="plain",
    )[0]
    filters = build_filters(entry)
    assert "location" not in filters
    assert "industry" not in filters


def test_the_matrix_covers_every_region():
    all_countries = [
        country
        for countries in countries_by_region().values()
        for country in countries
    ]
    region_of = {country: region_for_country(country) for country in all_countries}
    entries = plan_queries(
        personas=[PERSONA_TIER_A],
        countries=all_countries,
        region_of=region_of,
        dialect="linkedin",
    )
    regions = {entry.region for entry in entries}
    assert len(regions) >= 5


def test_plan_is_bounded_by_the_limit():
    entries = plan_queries(
        personas=[PERSONA_TIER_A, PERSONA_TIER_B],
        countries=["Germany", "France", "India"],
        dialect="linkedin",
        max_queries=5,
    )
    assert len(entries) == 5


def test_industry_and_size_can_be_crossed():
    entries = plan_queries(
        personas=[PERSONA_TIER_A],
        countries=["Germany"],
        industries=["Software & SaaS", "Cybersecurity"],
        size_bands=["50-200", "201-500"],
        dimensions=("persona", "country", "title_group", "industry", "size_band"),
        dialect="linkedin",
    )
    combinations = {(entry.industry, entry.size_band) for entry in entries}
    assert len(combinations) == 4


def test_query_fingerprint_is_stable():
    first = plan_queries(personas=[PERSONA_TIER_A], countries=["Germany"])[0]
    second = plan_queries(personas=[PERSONA_TIER_A], countries=["Germany"])[0]
    assert first.fingerprint == second.fingerprint


def test_sanitize_query_text():
    assert sanitize_query_text("  (a   OR   b)  ") == "(a OR b)"


def test_region_lookup_uses_the_country_metadata():
    assert region_for_country("Japan") == "Asia-Pacific"
    assert region_for_country("Brazil") == "Latin America"


# ---------------------------------------------------------------------------
# The web dialect: worldwide coverage
# ---------------------------------------------------------------------------


def test_the_web_query_carries_the_local_wording_of_the_titles():
    from apps.leadgen.queries import QueryPlanEntry, render_web_query

    entry = QueryPlanEntry(
        persona="tier_a_direct_technical_hiring",
        title_group=("engineering manager",),
        country="Germany",
        dialect="web",
    )
    entry.filters = {"language": "de"}
    text = render_web_query(entry)
    assert text.startswith("site:linkedin.com/in/")
    assert '"engineering manager"' in text
    # the German wording of the role is part of the query
    assert "Entwicklungsleiter" in text


def test_the_web_query_carries_the_industry():
    from apps.leadgen.queries import QueryPlanEntry, render_web_query

    entry = QueryPlanEntry(
        persona="tier_a_direct_technical_hiring",
        title_group=("cto",),
        country="India",
        industry="Cybersecurity",
        dialect="web",
    )
    entry.filters = {}
    text = render_web_query(entry)
    assert "cybersecurity" in text
    assert "India" in text


def test_an_english_country_keeps_its_english_wording():
    from apps.leadgen.queries import QueryPlanEntry, render_web_query

    entry = QueryPlanEntry(
        persona="tier_a_direct_technical_hiring",
        title_group=("engineering manager",),
        country="United States",
        dialect="web",
    )
    entry.filters = {}
    text = render_web_query(entry)
    assert '"engineering manager"' in text
    assert "Entwicklungsleiter" not in text


def test_every_configured_persona_has_title_families():
    from apps.leadgen.queries import TITLE_FAMILIES
    from apps.leadgen.models import (
        PERSONA_TIER_A,
        PERSONA_TIER_B,
        PERSONA_TIER_C,
    )

    for persona in (PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C):
        assert TITLE_FAMILIES.get(persona)
