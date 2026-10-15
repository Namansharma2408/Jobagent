"""Parser tests: positive fixture (synthetic authenticated-style
people list), negative fixture (guest main-feed page)."""

from pathlib import Path

import pytest

from apps.outreach.people_parser import (
    canonical_profile_url,
    normalize_company_url,
    parse_people_html,
    validate_people_page,
)

# 14 profile anchors inside main-feed activity cards. Guests hitting a
# company main feed see activity like this instead of the People list, so
# every anchor must be ignored rather than parsed as an employee.
_GUEST_FEED_CARD = """
  <li data-test-id="main-feed-activity-card__entity-lockup">
    <a href="/in/feed-author-{i}" aria-label="View profile for Feed Author {i}">
      Feed Author {i}
    </a>
    <p class="comment-text">Great post about scaling teams, congrats!</p>
  </li>
"""

GUEST_MAIN_FEED_HTML = (
    '<html><body><section class="main-feed">'
    + "".join(_GUEST_FEED_CARD.format(i=i) for i in range(1, 15))
    + "</section></body></html>"
)

PEOPLE_HTML = """
<html><body>
<section data-test-id="people-employees-list">
  <li class="person-card" data-test-id="people-card">
    <a href="/in/alice-smith" aria-label="View profile for Alice Smith">Alice Smith</a>
    <p class="title">Senior Software Engineer at Acme</p>
    <p class="location">Berlin, Germany</p>
  </li>
  <li class="person-card" data-test-id="people-card">
    <a href="https://www.linkedin.com/in/bob-ray?trk=foo" aria-label="View profile for Bob Ray">Bob Ray</a>
    <p class="title">Head of Engineering</p>
    <p class="location">New York, NY</p>
  </li>
  <li class="person-card" data-test-id="people-card">
    <a href="https://linkedin.com/in/alice-smith" aria-label="View profile for Alice Smith">Alice Smith</a>
    <p class="title">Senior Software Engineer at Acme</p>
    <p class="location">Berlin, Germany</p>
  </li>
  <li class="person-card" data-test-id="people-card">
    <a href="/in/carol-doe">Carol Doe</a>
    <p class="title">Marketing Manager</p>
  </li>
  <li data-test-id="main-feed-activity-card__entity-lockup">
    <a href="/in/feed-author" aria-label="View profile for Feed Author">Feed Author</a>
  </li>
</section>
</body></html>
"""

PEOPLE_URL = "https://www.linkedin.com/company/acme/people/"


def test_extracts_employee_cards():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL, company_name="Acme")
    names = {r.name for r in res.records}
    assert {"Alice Smith", "Bob Ray", "Carol Doe"} <= names
    assert "Feed Author" not in names


def test_names_extracted():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    by_name = {r.name: r for r in res.records}
    assert by_name["Alice Smith"].name == "Alice Smith"


def test_profile_urls_extracted_and_canonical():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    urls = {r.profile_url for r in res.records}
    assert "https://www.linkedin.com/in/alice-smith/" in urls
    assert "https://www.linkedin.com/in/bob-ray/" in urls


def test_titles_extracted():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    by_name = {r.name: r for r in res.records}
    assert by_name["Bob Ray"].title == "Head of Engineering"
    assert by_name["Carol Doe"].title == "Marketing Manager"


def test_duplicate_profiles_removed():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    urls = [r.profile_url for r in res.records]
    assert len(urls) == len(set(urls)) == 3
    assert res.diagnostics.duplicate_count == 1


def test_feed_card_anchors_ignored():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    assert res.diagnostics.ignored_anchor_count >= 1
    assert all("feed-author" not in r.profile_url for r in res.records)


def test_unrelated_anchors_not_employees():
    res = parse_people_html(PEOPLE_HTML, source_url=PEOPLE_URL)
    assert all(r.profile_url.startswith("https://www.linkedin.com/in/") for r in res.records)


def test_canonical_url_variants():
    assert canonical_profile_url("https://www.linkedin.com/in/example/") == canonical_profile_url("https://linkedin.com/in/example")
    assert canonical_profile_url("https://www.linkedin.com/in/example/?trk=x") == canonical_profile_url("https://www.linkedin.com/in/example/")
    assert canonical_profile_url("/in/example/") == "https://www.linkedin.com/in/example/"
    assert canonical_profile_url("https://example.com/in/example/") == ""


