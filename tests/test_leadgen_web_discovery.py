"""The web discovery source: permitted public pages -> contact records.

Every test uses fixture HTML or a mocked HTTP boundary.  A mocked
transport proves the *adapter* behaves correctly; it is never evidence
that a live collection produced real contacts.
"""

from __future__ import annotations

import pytest

from apps.leadgen.sources.base import (
    RateLimitedError,
    SourceAccessDeniedError,
    SourceBlockedError,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
)
from apps.leadgen.sources.registry import ADAPTERS, adapter_types, build_adapter
from apps.leadgen.sources.web_discovery import (
    DuckDuckGoHtmlBackend,
    HttpOutcome,
    RobotsGuard,
    WebDiscoveryAdapter,
    normalize_profile_candidate,
    parse_employee_count,
    parse_index_results,
    parse_profile_facts,
    parse_wikipedia_infobox,
    unique_profile_urls,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

RESULT_PAGE = """
<html><body>
  <div class="result">
    <a rel="nofollow" class="result__a"
       href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.linkedin.com%2Fin%2Fada-lovelace">
       Ada Lovelace - Engineering Manager at Analytical Engines | LinkedIn
    </a>
    <a class="result__snippet" href="#">Engineering Manager at Analytical Engines ·
       Ada leads the platform team.</a>
  </div>
  <div class="result">
    <a rel="nofollow" class="result__a"
       href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fuk.linkedin.com%2Fin%2Fgrace-hopper">
       Grace Hopper - Director of Engineering at Compiler Co | LinkedIn
    </a>
    <a class="result__snippet" href="#">Director of Engineering at Compiler Co</a>
  </div>
  <div class="result">
    <a rel="nofollow" class="result__a"
       href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.linkedin.com%2Fcompany%2Fanalytical">
       Analytical Engines | LinkedIn
    </a>
    <a class="result__snippet" href="#">Company page.</a>
  </div>
</body></html>
"""

EMPTY_PAGE = "<html><body><p>No results found for that query.</p></body></html>"

BLOCKED_PAGE = "<html><body><h1>DDG anomaly detection</h1></body></html>"

TEAM_PAGE = """
<html><body>
  <ul class="team">
    <li><a href="https://www.linkedin.com/in/ada-lovelace">Ada Lovelace</a>
        <span>VP of Engineering</span></li>
    <li><a href="/about/team/alan-turing">Alan Turing</a>
        <span>Technical Recruiter</span></li>
  </ul>
</body></html>
"""

WIKIPEDIA_PAGE = """
<html><body>
<table class="infobox">
  <tr><th>Industry</th><td>Software &amp; SaaS</td></tr>
  <tr><th>Headquarters</th><td>Berlin, Germany</td></tr>
  <tr><th>Number of employees</th><td>7,348 (2024)</td></tr>
  <tr><th>Website</th><td><a href="https://www.analytical-engines.example">www.analytical-engines.example</a></td></tr>
</table>
</body></html>
"""


class FakeResponse:
    """A minimal stand-in for a ``requests`` response."""

    def __init__(self, status_code=200, text="", url="", headers=None):
        self.status_code = status_code
        self.text = text
        self.url = url
        self.headers = headers or {}

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")


class FakeSession:
    """A session that answers from a table of canned responses."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[tuple[str, dict]] = []

    def get(self, url, params=None, timeout=None, allow_redirects=True):
        self.calls.append((url, dict(params or {})))
        for pattern, response in self.responses.items():
            if pattern in url:
                if isinstance(response, Exception):
                    raise response
                return response
        return FakeResponse(status_code=404, text="not found", url=url)


class FakeFetcher:
    """A fetcher stub that returns prepared outcomes."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[str] = []
        self.requests_made = 0

    def get(self, url, *, params=None, protection_markers=None, protection_attempts=None):
        self.calls.append(url)
        self.requests_made += 1
        for pattern, outcome in self.responses.items():
            if pattern in url:
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
        return HttpOutcome(url=url, final_url=url, status=404, text="")


def make_adapter(responses=None, **config):
    settings = {
        "name": "web_discovery",
        "type": "web_discovery",
        "enabled": True,
        "permission_basis": "public_web",
    }
    settings.update(config)
    adapter = WebDiscoveryAdapter(settings)
    fake = FakeFetcher(responses or {})
    adapter._fetcher = fake
    # The company-site channel and the public-article host have their own
    # clients; the tests answer all of them from the same table.
    adapter._company_fetcher = fake
    adapter._wikipedia_fetcher = fake
    return adapter


# ---------------------------------------------------------------------------
# Registration: Apollo is gone
# ---------------------------------------------------------------------------


def test_the_apollo_adapter_is_gone():
    assert "apollo_api" not in ADAPTERS
    assert "apollo_api" not in adapter_types()


def test_the_web_discovery_adapter_is_registered():
    assert "web_discovery" in adapter_types()
    adapter = build_adapter({"name": "web_discovery", "type": "web_discovery"})
    assert adapter.type == "web_discovery"
    assert adapter.dialect == "web"
    assert adapter.capabilities.bulk_extraction_allowed is True
    assert adapter.capabilities.requires_credentials is False


def test_no_apollo_module_is_importable():
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("apps.leadgen.sources.apollo")


# ---------------------------------------------------------------------------
# URL handling
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://www.linkedin.com/in/ada-lovelace", "https://www.linkedin.com/in/ada-lovelace"),
        ("http://uk.linkedin.com/in/ada-lovelace/", "https://www.linkedin.com/in/ada-lovelace"),
        ("//www.linkedin.com/in/ada-lovelace", "https://www.linkedin.com/in/ada-lovelace"),
        ("https://www.linkedin.com/in/ada-lovelace?trk=foo", "https://www.linkedin.com/in/ada-lovelace"),
        ("https://www.linkedin.com/pub/ada-lovelace", "https://www.linkedin.com/in/ada-lovelace"),
    ],
)
def test_valid_profile_urls_are_canonicalised(url, expected):
    assert normalize_profile_candidate(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "https://www.linkedin.com/company/analytical",
        "https://www.linkedin.com/jobs/view/12345",
        "https://www.linkedin.com/posts/ada",
        "https://example.com/in/ada-lovelace",
        "https://www.linkedin.com/in/",
        "https://www.linkedin.com/in/a",
        "not a url at all",
        "https://www.linkedin.com/in/ada lovelace",
    ],
)
def test_invalid_profile_urls_are_rejected(url):
    assert normalize_profile_candidate(url) == ""


