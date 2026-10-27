"""Result-card parsing: names, headlines, URLs, locations and duplicates."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.outreach.discovery.parser import (
    canonical_profile_url,
    extract_company,
    parse_search_results_html,
    profile_identifier,
)


FIXTURE = Path(__file__).parent / "fixtures" / "linkedin_people_search" / "results.html"


@pytest.fixture(scope="module")
def fixture_html() -> str:
    return FIXTURE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def parsed(fixture_html):
    return parse_search_results_html(
        fixture_html, query="Technical Recruiter", source="linkedin_html"
    )


# ---------------------------------------------------------------------------
# URL canonicalization
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("https://www.linkedin.com/in/ada-lovelace", "https://www.linkedin.com/in/ada-lovelace/"),
        (
            "https://www.linkedin.com/in/ada-lovelace/?trk=public_profile",
            "https://www.linkedin.com/in/ada-lovelace/",
        ),
        ("https://linkedin.com/in/ada-lovelace/", "https://www.linkedin.com/in/ada-lovelace/"),
        ("/in/ada-lovelace", "https://www.linkedin.com/in/ada-lovelace/"),
        ("https://www.linkedin.com/in/ada-lovelace/details/", "https://www.linkedin.com/in/ada-lovelace/"),
    ],
)
def test_canonical_profile_url_normalizes(raw, expected):
    assert canonical_profile_url(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "https://www.linkedin.com/company/northwind/",
        "https://www.linkedin.com/jobs/search/?keywords=recruiter",
        "https://www.linkedin.com/feed/",
        "https://example.com/in/ada-lovelace",
        "https://www.linkedin.com/in/",
        "javascript:void(0)",
    ],
)
def test_canonical_profile_url_rejects_non_profiles(raw):
    assert canonical_profile_url(raw) == ""


def test_profile_identifier():
    assert profile_identifier("https://www.linkedin.com/in/ada-lovelace/") == "ada-lovelace"
    assert profile_identifier("https://example.com/x") == ""


# ---------------------------------------------------------------------------
# Card parsing
# ---------------------------------------------------------------------------


def test_each_profile_url_belongs_to_its_own_card(parsed):
    urls = [record.profile_url for record in parsed.records if record.profile_url]
    assert urls == [
        "https://www.linkedin.com/in/ada-lovelace-1a2b3c/",
        "https://www.linkedin.com/in/alan-turing-9z8y7x/",
    ]


def test_name_comes_from_the_name_anchor_not_the_card(parsed):
    first = parsed.records[0]
    assert first.name == "Ada Lovelace"
    # The card text of the first result contains the mutual connection and
    # the follower count; neither may leak into the record.
    assert "mutual connection" not in first.name
    assert "followers" not in first.name
    assert "Technical Recruiter" not in first.name


def test_mutual_connection_is_not_the_name_of_the_result(fixture_html):
    html = fixture_html.replace("Grace Hopper is a mutual connection", "")
    result = parse_search_results_html(html, query="q")
    assert all(record.name != "Grace Hopper" for record in result.records)


def test_headline_and_location_are_read(parsed):
    first, second = parsed.records[0], parsed.records[1]
    assert first.headline.startswith("Technical Recruiter @Northwind Software")
    assert first.location == "Berlin, Germany"
    assert second.headline == "Head of Talent Acquisition"
    assert second.location == "London, United Kingdom"


def test_company_is_extracted_only_when_the_card_states_it(parsed):
    assert parsed.records[0].company == "Northwind Software"
    # "Past: Recruiter at Wayfair" is a *past* employer: it must not be
    # used as the current company.
    assert parsed.records[1].company == ""


def test_duplicate_profile_links_are_reported_once(parsed):
    urls = [record.profile_url for record in parsed.records]
    assert len(urls) == len(set(urls))
    assert parsed.diagnostics.duplicates == 1


def test_navigation_links_are_ignored(parsed):
    urls = [record.profile_url for record in parsed.records]
    assert not any("company/" in url for url in urls)
    assert not any("/jobs/" in url for url in urls)


def test_anonymous_card_is_kept_as_an_incomplete_record(parsed):
    anonymous = [record for record in parsed.records if not record.profile_url]
    assert len(anonymous) == 1
    assert anonymous[0].review_status == "needs_review"
    assert "profile_url_missing" in anonymous[0].notes
    assert anonymous[0].headline.startswith("Lead Technical Recruiter")


def test_diagnostics_count_the_cards(parsed):
    assert parsed.diagnostics.cards == 5
    assert parsed.diagnostics.profile_links == 3


def test_missing_headline_is_marked_incomplete():
    html = """
    <div role="listitem">
      <a href="https://www.linkedin.com/in/only-name/">
        <div><p><a href="https://www.linkedin.com/in/only-name/">Only Name</a></p></div>
      </a>
    </div>
    """
    result = parse_search_results_html(html, query="q")
    record = result.records[0]
    assert record.name == "Only Name"
    assert record.headline == ""
    assert record.review_status == "needs_review"
    assert "headline_missing" in record.notes


def test_fallback_without_card_container_keeps_the_urls():
    html = '<a href="https://www.linkedin.com/in/someone/">Someone</a>'
    result = parse_search_results_html(html, query="q")
    assert result.records[0].profile_url == "https://www.linkedin.com/in/someone/"
    assert result.records[0].name == ""
    assert result.records[0].review_status == "needs_review"


def test_extract_company_rules():
    assert extract_company("Technical Recruiter @Northwind Software") == "Northwind Software"
    assert extract_company("Technical Recruiter at E-Solutions") == "E-Solutions"
    assert extract_company("Technical Recruiter", "Past: Recruiter at Wayfair") == ""
    assert extract_company("Technical Recruiter", "Current: Recruiter at Acme") == "Acme"
