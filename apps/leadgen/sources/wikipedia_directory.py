"""The company directory: Wikipedia category listings of employers.

Why this source exists
----------------------

The people channels (a public search index, a company's own team page)
need a list of employers to work with.  Hand-written lists do not scale
and do not cover the world.  **Wikipedia category pages** do: the
category tree of software companies lists an industry *by country*, and
every country listing names the employers of that industry.

The published access rules allow it: ``en.wikipedia.org``'s
``robots.txt`` disallows ``/w/``, ``/api/`` and ``/wiki/Special:`` -
the ``/wiki/Category:...`` and ``/wiki/<Article>`` paths are permitted.
The adapter therefore reads:

* the **category page** - the companies of one industry and country;
* each **article page** - the employer's own website, its headquarters
  and, when the article links one, its Wikidata item;
* the **Wikidata item page** - the employee count, the official website
  and the country of the employer.

Every fact is recorded with the URL it was observed at, so the evidence
is auditable and the observation time is known.

What this source never does
----------------------------

* it never fetches a LinkedIn page (it does not produce people at all);
* it never guesses an employer that a category does not list;
* it never reads an article that the category does not link.
"""

from __future__ import annotations

import logging
from typing import Any

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RawCompanyRecord,
    SourceBlockedError,
    SourceCapabilities,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
    utcnow,
)
from apps.leadgen.sources.web_toolkit import (
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    DomainThrottle,
    HttpFetcher,
    RobotsGuard,
    parse_wikipedia_infobox,
)
from apps.leadgen.sources.wikipedia import (
    category_url,
    parse_category_members,
    parse_category_subcategories,
    parse_wikidata_item,
    wikidata_item_id,
)


logger = logging.getLogger(__name__)

#: The base of the permitted public article host.
DEFAULT_WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/"

#: The base of the permitted public item host.
DEFAULT_WIKIDATA_URL = "https://www.wikidata.org/wiki/"

#: A conservative rate for the shared article host.
DEFAULT_WIKIPEDIA_MIN_INTERVAL = 2.0