def test_duplicate_profile_urls_are_removed():
    urls = [
        "https://www.linkedin.com/in/ada-lovelace",
        "https://uk.linkedin.com/in/ada-lovelace",
        "https://www.linkedin.com/in/grace-hopper",
        "https://www.linkedin.com/in/ada-lovelace",
    ]
    assert unique_profile_urls(urls) == [
        "https://www.linkedin.com/in/ada-lovelace",
        "https://www.linkedin.com/in/grace-hopper",
    ]


# ---------------------------------------------------------------------------
# HTML parsing
# ---------------------------------------------------------------------------


def test_a_permitted_result_page_yields_the_profile_urls():
    results = parse_index_results(RESULT_PAGE, base_url="https://html.duckduckgo.com/html/")
    urls = [result.url for result in results]
    assert "https://www.linkedin.com/in/ada-lovelace" in urls
    assert "https://www.linkedin.com/in/grace-hopper" in urls
    # A company page is not a person profile.
    assert "https://www.linkedin.com/company/analytical" not in urls
    assert len(urls) == len(set(urls))


def test_an_empty_result_page_yields_no_records():
    assert parse_index_results(EMPTY_PAGE) == []
    assert parse_index_results("") == []


def test_the_result_title_carries_the_professional_facts():
    facts = parse_profile_facts("Ada Lovelace - Engineering Manager at Analytical Engines | LinkedIn")
    assert facts.name == "Ada Lovelace"
    assert facts.title == "Engineering Manager"
    assert facts.company == "Analytical Engines"