@pytest.mark.parametrize(
    "raw",
    [
        "https://www.linkedin.com/company/zest-co/",
        "https://www.linkedin.com/company/zest-co/home/",
        "https://linkedin.com/company/zest-co/people/?trk=company",
    ],
)
def test_normalize_company_home_and_people_variants(raw):
    assert normalize_company_url(raw) == "https://www.linkedin.com/company/zest-co/"


def test_normalize_company_rejects_non_linkedin_host():
    with pytest.raises(ValueError):
        normalize_company_url("https://example.com/company/acme/")


def test_missing_title_handled():
    html = """
    <li data-test-id="people-card">
      <a href="/in/noname-title" aria-label="View profile for No Title">No Title</a>
    </li>
    """
    res = parse_people_html(html, source_url=PEOPLE_URL)
    assert len(res.records) == 1
    assert res.records[0].title == ""
    assert res.records[0].extraction_confidence < 0.9


def test_live_people_anchor_headline_is_split_from_role_and_duplicates_deduped():
    fixture = Path(__file__).parent / "fixtures" / "linkedin_people_live_structure.html"
    html = fixture.read_text(encoding="utf-8")
    result = parse_people_html(
        html,
        source_url=PEOPLE_URL,
        company_name="zest-co",
    )
    assert len(result.records) == 1
    jordan = result.records[0]
    assert jordan.name == "Jordan Dev"
    assert jordan.title == "Co-Founder & CTO @ Zest"
    assert jordan.headline == "Co-Founder & CTO @ Zest | Former co-founder at OtherCo"
    assert jordan.profile_url == "https://www.linkedin.com/in/jordan-dev/"
    assert jordan.company_name == "zest-co"
    assert jordan.company_context == "LinkedIn company People-page membership"
    assert jordan.location == ""
    assert result.diagnostics.duplicate_count >= 1
    assert result.diagnostics.ignored_anchor_count >= 1


def test_snapshot_yields_no_employee_records():
    """A guest main-feed page yields no employee records.

    This models the captured ``linkedinpeople.html`` snapshot: a guest
    (logged-out) company main feed that contains ``/in/`` person anchors
    inside main-feed activity cards. Those anchors must never be mistaken
    for People-page employees -- every one of them is ignored.
    """
    html = GUEST_MAIN_FEED_HTML
    res = parse_people_html(html, source_url="https://www.linkedin.com/company/zest-co/")
    assert res.records == []
    assert res.diagnostics.person_anchor_count == 14
    assert res.diagnostics.ignored_anchor_count == 14


@pytest.mark.parametrize(
    "label",
    [
        "1 employee working in Engineering Karan",
        "12 employees who studied Computer Science Karan",
        "3 employees in San Francisco",
    ],
)
def test_people_aggregate_links_are_not_parsed_as_employees(label):
    html = f'<a href="/in/karan-bavishi-87719314/">{label}</a>'
    result = parse_people_html(
        html,
        source_url="https://www.linkedin.com/company/relicxai/people/",
        company_name="relicxai",
    )

    assert result.records == []
    assert result.diagnostics.ignored_anchor_count == 1


def test_validation_flags_auth_wall():
    errs = validate_people_page("<html></html>", url="https://www.linkedin.com/uas/login?foo=1")
    assert "AUTHENTICATION_REQUIRED" in errs


def test_validation_flags_company_mismatch():
    errs = validate_people_page("<html></html>", url="https://www.linkedin.com/company/other/people/", expected_company_slug="acme")
    assert "COMPANY_CONTEXT_MISMATCH" in errs


def test_validation_flags_unrecognized_dom():
    errs = validate_people_page("<html><body>no people</body></html>", url="https://www.linkedin.com/company/acme/")
    assert "PEOPLE_DOM_NOT_RECOGNIZED" in errs


def test_validation_flags_captcha():
    errs = validate_people_page("<html><body>please solve captcha</body></html>", url="https://www.linkedin.com/company/acme/people/")
    assert "CAPTCHA_DETECTED" in errs


def test_validation_ok_for_people_page():
    errs = validate_people_page(PEOPLE_HTML, url=PEOPLE_URL, expected_company_slug="acme")
    assert errs == []


