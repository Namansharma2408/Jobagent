"""Global geography: resolution, ambiguity and the country matrix."""

from __future__ import annotations

import pytest

from apps.leadgen.geo import (
    ALL_REGIONS,
    REGION_APAC,
    REGION_EUROPE,
    country_names,
    countries_by_region,
    lookup_country,
    region_for_country,
    resolve_country,
    split_location,
)


REQUIRED_COUNTRIES = [
    "United States",
    "Canada",
    "Mexico",
    "United Kingdom",
    "Ireland",
    "Germany",
    "France",
    "Netherlands",
    "Switzerland",
    "Sweden",
    "Norway",
    "Denmark",
    "Finland",
    "Spain",
    "Portugal",
    "Italy",
    "Poland",
    "Czechia",
    "Austria",
    "Belgium",
    "Romania",
    "India",
    "Singapore",
    "Australia",
    "New Zealand",
    "Japan",
    "South Korea",
    "Indonesia",
    "Malaysia",
    "Thailand",
    "Philippines",
    "United Arab Emirates",
    "Saudi Arabia",
    "Israel",
    "Brazil",
    "Argentina",
    "Chile",
    "Colombia",
    "South Africa",
    "Kenya",
    "Nigeria",
    "Egypt",
]


@pytest.mark.parametrize("country", REQUIRED_COUNTRIES)
def test_required_countries_are_supported(country):
    assert lookup_country(country) is not None
    assert region_for_country(country) in ALL_REGIONS


def test_every_region_has_countries():
    matrix = countries_by_region()
    for region in ALL_REGIONS:
        assert matrix[region], f"no countries configured for {region}"


def test_country_aliases():
    assert lookup_country("UK").name == "United Kingdom"
    assert lookup_country("UAE").name == "United Arab Emirates"
    assert lookup_country("DE").name == "Germany"
    assert lookup_country("Holland").name == "Netherlands"


def test_case_and_accent_insensitive_resolution():
    assert resolve_country("germany")[0] == "Germany"
    assert resolve_country("México")[0] == "Mexico"
    assert resolve_country("  brazil  ")[0] == "Brazil"


def test_ambiguous_country_is_not_guessed():
    name, region, status = resolve_country("Georgia")
    assert status == "ambiguous"
    assert name is None


def test_unknown_country_is_reported():
    name, region, status = resolve_country("Atlantis")
    assert status == "unknown"
    assert name is None


def test_missing_country_is_reported():
    assert resolve_country("")[2] == "unknown"
    assert resolve_country(None)[2] == "unknown"


def test_country_inside_a_location_string():
    name, region, status = resolve_country("Berlin, Germany")
    assert name == "Germany"
    assert region == REGION_EUROPE


def test_split_location():
    city, country, region = split_location("Bangalore, India")
    assert city == "Bangalore"
    assert country == "India"
    assert region == REGION_APAC


def test_split_location_without_a_city():
    city, country, region = split_location("Germany")
    assert city is None
    assert country == "Germany"


def test_country_names_are_unique():
    names = country_names()
    assert len(names) == len(set(names))