def test_the_at_and_at_sign_forms_are_both_understood():
    facts = parse_profile_facts("Grace Hopper - Director of Engineering @ Compiler Co | LinkedIn")
    assert facts.name == "Grace Hopper"
    assert facts.title == "Director of Engineering"
    assert facts.company == "Compiler Co"


def test_a_title_without_a_name_yields_no_facts():
    facts = parse_profile_facts("Engineering Manager, Sustaining R&D at BD | LinkedIn")
    assert facts.name == ""
    assert facts.company == ""


def test_international_names_survive_the_parser():
    facts = parse_profile_facts("Jose Ángel Núñez - CTO at Þingvellir | LinkedIn")
    assert facts.name == "Jose Ángel Núñez"
    assert facts.company == "Þingvellir"


def test_a_snippet_may_expose_an_explicit_location():
    facts = parse_profile_facts(
        "Ada Lovelace - Engineering Manager at Analytical Engines | LinkedIn",
        "Engineering Manager at Analytical Engines · Location: Berlin, Germany",
    )
    assert facts.location == "Berlin, Germany"


# ---------------------------------------------------------------------------
# Employee counts
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("7,348 (2024)", (7348, None, None)),
        ("1200", (1200, None, None)),
        ("51-200", (None, 51, 200)),
        ("51 - 200 employees", (None, 51, 200)),
        ("100 to 200", (None, 100, 200)),
        ("unknown", (None, None, None)),
        ("", (None, None, None)),
    ],
)
def test_employee_counts_are_read_from_a_public_page(text, expected):
    assert parse_employee_count(text) == expected


def test_the_wikipedia_infobox_supplies_the_company_facts():
    facts = parse_wikipedia_infobox(
        WIKIPEDIA_PAGE, source_url="https://en.wikipedia.org/wiki/Analytical_Engines"
    )
    assert facts.employee_count_exact == 7348
    assert facts.industry == "Software & SaaS"
    assert facts.country == "Germany"
    assert facts.domain == "analytical-engines.example"


def test_a_page_without_an_infobox_states_no_size():
    facts = parse_wikipedia_infobox("<html><body>no infobox</body></html>")
    assert facts.employee_count_exact is None
    assert facts.employee_count_min is None


# ---------------------------------------------------------------------------
# HTTP failure taxonomy
# ---------------------------------------------------------------------------


def test_a_403_is_a_permanent_refusal():
    adapter = make_adapter({"duckduckgo": UnauthorizedAccessError("HTTP 403")})
    with pytest.raises(UnauthorizedAccessError):
        adapter.fetch_people_page(_query())


def test_a_404_is_a_protocol_error():
    adapter = make_adapter({"duckduckgo": SourceProtocolError("HTTP 404")})
    with pytest.raises(SourceProtocolError):
        adapter.fetch_people_page(_query())


def test_a_429_is_a_rate_limit():
    adapter = make_adapter({"duckduckgo": RateLimitedError("HTTP 429", retry_after=1)})
    with pytest.raises(RateLimitedError):
        adapter.fetch_people_page(_query())


def test_a_5xx_is_a_transient_error():
    adapter = make_adapter({"duckduckgo": SourceError("HTTP 503")})
    with pytest.raises(SourceError):
        adapter.fetch_people_page(_query())


def test_the_index_protection_page_is_a_soft_refusal():
    """One access-protection page is a throttle, not a closed door.

    The index asked this client to slow down.  The request is reported
    as a soft refusal so the caller can back off - the announced
    identity is never changed to get a different answer.
    """
    backend = DuckDuckGoHtmlBackend(
        FakeFetcher({"duckduckgo": HttpOutcome(url="u", text=BLOCKED_PAGE, status=200)}),
        base_url="https://html.duckduckgo.com/html/",
    )
    with pytest.raises(SourceAccessDeniedError) as excinfo:
        backend.search("site:linkedin.com/in/ \"CTO\"")
    assert excinfo.value.category == "access_protection"
    assert excinfo.value.host == "html.duckduckgo.com"