class WikipediaDirectoryAdapter(ContactSourceAdapter):
    """Discover employers from the permitted public category listings."""

    name = "wikipedia_directory"
    type = "wikipedia_directory"
    dialect = "plain"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=True,
        manual_import_required=False,
        supports_pagination=True,
        requires_credentials=False,
        supports_native_filters=False,
        notes=(
            "Public category listings of employers (robots-permitted "
            "encyclopedic pages).  Employers only - no person data, no "
            "profile page is ever fetched."
        ),
    )

    def __init__(self, source_config: dict | None = None, *, policy=None, fetcher=None):
        super().__init__(source_config, policy=policy)
        self.user_agent = str(self.source_config.get("user_agent") or DEFAULT_USER_AGENT)
        self.timeout = float(self.source_config.get("timeout", DEFAULT_TIMEOUT))
        self.min_interval = float(
            self.source_config.get("min_interval", DEFAULT_WIKIPEDIA_MIN_INTERVAL)
        )
        self.wikipedia_url = str(
            self.source_config.get("wikipedia_url") or DEFAULT_WIKIPEDIA_URL
        )
        self.wikidata_url = str(
            self.source_config.get("wikidata_url") or DEFAULT_WIKIDATA_URL
        )
        self.use_wikidata = bool(self.source_config.get("use_wikidata", True))
        self.max_articles = max(1, int(self.source_config.get("max_articles", 40)))
        self.throttle = DomainThrottle(min_interval=self.min_interval)
        self.robots = RobotsGuard(user_agent=self.user_agent, timeout=self.timeout)
        self._fetcher = fetcher
        self._wikidata_fetcher: HttpFetcher | None = None
        self.metrics: dict[str, int] = {}
        #: The expansion state of a directory category (which
        #: sub-listing is next) - the walk is resumable.
        self._expansions: dict[str, dict] = {}

    # -- infrastructure --------------------------------------------------
    @property
    def fetcher(self) -> HttpFetcher:
        if self._fetcher is None:
            self._fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=self.throttle,
                robots=self.robots,
            )
        return self._fetcher

    @property
    def wikidata_fetcher(self) -> HttpFetcher:
        """A client with its own allowance for the public item host."""
        if self._wikidata_fetcher is None:
            self._wikidata_fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=DomainThrottle(min_interval=self.min_interval),
                robots=self.robots,
            )
        return self._wikidata_fetcher

    @property
    def requests_made(self) -> int:  # type: ignore[override]
        return self.fetcher.requests_made + self.wikidata_fetcher.requests_made

    @property
    def per_page(self) -> int:
        return self.max_articles

    @property
    def permission_basis(self) -> str:
        return str(self.source_config.get("permission_basis", "public_web"))

    # -- capability check -------------------------------------------------
    def check_access_local(self) -> dict[str, Any]:
        report = super().check_access_local()
        report.update(
            {
                "wikipedia_url": self.wikipedia_url,
                "wikidata_url": self.wikidata_url,
                "host": "en.wikipedia.org",
                "user_agent": self.user_agent,
                "min_interval_seconds": self.min_interval,
                "requires_credentials": False,
                "authenticated": True,
            }
        )
        return report

    def check_access(self) -> dict[str, Any]:
        """Probe the public article host with one category listing."""
        report = self.check_access_local()
        category = str(
            self.source_config.get("probe_category") or "Category:Software companies by country"
        )
        url = category_url(self.wikipedia_url, category)
        allowed, reason = self.robots.allowed(url)
        if not allowed:
            raise SourceBlockedError(
                f"the public article host does not permit {url}: {reason}",
                host="en.wikipedia.org",
                status=0,
                category="robots_disallow",
            )
        try:
            outcome = self.fetcher.get(url)
        except UnauthorizedAccessError as exc:
            raise SourceBlockedError(
                f"the public article host refused the request: {exc}",
                host="en.wikipedia.org",
                status=403,
                category="http_403",
            ) from exc
        members = parse_category_members(outcome.text, base_url=outcome.final_url or url)
        report.update(
            {
                "index_status": "available",
                "probe_category": category,
                "probe_members": len(members),
                "robots": "allowed by robots.txt",
                "http_status": outcome.status,
                "failure_category": "",
            }
        )
        return report

    # -- execution --------------------------------------------------------
    def build_search_query(self, query: Any) -> str:
        """The registry text of a directory entry: the category it reads."""
        filters = getattr(query, "filters", None) or {}
        return str(filters.get("category") or getattr(query, "title_group", ("",))[0])

    def supports_query(self, query: Any) -> bool:
        filters = getattr(query, "filters", None) or {}
        return bool(filters.get("category"))

    def fetch_companies_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """Read one page of the employers a category lists."""
        self.assert_can_execute()
        filters = getattr(query, "filters", None) or {}
        category = str(filters.get("category") or "")
        if not category:
            raise SourceProtocolError("the directory entry names no category")
        url = category_url(self.wikipedia_url, category)
        try:
            outcome = self.fetcher.get(url)
        except UnauthorizedAccessError:
            raise
        members = [
            (title, url, "") for title, url in parse_category_members(
                outcome.text, base_url=outcome.final_url or url
            )
        ]
        self._bump("category_pages")
        self._bump("listed_companies", len(members))
        # The categories are paginated by *window*: the first page reads
        # the first ``max_articles`` employers of the listing, the next
        # page the next window.
        start = (page - 1) * self.max_articles
        window_end = start + self.max_articles
        expanded = False
        if not members:
            # A directory category (for example "software companies by
            # country") usually lists *sub-listings* instead of
            # companies.  The sub-listings are followed - they are the
            # country and industry listings of the same tree.
            subcategories = parse_category_subcategories(
                outcome.text, base_url=outcome.final_url or url
            )
            members = self._members_of_subcategories(
                subcategories, query=query, needed=window_end
            )
            expanded = True
            self._bump("expanded_categories", len(subcategories))
        if not members:
            return FetchResult(
                company_records=[],
                pages_fetched=1,
                done=True,
                checkpoint={"page": page + 1, "category": category, "members": 0},
            )

        window = members[start:window_end]
        records: list[RawCompanyRecord] = []
        for title, article, country in window:
            record = self._company_record(
                title, article, query=query, country_hint=country
            )
            if record is not None:
                records.append(record)
                if (
                    record.employee_count_exact is not None
                    or record.employee_count_min is not None
                ):
                    self._bump("verified_company_sizes")
                    self._bump("resolved_companies")
        self._bump("articles_read", len(window))
        exhausted = False
        if expanded:
            state = self._expansions.get(category, {})
            exhausted = bool(state.get("exhausted")) and window_end >= len(members)
        return FetchResult(
            company_records=records,
            pages_fetched=len(window) + 1,
            done=exhausted or window_end >= len(members),
            checkpoint={
                "page": page + 1,
                "category": category,
                "members": len(members),
                "offset": start + len(window),
            },
        )

    def fetch_people_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """The directory lists employers, not people."""
        raise SourceProtocolError(
            f"the source '{self.name}' discovers employers, not people"
        )

    def _members_of_subcategories(
        self,
        subcategories: list[tuple[str, str]],
        *,
        query: Any,
        needed: int = 0,
    ) -> list[tuple[str, str, str]]:
        """The employers listed by the sub-listings of a directory category.

        The sub-listings are read in order and the walk stops as soon as
        the requested window is covered, so a run never walks an unbounded
        part of the category tree.  The state (which sub-listing is next
        and what was already collected) is kept in the adapter, so the
        next page continues where this one stopped instead of repeating
        it.
        """
        filters = getattr(query, "filters", None) or {}
        wanted_country = str(filters.get("country") or "").strip().casefold()
        category = str(filters.get("category") or "")
        state = self._expansions.setdefault(
            category,
            {"sub_index": 0, "members": [], "subcategories": list(subcategories)},
        )
        if state["subcategories"] != list(subcategories):
            # The listing changed between two pages: start over.
            state["sub_index"] = 0
            state["members"] = []
            state["subcategories"] = list(subcategories)
        members: list[tuple[str, str, str]] = list(state["members"])
        seen = {url for _title, url, _country in members}
        limit = int(filters.get("max_articles", self.max_articles) or self.max_articles)
        target = max(limit, int(needed or 0))
        while state["sub_index"] < len(subcategories) and len(members) < target:
            title, url = subcategories[state["sub_index"]]
            state["sub_index"] += 1
            if wanted_country and wanted_country not in title.casefold():
                # The operator asked for one country: only its listing
                # is read.
                continue
            try:
                outcome = self.fetcher.get(url)
            except (SourceProtocolError, UnauthorizedAccessError, SourceBlockedError):
                continue
            except SourceError:
                continue
            self._bump("category_pages")
            country = _country_from_category(title)
            for member_title, member_url in parse_category_members(
                outcome.text, base_url=outcome.final_url or url
            ):
                if member_url in seen:
                    continue
                seen.add(member_url)
                members.append((member_title, member_url, country))
        state["members"] = members
        state["exhausted"] = state["sub_index"] >= len(subcategories)
        return members

    def enrich_person(self, person_id: str):
        return None

    # -- company facts ----------------------------------------------------
    def _company_record(
        self, title: str, article: str, *, query: Any, country_hint: str = ""
    ) -> RawCompanyRecord | None:
        """Read one employer's public facts from its article (and item)."""
        try:
            outcome = self.fetcher.get(article)
        except (SourceProtocolError, UnauthorizedAccessError, SourceBlockedError):
            return None
        except SourceError:
            return None
        facts = parse_wikipedia_infobox(
            outcome.text, source_url=outcome.final_url or article
        )
        country = facts.country
        website = facts.website
        employee_count = facts.employee_count_exact
        employee_count_min = facts.employee_count_min
        employee_count_max = facts.employee_count_max
        size_source = facts.employee_count_source
        industry = facts.industry
        raw: dict = {"channel": "wikipedia_article", "article": outcome.final_url or article}

        if self.use_wikidata:
            item_id = wikidata_item_id(outcome.text)
            if item_id:
                raw["wikidata_item"] = item_id
                item_facts = self._wikidata_facts(item_id)
                if item_facts is not None:
                    if employee_count is None and item_facts.employees is not None:
                        employee_count = item_facts.employees
                        size_source = item_facts.source_url
                    if not website and item_facts.website:
                        website = item_facts.website
                    if not country and item_facts.country:
                        country = item_facts.country
                    if not industry and item_facts.industry:
                        industry = item_facts.industry

        filters = getattr(query, "filters", None) or {}
        domain = ""
        if website:
            from apps.leadgen.sources.web_toolkit import _domain_of

            domain = _domain_of(website)
        return RawCompanyRecord(
            source_name=self.name,
            source_record_id=outcome.final_url or article,
            name=title,
            website=website or "",
            domain=domain,
            linkedin_url="",
            industry=industry or "",
            employee_count_exact=employee_count,
            employee_count_min=employee_count_min,
            employee_count_max=employee_count_max,
            employee_count_source=size_source or "",
            country=country
            or country_hint
            or str(filters.get("country") or ""),
            region=str(filters.get("region") or ""),
            permission_basis=self.permission_basis,
            source_url=outcome.final_url or article,
            observed_at=utcnow(),
            raw=raw,
        )

    def _wikidata_facts(self, item_id: str):
        url = f"{self.wikidata_url}{item_id}"
        try:
            outcome = self.wikidata_fetcher.get(url)
        except (SourceProtocolError, UnauthorizedAccessError, SourceBlockedError):
            return None
        except SourceError:
            return None
        facts = parse_wikidata_item(outcome.text, source_url=outcome.final_url or url)
        self._bump("wikidata_items", 1)
        return facts

    # -- metrics ----------------------------------------------------------
    def _bump(self, key: str, amount: int = 1) -> None:
        self.metrics[key] = self.metrics.get(key, 0) + amount

    def metrics_snapshot(self) -> dict[str, int]:
        snapshot = dict(self.metrics)
        snapshot.setdefault("requests", self.requests_made)
        return snapshot


def _country_from_category(title: str) -> str:
    """The country a country listing names ("Software companies of X")."""
    text = (title or "").strip()
    if " of " not in text:
        return ""
    country = text.rsplit(" of ", 1)[1].strip()
    if country.startswith("the "):
        country = country[4:].strip()
    return country


def build_directory_plan(
    *,
    categories: list[str],
    countries: list[str] | None = None,
    region_of: dict[str, str] | None = None,
    max_queries: int | None = None,
) -> list:
    """Build the directory plan: one entry per category listing."""
    from apps.leadgen.queries import QueryPlanEntry

    region_of = region_of or {}
    entries = []
    for category in categories:
        country = ""
        for name in countries or []:
            if name.casefold() in category.casefold():
                country = name
                break
        entry = QueryPlanEntry(
            persona="company_discovery",
            title_group=(category,),
            country=country or None,
            region=region_of.get(country) if country else None,
            dialect="plain",
        )
        entry.filters = {
            "category": category,
            "country": country,
            "region": region_of.get(country, "") if country else "",
        }
        entry.dimensions = ("category",)
        entries.append(entry)
        if max_queries is not None and len(entries) >= max_queries:
            break
    return entries