LIVE_BACKERKIT_FIXTURE = (
    Path(__file__).parent / "fixtures" / "backerkit_people_live_structure.html"
)


def _parse_live_backerkit_fixture():
    html = LIVE_BACKERKIT_FIXTURE.read_text(encoding="utf-8")
    return parse_people_html(
        html,
        source_url="https://www.linkedin.com/company/backerkit/people/",
        company_name="backerkit",
    )


def test_genuine_live_employee_cards_extract_name_title_headline_url():
    res = _parse_live_backerkit_fixture()
    by_url = {r.profile_url: r for r in res.records}
    assert "https://www.linkedin.com/in/maxwell-salzberg/" in by_url
    assert "https://www.linkedin.com/in/jtarchie/" in by_url
    maxwell = by_url["https://www.linkedin.com/in/maxwell-salzberg/"]
    assert maxwell.name == "Maxwell Salzberg"
    assert maxwell.title == "CEO/Co-Founder at BackerKit"
    assert maxwell.headline.startswith("CEO/Co-Founder at BackerKit")
    jt = by_url["https://www.linkedin.com/in/jtarchie/"]
    assert jt.name == "JT A."
    assert jt.title == "Staff Engineer and creator of MCPs"
    assert jt.headline == "Staff Engineer and creator of MCPs"


def test_service_provider_and_follower_links_are_not_records():
    res = _parse_live_backerkit_fixture()
    assert all(not r.name.lower().startswith("provides services") for r in res.records)
    assert "kshivendu" not in str([r.profile_url for r in res.records])
    assert "ACoAAABevlUB" not in str([r.profile_url for r in res.records])
    assert res.diagnostics.ignored_anchor_count >= 3


def test_unrelated_in_anchor_is_rejected_when_cards_exist():
    html = LIVE_BACKERKIT_FIXTURE.read_text(encoding="utf-8")
    html += '<nav><a href="/in/not-an-employee">Nav profile</a></nav>'
    res = parse_people_html(
        html,
        source_url="https://www.linkedin.com/company/backerkit/people/",
        company_name="backerkit",
    )
    assert all(r.profile_url != "https://www.linkedin.com/in/not-an-employee/" for r in res.records)


def test_missing_title_handled_safely_for_live_card_structure():
    html = """
    <div class="org-people-profile-card__profile-info">
      <div class="artdeco-entity-lockup__title">
        <a href="/in/no-title" aria-label="View No Title’s profile">No Title</a>
      </div>
      <div class="artdeco-entity-lockup__subtitle"></div>
    </div>
    """
    res = parse_people_html(
        html,
        source_url="https://www.linkedin.com/company/backerkit/people/",
        company_name="backerkit",
    )
    assert len(res.records) == 1
    assert res.records[0].name == "No Title"
    assert res.records[0].title == ""
    assert res.records[0].headline == ""
    assert res.records[0].extraction_confidence < 0.9


def test_validation_ok_for_people_page_with_private_employee_cards_no_profile_urls():
    html = """
    <body>
      <main>
        <div class="org-people-profile-card__profile-info">
          <div class="artdeco-entity-lockup__title">LinkedIn Member</div>
          <div class="artdeco-entity-lockup__subtitle"><div>Sales Representative</div></div>
        </div>
        <div>Search employees by title, keyword or school</div>
      </main>
    </body>
    """
    errs = validate_people_page(
        html,
        url="https://www.linkedin.com/company/corofy/people/",
        expected_company_slug="corofy",
    )
    assert errs == []


def test_duplicate_live_employee_records_are_deduped():
    html = f"""{LIVE_BACKERKIT_FIXTURE.read_text(encoding='utf-8')}
    <div class="org-people-profile-card__profile-info">
      <div class="artdeco-entity-lockup__title">
        <a href="https://www.linkedin.com/in/maxwell-salzberg" aria-label="View Maxwell Salzberg’s profile">Maxwell Salzberg</a>
      </div>
      <div class="artdeco-entity-lockup__subtitle"><div>CEO/Co-Founder at BackerKit | Crowdfunding Innovator</div></div>
    </div>"""
    res = parse_people_html(
        html,
        source_url="https://www.linkedin.com/company/backerkit/people/",
        company_name="backerkit",
    )
    assert len(res.records) == 2
    assert res.diagnostics.duplicate_count == 1