def test_a_persistent_protection_page_is_reported_as_blocked():
    """When the refusals persist the source is reported as blocked."""
    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=BLOCKED_PAGE, status=200)},
        protection_limit=2,
    )
    with pytest.raises(SourceAccessDeniedError):
        adapter.fetch_people_page(_query())
    with pytest.raises(SourceBlockedError) as excinfo:
        adapter.fetch_people_page(_query())
    assert excinfo.value.host == "html.duckduckgo.com"
    assert excinfo.value.category == "access_protection"
    assert excinfo.value.status == 200


def test_a_permanent_refusal_is_never_retried():
    fetcher = FakeFetcher({"duckduckgo": UnauthorizedAccessError("HTTP 403")})
    adapter = make_adapter()
    adapter._fetcher = fetcher
    with pytest.raises(UnauthorizedAccessError):
        adapter.fetch_people_page(_query())
    assert fetcher.requests_made == 1


# ---------------------------------------------------------------------------
# Robots directives
# ---------------------------------------------------------------------------


def test_robots_disallow_a_path(monkeypatch):
    guard = RobotsGuard(
        user_agent="JobAgent-leadgen/1.0",
        fetch=lambda url: HttpOutcome(
            url=url,
            status=200,
            text="User-agent: *\nDisallow: /search\nAllow: /\n",
        ),
    )
    allowed, reason = guard.allowed("https://example.org/search?q=x")
    assert allowed is False
    assert "disallows" in reason


def test_robots_allow_a_path(monkeypatch):
    guard = RobotsGuard(
        user_agent="JobAgent-leadgen/1.0",
        fetch=lambda url: HttpOutcome(
            url=url, status=200, text="User-agent: *\nAllow: /\n"
        ),
    )
    allowed, _reason = guard.allowed("https://example.org/html/?q=x")
    assert allowed is True


def test_a_host_without_robots_is_not_restricted():
    guard = RobotsGuard(
        user_agent="JobAgent-leadgen/1.0",
        fetch=lambda url: HttpOutcome(url=url, status=404, text=""),
    )
    allowed, reason = guard.allowed("https://example.org/html/?q=x")
    assert allowed is True
    assert "no robots.txt" in reason


def test_a_blocked_path_is_never_fetched():
    guard = RobotsGuard(
        user_agent="JobAgent-leadgen/1.0",
        fetch=lambda url: HttpOutcome(
            url=url, status=200, text="User-agent: *\nDisallow: /html/\n"
        ),
    )
    fetcher = FakeFetcher({})
    from apps.leadgen.sources.web_discovery import HttpFetcher

    http = HttpFetcher(robots=guard, throttle=None)
    http._fetcher = fetcher  # type: ignore[attr-defined]
    with pytest.raises(SourceBlockedError):
        http.get("https://html.duckduckgo.com/html/?q=x")


# ---------------------------------------------------------------------------
# The adapter
# ---------------------------------------------------------------------------


def _query(**filters):
    from apps.leadgen.queries import QueryPlanEntry

    entry = QueryPlanEntry(
        persona="tier_a_direct_technical_hiring",
        title_group=("engineering manager",),
        country="Germany",
        dialect="web",
    )
    entry.filters = {"current_title": ["engineering manager"], "location": "Germany"}
    entry.filters.update(filters)
    return entry


def test_a_page_of_results_becomes_contact_records():
    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    result = adapter.fetch_people_page(_query())
    assert len(result.records) == 2
    first = result.records[0]
    assert first.source_record_id == "https://www.linkedin.com/in/ada-lovelace"
    assert first.full_name == "Ada Lovelace"
    assert first.current_job_title == "Engineering Manager"
    assert first.current_company_name == "Analytical Engines"
    assert first.permission_basis == "public_web"


