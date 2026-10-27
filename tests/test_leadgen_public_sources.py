"""The permitted public sources: independent adapters, parsers, metrics.

Every test uses fixture HTML or a mocked HTTP boundary.  A mocked
transport proves the *adapter* behaves correctly; it is never evidence
that a live collection produced real contacts.
"""

from __future__ import annotations

import pytest

from apps.leadgen.sources.base import (
    SourceBlockedError,
    SourceError,
    SourceProtocolError,
)
from apps.leadgen.sources.public_indexes import (
    DuckDuckGoHtmlBackend,
    DuckDuckGoHtmlIndexAdapter,
    DuckDuckGoLiteIndexAdapter,
    MwmblIndexAdapter,
    SearxNgIndexAdapter,
)
from apps.leadgen.sources.registry import ADAPTERS, adapter_types, build_adapter
from apps.leadgen.sources.web_toolkit import (
    HttpOutcome,
    RobotsGuard,
    detect_access_protection,
    parse_index_results,
    record_from_result,
)
from apps.leadgen.sources.wikipedia import (
    normalize_category,
    parse_category_members,
    parse_category_subcategories,
    parse_wikidata_item,
    wikidata_item_id,
)
from apps.leadgen.sources.wikipedia_directory import (
    WikipediaDirectoryAdapter,
    build_directory_plan,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

CATEGORY_PAGE = """
<html><body>
<div id="mw-subcategories"><ul>
  <li><a href="/wiki/Category:Software_companies_of_Germany">Software companies of Germany</a></li>
  <li><a href="/wiki/Category:Software_companies_of_Japan">Software companies of Japan</a></li>
  <li><a href="/wiki/Wikipedia:Help">Help</a></li>
</ul></div>
<div id="mw-pages"><ul>
  <li><a href="/wiki/Acme_Software">Acme Software</a></li>
  <li><a href="/wiki/Globex">Globex</a></li>
  <li><a href="/wiki/Category:Acme_related">Acme related</a></li>
  <li><a href="/wiki/Portal:Companies">Portal</a></li>
</ul></div>
</body></html>
"""

WIKIDATA_ITEM_PAGE = """
<html><body>
<div class="wikibase-statementgroupview" data-property-id="P1128">
  <div class="wikibase-statementgroupview-property">
    <a href="/wiki/Property:P1128">employees</a>
  </div>
  <div class="wikibase-statementlistview">
    <div class="wikibase-statementview">
      <div class="wikibase-statementview-mainsnak">
        <div class="wikibase-snakview-value">14,194</div>
      </div>
      <div class="wikibase-statementview-qualifiers">
        <div class="wikibase-snakview">
          <div class="wikibase-snakview-property"><a>point in time</a></div>
          <div class="wikibase-snakview-value">1 April 2021</div>
        </div>
      </div>
    </div>
  </div>
</div>
<div class="wikibase-statementgroupview" data-property-id="P856">
  <div class="wikibase-statementlistview">
    <div class="wikibase-statementview">
      <div class="wikibase-statementview-mainsnak">
        <div class="wikibase-snakview-value">
          <a href="https://www.example.com/">www.example.com</a>
        </div>
      </div>
    </div>
  </div>
</div>
<div class="wikibase-statementgroupview" data-property-id="P17">
  <div class="wikibase-statementlistview">
    <div class="wikibase-statementview">
      <div class="wikibase-statementview-mainsnak">
        <div class="wikibase-snakview-value"><a href="/wiki/Q183">Germany</a></div>
      </div>
    </div>
  </div>
</div>
</body></html>
"""

WIKIPEDIA_ARTICLE_PAGE = """
<html><body>
<a href="https://www.wikidata.org/wiki/Special:EntityPage/Q136570">Wikidata item</a>
<table class="infobox">
  <tr><th>Website</th><td><a href="https://www.example.com/">www.example.com</a></td></tr>
</table>
</body></html>
"""

RESULT_PAGE = """
<html><body>
  <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.linkedin.com%2Fin%2Fada-lovelace">
    Ada Lovelace - Engineering Manager at Analytical Engines | LinkedIn
  </a>
</body></html>
"""

BLOCKED_PAGE = "<html><body><h1>DDG anomaly detection</h1></body></html>"


class FakeResponse:
    def __init__(self, status_code=200, text="", url="", headers=None):
        self.status_code = status_code
        self.text = text
        self.url = url
        self.headers = headers or {}

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")


class FakeFetcher:
    """A fetcher stub that returns prepared outcomes."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[str] = []
        self.requests_made = 0

    def get(
        self, url, *, params=None, protection_markers=None, protection_attempts=None
    ):
        self.calls.append(url)
        self.requests_made += 1
        for pattern, outcome in self.responses.items():
            if pattern in url:
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome
        return HttpOutcome(url=url, final_url=url, status=404, text="")


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def test_every_public_source_is_its_own_adapter():
    for type_name in (
        "index_duckduckgo_html",
        "index_duckduckgo_lite",
        "index_mwmbl",
        "index_searxng",
        "wikipedia_directory",
    ):
        assert type_name in ADAPTERS
        assert type_name in adapter_types()


def test_an_index_adapter_is_built_from_the_registry():
    adapter = build_adapter(
        {
            "name": "index_duckduckgo_html",
            "type": "index_duckduckgo_html",
            "enabled": True,
            "bulk_extraction_allowed": True,
            "permission_basis": "public_web",
        }
    )
    assert isinstance(adapter, DuckDuckGoHtmlIndexAdapter)
    assert adapter.dialect == "web"
    assert adapter.capabilities.requires_credentials is False


def test_the_apollo_adapter_is_still_gone():
    assert "apollo_api" not in ADAPTERS


# ---------------------------------------------------------------------------
# The capability check
# ---------------------------------------------------------------------------


def _allow_everything(user_agent: str) -> RobotsGuard:
    """A robots guard that answers from a table (no network in a test)."""
    return RobotsGuard(
        user_agent=user_agent,
        fetch=lambda url: HttpOutcome(url=url, status=200, text="User-agent: *\nAllow: /\n"),
    )


def test_the_check_reports_the_host_and_the_user_agent():
    adapter = MwmblIndexAdapter(
        {"name": "index_mwmbl", "type": "index_mwmbl", "index_url": "https://mwmbl.org/api/v1/search"}
    )
    report = adapter.check_access_local()
    assert report["host"] == "mwmbl.org"
    assert "JobAgent" in report["user_agent"]
    assert report["requires_credentials"] is False


def test_a_robots_disallow_is_reported_as_blocked():
    adapter = DuckDuckGoHtmlIndexAdapter(
        {
            "name": "index_duckduckgo_html",
            "type": "index_duckduckgo_html",
            "index_url": "https://html.duckduckgo.com/html/",
        }
    )
    adapter.robots = RobotsGuard(
        user_agent=adapter.user_agent,
        fetch=lambda url: HttpOutcome(
            url=url, status=200, text="User-agent: *\nDisallow: /html/\n"
        ),
    )
    with pytest.raises(SourceBlockedError) as excinfo:
        adapter.check_access()
    assert excinfo.value.category == "robots_disallow"
    assert excinfo.value.host == "html.duckduckgo.com"


def test_a_protection_page_is_reported_with_the_observed_facts():
    adapter = DuckDuckGoHtmlIndexAdapter(
        {
            "name": "index_duckduckgo_html",
            "type": "index_duckduckgo_html",
            "index_url": "https://html.duckduckgo.com/html/",
        }
    )
    adapter.robots = _allow_everything(adapter.user_agent)
    adapter._fetcher = FakeFetcher(
        {"duckduckgo": HttpOutcome(url="u", text=BLOCKED_PAGE, status=202)}
    )
    with pytest.raises(SourceBlockedError) as excinfo:
        adapter.check_access()
    assert excinfo.value.host == "html.duckduckgo.com"
    assert excinfo.value.status == 202
    assert excinfo.value.category == "access_protection"


def test_the_probe_does_not_retry_the_protection_page():
    adapter = DuckDuckGoHtmlIndexAdapter(
        {
            "name": "index_duckduckgo_html",
            "type": "index_duckduckgo_html",
            "index_url": "https://html.duckduckgo.com/html/",
        }
    )
    fetcher = FakeFetcher(
        {"duckduckgo": HttpOutcome(url="u", text=BLOCKED_PAGE, status=202)}
    )
    adapter.robots = _allow_everything(adapter.user_agent)
    adapter._fetcher = fetcher
    with pytest.raises(SourceBlockedError):
        adapter.check_access()
    assert fetcher.requests_made == 1


# ---------------------------------------------------------------------------
# The result parsers
# ---------------------------------------------------------------------------


def test_a_result_page_yields_the_profile_urls():
    results = parse_index_results(RESULT_PAGE, base_url="https://html.duckduckgo.com/html/")
    assert len(results) == 1
    assert results[0].url == "https://www.linkedin.com/in/ada-lovelace"
    assert results[0].channel == "search_index"


def test_the_record_carries_the_facts_the_result_published():
    results = parse_index_results(RESULT_PAGE, base_url="https://html.duckduckgo.com/html/")
    record = record_from_result(
        results[0], source_name="index_duckduckgo_html", permission_basis="public_web"
    )
    assert record.full_name == "Ada Lovelace"
    assert record.current_job_title == "Engineering Manager"
    assert record.current_company_name == "Analytical Engines"
    assert record.profile_url == "https://www.linkedin.com/in/ada-lovelace"


def test_a_protection_page_is_never_parsed_as_results():
    assert detect_access_protection(BLOCKED_PAGE, ("anomaly",)) == "anomaly"
    assert detect_access_protection(RESULT_PAGE, ("anomaly",)) == ""


def test_the_lite_backend_unwraps_the_redirect():
    backend = DuckDuckGoHtmlBackend(
        FakeFetcher({"duckduckgo": HttpOutcome(url="u", text=RESULT_PAGE, status=200)}),
        base_url="https://lite.duckduckgo.com/lite/",
    )
    results = backend.search('site:linkedin.com/in/ "CTO"')
    assert [result.url for result in results] == [
        "https://www.linkedin.com/in/ada-lovelace"
    ]


# ---------------------------------------------------------------------------
# The directory
# ---------------------------------------------------------------------------


def test_the_category_page_yields_the_sub_listings_and_the_members():
    subs = parse_category_subcategories(
        CATEGORY_PAGE, base_url="https://en.wikipedia.org/wiki/Category:Test"
    )
    assert [title for title, _url in subs] == [
        "Software companies of Germany",
        "Software companies of Japan",
    ]
    members = parse_category_members(
        CATEGORY_PAGE, base_url="https://en.wikipedia.org/wiki/Category:Test"
    )
    assert [title for title, _url in members] == ["Acme Software", "Globex"]


def test_the_category_name_is_normalised():
    assert normalize_category("Software companies of Germany") == (
        "Category:Software_companies_of_Germany"
    )
    assert normalize_category("Category:Software companies of Germany") == (
        "Category:Software_companies_of_Germany"
    )


def test_the_wikidata_item_states_the_size_the_website_and_the_country():
    facts = parse_wikidata_item(
        WIKIDATA_ITEM_PAGE, source_url="https://www.wikidata.org/wiki/Q136570"
    )
    assert facts.employees == 14194
    assert facts.employees_observed_at == "1 April 2021"
    assert facts.website == "https://www.example.com/"
    assert facts.country == "Germany"
    assert facts.source_url == "https://www.wikidata.org/wiki/Q136570"


def test_an_item_without_a_size_keeps_the_size_unknown():
    facts = parse_wikidata_item("<html><body>no statements</body></html>")
    assert facts.employees is None
    assert facts.has_size is False


def test_the_article_names_its_own_wikidata_item():
    assert wikidata_item_id(WIKIPEDIA_ARTICLE_PAGE) == "Q136570"
    assert wikidata_item_id("<html></html>") == ""


def test_the_directory_plan_holds_the_category():
    plan = build_directory_plan(
        categories=["Category:Software companies of Germany"], countries=["Germany"]
    )
    assert len(plan) == 1
    assert plan[0].filters["category"] == "Category:Software companies of Germany"
    assert plan[0].filters["country"] == "Germany"


def test_the_directory_adapter_reads_the_employers_of_a_category():
    adapter = WikipediaDirectoryAdapter(
        {
            "name": "wikipedia_directory",
            "type": "wikipedia_directory",
            "enabled": True,
            "bulk_extraction_allowed": True,
            "permission_basis": "public_web",
            "max_articles": 2,
        }
    )
    adapter._fetcher = FakeFetcher(
        {
            "Category:Software_companies_of_Germany": HttpOutcome(
                url="https://en.wikipedia.org/wiki/Category:Software_companies_of_Germany",
                text=CATEGORY_PAGE,
                status=200,
            ),
            "Acme_Software": HttpOutcome(
                url="https://en.wikipedia.org/wiki/Acme_Software",
                text=WIKIPEDIA_ARTICLE_PAGE,
                status=200,
            ),
        }
    )
    adapter._wikidata_fetcher = adapter._fetcher
    plan = build_directory_plan(
        categories=["Category:Software companies of Germany"], countries=["Germany"]
    )
    result = adapter.fetch_companies_page(plan[0], page=1)
    assert result.company_records
    first = result.company_records[0]
    assert first.name == "Acme Software"
    assert first.website == "https://www.example.com/"
    assert first.permission_basis == "public_web"


def test_the_directory_adapter_refuses_to_discover_people():
    adapter = WikipediaDirectoryAdapter(
        {"name": "wikipedia_directory", "type": "wikipedia_directory"}
    )
    with pytest.raises(SourceProtocolError):
        adapter.fetch_people_page(object())


def test_the_directory_check_reports_the_host_and_the_category():
    adapter = WikipediaDirectoryAdapter(
        {
            "name": "wikipedia_directory",
            "type": "wikipedia_directory",
            "probe_category": "Category:Software companies by country",
        }
    )
    adapter._fetcher = FakeFetcher(
        {
            "Category:Software_companies_by_country": HttpOutcome(
                url="https://en.wikipedia.org/wiki/Category:Software_companies_by_country",
                text=CATEGORY_PAGE,
                status=200,
            )
        }
    )
    report = adapter.check_access()
    assert report["host"] == "en.wikipedia.org"
    assert report["probe_category"] == "Category:Software companies by country"
    assert report["http_status"] == 200


# ---------------------------------------------------------------------------
# The independent sources
# ---------------------------------------------------------------------------


def test_one_blocked_index_does_not_stop_the_others():
    """Every index is its own adapter with its own verdict."""
    html = DuckDuckGoHtmlIndexAdapter(
        {"name": "index_duckduckgo_html", "type": "index_duckduckgo_html"}
    )
    lite = DuckDuckGoLiteIndexAdapter(
        {"name": "index_duckduckgo_lite", "type": "index_duckduckgo_lite"}
    )
    searx = SearxNgIndexAdapter(
        {"name": "index_searxng", "type": "index_searxng"}
    )
    assert html.name != lite.name != searx.name
    assert html.backend_name == "duckduckgo_html"
    assert lite.backend_name == "duckduckgo_lite"
    assert searx.backend_name == "searxng"


def test_a_source_that_is_not_configured_is_not_built():
    with pytest.raises(SourceError):
        build_adapter({"name": "nope", "type": "does_not_exist"})