def test_a_record_without_a_name_is_kept_as_a_candidate():
    html = (
        '<a class="result__a" href="https://www.linkedin.com/in/mystery-person">'
        "Engineering Manager at Somewhere</a>"
    )
    adapter = make_adapter({"duckduckgo": HttpOutcome(url="u", text=html, status=200)})
    result = adapter.fetch_people_page(_query())
    assert len(result.records) == 1
    record = result.records[0]
    assert record.full_name == ""
    assert record.allow_missing_name is True
    assert record.profile_url == "https://www.linkedin.com/in/mystery-person"


def test_the_query_text_restricts_the_result_to_profile_urls():
    adapter = make_adapter({})
    text = adapter.build_search_query(_query())
    assert text.startswith("site:linkedin.com/in/")
    assert '"engineering manager"' in text
    assert "Germany" in text


def test_the_company_site_channel_reads_the_links_a_company_publishes():
    adapter = make_adapter(
        {
            "analytical-engines.example/team": HttpOutcome(
                url="https://analytical-engines.example/team", text=TEAM_PAGE, status=200
            )
        }
    )
    query = _query(
        channel="company_site",
        company_name="Analytical Engines",
        company_website="https://analytical-engines.example",
        team_pages=["https://analytical-engines.example/team"],
    )
    result = adapter.fetch_people_page(query)
    urls = [record.profile_url for record in result.records]
    assert "https://www.linkedin.com/in/ada-lovelace" in urls
    assert result.records[0].current_company_name == "Analytical Engines"


def test_the_enrichment_of_a_person_is_a_no_op():
    adapter = make_adapter({})
    assert adapter.enrich_person("https://www.linkedin.com/in/ada-lovelace") is None


def test_the_company_site_query_text_names_the_company():
    adapter = make_adapter({})
    query = _query(channel="company_site", company_name="Analytical Engines")
    assert adapter.build_search_query(query) == 'public team page of "Analytical Engines"'


def test_a_company_page_is_one_page_of_the_company_channel():
    adapter = make_adapter({})
    company_query = _query(channel="company_site", company_name="Analytical Engines")
    assert adapter.page_size_for(company_query) == 1
    assert adapter.page_size_for(_query()) == adapter.per_page


def test_the_company_website_is_resolved_from_the_public_article():
    adapter = make_adapter(
        {
            "en.wikipedia.org": HttpOutcome(
                url="https://en.wikipedia.org/wiki/Analytical_Engines",
                text=WIKIPEDIA_PAGE,
                status=200,
            )
        }
    )
    website = adapter._resolve_website("Analytical Engines")
    assert website == "https://www.analytical-engines.example"


def test_a_slug_is_never_looked_up_in_the_public_article_index():
    """A slug would too easily resolve to a different employer."""
    adapter = make_adapter(
        {
            "en.wikipedia.org": HttpOutcome(
                url="https://en.wikipedia.org/wiki/zest-co",
                text=WIKIPEDIA_PAGE,
                status=200,
            )
        }
    )
    assert adapter._resolve_website("zest-co") == ""
    assert adapter._resolve_website("goodwall") == ""


def test_the_operator_assisted_backend_reads_saved_result_pages(tmp_path):
    from apps.leadgen.sources.web_discovery import OperatorHtmlBackend

    (tmp_path / "engineering manager.html").write_text(RESULT_PAGE, encoding="utf-8")
    backend = OperatorHtmlBackend(FakeFetcher({}), base_url=str(tmp_path))
    results = backend.search('site:linkedin.com/in/ "Engineering Manager"')
    urls = [result.url for result in results]
    assert "https://www.linkedin.com/in/ada-lovelace" in urls
    assert results[0].channel == "operator_html"


def test_the_operator_assisted_backend_reports_a_missing_directory(tmp_path):
    from apps.leadgen.sources.web_discovery import OperatorHtmlBackend

    backend = OperatorHtmlBackend(FakeFetcher({}), base_url=str(tmp_path / "nope"))
    with pytest.raises(SourceProtocolError):
        backend.search("anything")


def test_the_company_enrichment_uses_the_public_article():
    adapter = make_adapter(
        {
            "en.wikipedia.org": HttpOutcome(
                url="https://en.wikipedia.org/wiki/Analytical_Engines",
                text=WIKIPEDIA_PAGE,
                status=200,
            )
        }
    )
    record = adapter.enrich_organization(name="Analytical Engines")
    assert record is not None
    assert record.employee_count_exact == 7348
    assert record.employee_count_source.startswith("https://en.wikipedia.org/")
    assert record.industry == "Software & SaaS"


def test_an_employer_without_public_size_evidence_stays_unknown():
    adapter = make_adapter(
        {"en.wikipedia.org": SourceProtocolError("HTTP 404")}
    )
    record = adapter.enrich_organization(name="Nothing Known Ltd")
    assert record is None


def test_a_link_label_is_not_a_name():
    html = (
        '<a class="result__a" href="https://www.linkedin.com/in/real-person">'
        "Follow on LinkedIn</a>"
    )
    adapter = make_adapter({"duckduckgo": HttpOutcome(url="u", text=html, status=200)})
    result = adapter.fetch_people_page(_query())
    assert result.records
    assert result.records[0].full_name == ""


def test_a_phrase_is_not_a_role():
    from apps.leadgen.sources.web_discovery import _looks_like_job_title

    assert _looks_like_job_title("Vice President, Engineering") is True
    assert _looks_like_job_title("founder's letter") is False
    assert _looks_like_job_title("we are looking for a great senior engineer") is False


@pytest.mark.django_db
def test_a_link_label_is_never_stored_as_a_name():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact
    from apps.leadgen.service import import_records

    adapter = make_adapter(
        {
            "duckduckgo": HttpOutcome(
                url="u",
                text=(
                    '<a class="result__a" href="https://www.linkedin.com/in/real-person">'
                    "Follow on LinkedIn</a>"
                ),
                status=200,
            )
        }
    )
    result = adapter.fetch_people_page(_query())
    outcome = import_records(result.records, config=LeadgenConfig())
    assert outcome.summary.created == 1
    contact = Contact.objects.get()
    assert contact.full_name == ""
    assert contact.verification_status == "needs_review"


@pytest.mark.django_db
def test_a_stored_link_label_is_cleared_on_the_next_sighting():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact
    from apps.leadgen.service import import_records
    from apps.leadgen.sources.base import RawContactRecord

    Contact.objects.create(
        full_name="Follow on LinkedIn",
        normalized_name="follow on linkedin",
        current_job_title="Engineering Manager",
        normalized_job_title="engineering manager",
        persona_category="tier_a_direct_technical_hiring",
        linkedin_profile_url="https://www.linkedin.com/in/real-person",
    )
    record = RawContactRecord(
        source_name="web_discovery",
        source_record_id="https://www.linkedin.com/in/real-person",
        full_name="",
        allow_missing_name=True,
        profile_url="https://www.linkedin.com/in/real-person",
    )
    import_records([record], config=LeadgenConfig())
    contact = Contact.objects.get()
    assert contact.full_name == ""


@pytest.mark.django_db
def test_a_phrase_is_not_a_persona():
    from apps.leadgen.personas import classify_title

    result = classify_title("founder's letter")
    assert result.persona == "unclassified"
    assert result.needs_review is True


# ---------------------------------------------------------------------------
# The pipeline: persistence, idempotency, provenance, eligibility
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_records_are_persisted_with_provenance_and_are_idempotent():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact, ContactSourceRecord
    from apps.leadgen.service import import_records

    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    result = adapter.fetch_people_page(_query())

    first = import_records(result.records, config=LeadgenConfig())
    assert first.summary.created == 2
    assert Contact.objects.count() == 2
    assert ContactSourceRecord.objects.count() == 2

    second = import_records(result.records, config=LeadgenConfig())
    assert second.summary.created == 0
    assert second.summary.updated == 2
    assert Contact.objects.count() == 2
    assert ContactSourceRecord.objects.count() == 2


@pytest.mark.django_db
def test_a_contact_without_a_name_is_stored_and_queued_for_review():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact, ReviewItem
    from apps.leadgen.service import import_records

    adapter = make_adapter(
        {
            "duckduckgo": HttpOutcome(
                url="u",
                text=(
                    '<a class="result__a" href="https://www.linkedin.com/in/mystery">'
                    "Engineering Manager at Somewhere</a>"
                ),
                status=200,
            )
        }
    )
    result = adapter.fetch_people_page(_query())
    outcome = import_records(result.records, config=LeadgenConfig())
    assert outcome.summary.created == 1
    assert outcome.summary.review == 1
    contact = Contact.objects.get()
    assert contact.linkedin_profile_url == "https://www.linkedin.com/in/mystery"
    assert contact.verification_status == "needs_review"
    assert ReviewItem.objects.filter(subject_type="contact").exists()


@pytest.mark.django_db
def test_a_suppressed_contact_is_never_stored():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact
    from apps.leadgen.service import Suppression, import_records

    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    result = adapter.fetch_people_page(_query())
    outcome = import_records(
        result.records,
        config=LeadgenConfig(),
        suppressions=[
            Suppression(key="https://www.linkedin.com/in/ada-lovelace", reason="opt-out")
        ],
    )
    assert outcome.summary.created == 1
    assert Contact.objects.count() == 1
    assert not Contact.objects.filter(
        linkedin_profile_url="https://www.linkedin.com/in/ada-lovelace"
    ).exists()


@pytest.mark.django_db
def test_a_contact_of_an_unknown_size_company_is_not_eligible():
    from apps.leadgen.models import Contact

    contact = Contact.objects.create(
        full_name="Ada Lovelace",
        normalized_name="ada lovelace",
        current_job_title="Engineering Manager",
        normalized_job_title="engineering manager",
        persona_category="tier_a_direct_technical_hiring",
        linkedin_profile_url="https://www.linkedin.com/in/ada-lovelace",
    )
    assert contact.is_eligible is False
    assert Contact.objects.eligible().count() == 0


@pytest.mark.django_db
def test_the_eligible_query_set_agrees_with_the_property():
    from apps.leadgen.models import Contact

    for index in range(3):
        Contact.objects.create(
            full_name=f"Person {index}",
            normalized_name=f"person {index}",
            current_job_title="Engineering Manager",
            normalized_job_title="engineering manager",
            persona_category="tier_a_direct_technical_hiring",
            linkedin_profile_url=f"https://www.linkedin.com/in/person-{index}",
            employee_count_exact=200,
            company_size_confidence="exact",
        )
    eligible = Contact.objects.eligible()
    assert eligible.count() == len([c for c in Contact.objects.all() if c.is_eligible]) == 3


@pytest.mark.django_db
@pytest.mark.parametrize(
    "employees,expected_eligible",
    [(49, False), (50, True), (5000, True), (5001, False)],
)
def test_the_company_size_boundaries(employees, expected_eligible):
    from apps.leadgen.models import Contact

    contact = Contact.objects.create(
        full_name="Boundary Person",
        normalized_name="boundary person",
        current_job_title="Engineering Manager",
        normalized_job_title="engineering manager",
        persona_category="tier_a_direct_technical_hiring",
        linkedin_profile_url=f"https://www.linkedin.com/in/boundary-{employees}",
        employee_count_exact=employees,
        company_size_confidence="exact",
    )
    assert contact.is_eligible is expected_eligible
    assert (Contact.objects.eligible().count() == 1) is expected_eligible


@pytest.mark.django_db
def test_a_failed_transaction_leaves_no_half_written_contact():
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact
    from apps.leadgen.service import import_records

    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    result = adapter.fetch_people_page(_query())

    original = Contact.save
    calls = {"n": 0}

    def exploding_save(self, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("simulated database failure")
        return original(self, *args, **kwargs)

    Contact.save = exploding_save
    try:
        outcome = import_records(result.records, config=LeadgenConfig())
    finally:
        Contact.save = original
    # The failed record is not stored (its transaction rolled back), the
    # failure is reported and the records before it are untouched.
    assert outcome.summary.errors
    assert not Contact.objects.filter(
        linkedin_profile_url="https://www.linkedin.com/in/grace-hopper"
    ).exists()
    assert Contact.objects.count() == 1


# ---------------------------------------------------------------------------
# Budgets, stop conditions and resume
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_run_stops_at_the_record_budget():
    from apps.leadgen.acquisition import AcquisitionBudget, run_people_stage
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact, SearchQueryRecord

    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    result = run_people_stage(
        adapter=adapter,
        entries=[_query()],
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_records=1),
    )
    assert result.records_fetched == 1
    assert result.contacts_created == 1
    assert result.stopped_reason == "budget_exhausted"
    assert Contact.objects.count() == 1
    assert SearchQueryRecord.objects.count() == 1


@pytest.mark.django_db
def test_an_interrupted_run_is_resumed_and_does_not_duplicate():
    from apps.leadgen.acquisition import AcquisitionBudget, run_people_stage
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import Contact, SearchQueryRecord

    adapter = make_adapter(
        {"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}
    )
    entry = _query()
    run_people_stage(
        adapter=adapter,
        entries=[entry],
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_requests=1),
    )
    assert Contact.objects.count() == 2
    job = SearchQueryRecord.objects.first()
    assert job.run_count == 1

    resumed = run_people_stage(
        adapter=adapter,
        entries=[entry],
        config=LeadgenConfig(),
        budget=AcquisitionBudget(max_requests=5),
        resume=True,
    )
    assert resumed.jobs_skipped == 1
    assert Contact.objects.count() == 2


@pytest.mark.django_db
def test_a_blocked_source_is_recorded_as_blocked():
    from apps.leadgen.acquisition import run_people_stage
    from apps.leadgen.config import LeadgenConfig
    from apps.leadgen.models import SearchQueryRecord

    adapter = make_adapter({"duckduckgo": SourceBlockedError("refuses automated access")})
    result = run_people_stage(
        adapter=adapter,
        entries=[_query()],
        config=LeadgenConfig(),
    )
    assert result.jobs_failed == 1
    assert result.errors
    job = SearchQueryRecord.objects.first()
    assert job.status == "blocked"


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_the_export_contains_no_email_or_phone_column():
    from apps.leadgen.exports import CONTACTS_COLUMNS

    headers = [header for _attribute, header in CONTACTS_COLUMNS]
    assert not any("email" in header.lower() for header in headers)
    assert not any("phone" in header.lower() for header in headers)
    assert "LinkedIn Profile Identifier" in headers
    assert "Employee Size Evidence Source" in headers


@pytest.mark.django_db
def test_the_exported_files_match_the_database(tmp_path):
    from apps.leadgen.exports import (
        export_contacts_csv,
        export_contacts_xlsx,
        verify_export_files,
    )
    from apps.leadgen.models import Contact

    for index in range(3):
        Contact.objects.create(
            full_name=f"Exported Person {index}",
            normalized_name=f"exported person {index}",
            current_job_title="Engineering Manager",
            normalized_job_title="engineering manager",
            persona_category="tier_a_direct_technical_hiring",
            linkedin_profile_url=f"https://www.linkedin.com/in/exported-{index}",
            employee_count_exact=200,
            company_size_confidence="exact",
        )
    queryset = Contact.objects.all().order_by("full_name")
    csv_path, count = export_contacts_csv(queryset, tmp_path / "contacts.csv")
    xlsx_path, xlsx_count = export_contacts_xlsx(queryset, tmp_path / "contacts.xlsx")
    assert count == xlsx_count == 3
    report = verify_export_files(
        csv_path=csv_path, xlsx_path=xlsx_path, expected_rows=3
    )
    assert report["ok"], report["errors"]
    assert report["files"][str(csv_path)]["rows"] == 3
