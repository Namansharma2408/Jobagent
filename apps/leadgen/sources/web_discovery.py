"""Web discovery: publicly indexed professional profile URLs.

Why this source exists
----------------------

The lead-discovery subsystem needs *many* hiring decision-makers across
the world, with the professional facts that let an operator recognise
them (name, title, employer).  A paid people-data provider is not an
option for this project, so the facts are collected from **public web
pages that are permitted for automated access**.

Two discovery channels are implemented here, and both obey the same
rules:

``search_index``
    A public web search index (DuckDuckGo's no-JavaScript endpoint by
    default, a self-hosted SearxNG optionally).  The index returns the
    publicly visible result title and snippet of a profile page; those
    two strings are the *only* source of professional facts.  The
    profile page itself is never requested - LinkedIn is never fetched.

``company_site``
    A company's **own public website** (its team / about / leadership
    page).  Many companies publish their people's names, roles and
    LinkedIn profile links themselves.  That page is a public page of
    the company, it is fetched with the company's own robots directives
    respected, and the LinkedIn URL is used exactly as published.

Compliance contract
-------------------

* **robots.txt is read at runtime** for every host before the first
  request.  A path that the directives disallow is never fetched; the
  source is reported as *blocked* with the reason.
* **No login, no session cookie, no credential, no CAPTCHA handling.**
* **No identity, proxy or account rotation** and no search-limit
  bypass.  A source that answers "no" is reported as blocked and the
  run moves on (or stops); it is never coaxed.
* **No email addresses and no phone numbers** are collected or stored.
* **Conservative per-host request rate** with bounded retries and
  exponential backoff for transient failures only.
* **Permanent access restrictions are never retried.**  A *soft*
  refusal (the index's own access-protection page) is retried with a
  bounded backoff and, when it persists, reported as blocked - the
  announced identity is never changed to get a different answer.
* Only what the permitted page actually exposes is recorded.  A profile
  URL without a verifiable name or employer stays a *candidate* that
  needs review; nothing is invented.

The transport, the robots enforcement and the parsers live in
:mod:`apps.leadgen.sources.web_toolkit`; the search-index backends live
in :mod:`apps.leadgen.sources.public_indexes`.  Each of them can also
be used as an **independent source** (see the registry), so one index
that refuses automated access never stops the others.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urljoin, urlparse

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RawCompanyRecord,
    RawContactRecord,
    SourceAccessDeniedError,
    SourceBlockedError,
    SourceCapabilities,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
    utcnow,
)
from apps.leadgen.sources.public_indexes import (
    BACKENDS,
    DuckDuckGoHtmlBackend,
    IndexBackend,
    OperatorHtmlBackend,
)
from apps.leadgen.sources.web_toolkit import (
    CONVENTIONAL_TEAM_PATHS,
    DEFAULT_MAX_PAGES,
    DEFAULT_MIN_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    DEFAULT_WIKIPEDIA_MIN_INTERVAL,
    DEFAULT_WIKIPEDIA_URL,
    TEAM_PATH_HINTS,
    CompanyFacts,
    DomainThrottle,
    HttpFetcher,
    HttpOutcome,
    IndexedResult,
    ProfileFacts,
    RobotsGuard,
    _looks_like_job_title,
    _looks_like_person_name,
    domain_of,
    normalize_profile_candidate,
    parse_employee_count,
    parse_index_results,
    parse_profile_facts,
    parse_wikipedia_infobox,
    parse_website_employee_statement,
    record_from_result,
    registrable_domain,
    count_relevant_roles,
    unique_profile_urls,
)
from apps.leadgen.sources.wikipedia import parse_wikidata_item, wikidata_item_id


logger = logging.getLogger(__name__)


#: The names this module re-exports for the callers (and the tests) that
#: import the shared web toolkit from here.
__all__ = [
    "WebDiscoveryAdapter",
    "DuckDuckGoHtmlBackend",
    "OperatorHtmlBackend",
    "HttpOutcome",
    "IndexedResult",
    "ProfileFacts",
    "RobotsGuard",
    "HttpFetcher",
    "DomainThrottle",
    "normalize_profile_candidate",
    "parse_index_results",
    "parse_profile_facts",
    "parse_employee_count",
    "parse_wikipedia_infobox",
    "parse_website_employee_statement",
    "unique_profile_urls",
    "record_from_result",
]


class WebDiscoveryAdapter(ContactSourceAdapter):
    """Discover professional profile URLs from permitted public pages."""

    name = "web_discovery"
    type = "web_discovery"
    dialect = "web"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=True,
        manual_import_required=False,
        supports_pagination=True,
        requires_credentials=False,
        supports_native_filters=False,
        notes=(
            "Public web discovery: a robots-permitted public search index "
            "and company-owned team pages.  No login, no credential, no "
            "email or phone collection.  A source that refuses automated "
            "access is reported as blocked."
        ),
    )

    def __init__(self, source_config: dict | None = None, *, policy=None, fetcher=None):
        super().__init__(source_config, policy=policy)
        self.user_agent = str(self.source_config.get("user_agent") or DEFAULT_USER_AGENT)
        self.timeout = float(self.source_config.get("timeout", DEFAULT_TIMEOUT))
        self.min_interval = float(
            self.source_config.get("min_interval", DEFAULT_MIN_INTERVAL)
        )
        self.max_pages = max(1, int(self.source_config.get("max_pages", DEFAULT_MAX_PAGES)))
        self.wikipedia_min_interval = float(
            self.source_config.get("wikipedia_min_interval", DEFAULT_WIKIPEDIA_MIN_INTERVAL)
        )
        self.protection_attempts = max(
            1, int(self.source_config.get("protection_attempts", 3))
        )
        self.protection_backoff_base = float(
            self.source_config.get("protection_backoff_base", 25.0)
        )
        self.protection_max_backoff = float(
            self.source_config.get("protection_max_backoff", 180.0)
        )
        self.protection_limit = max(
            1, int(self.source_config.get("protection_limit", 5))
        )
        self.throttle = DomainThrottle(min_interval=self.min_interval)
        #: The company-site channel talks to *one* company's own host at
        #: a time.  It keeps its own (still conservative) allowance so
        #: that walking a company's own pages does not slow the run
        #: down to the rate of the shared search index.
        self.company_site_min_interval = float(
            self.source_config.get("company_site_min_interval", 2.0)
        )
        self.company_throttle = DomainThrottle(
            min_interval=self.company_site_min_interval
        )
        self.wikipedia_throttle = DomainThrottle(
            min_interval=self.wikipedia_min_interval
        )
        self.robots = RobotsGuard(user_agent=self.user_agent, timeout=self.timeout)
        self._fetcher = fetcher
        self._company_fetcher: HttpFetcher | None = None
        self._wikipedia_fetcher: HttpFetcher | None = None
        self._wikidata_fetcher: HttpFetcher | None = None
        self.index_name = str(self.source_config.get("index") or "duckduckgo_html")
        self.index_url = str(self.source_config.get("index_url") or "")
        self.index_params = dict(self.source_config.get("index_params") or {})
        self.wikipedia_url = str(
            self.source_config.get("wikipedia_url") or DEFAULT_WIKIPEDIA_URL
        )
        self.wikidata_url = str(
            self.source_config.get("wikidata_url") or "https://www.wikidata.org/wiki/"
        )
        self.use_wikidata = bool(self.source_config.get("use_wikidata", True))
        self.company_site_paths = tuple(
            self.source_config.get("company_site_paths") or TEAM_PATH_HINTS
        )
        self.requested_urls: list[str] = []
        self._website_cache: dict[str, str] = {}
        self._company_facts_cache: dict[str, CompanyFacts | None] = {}
        #: The crawl state of every company the company-site channel
        #: visits (the walk is bounded and resumable).
        self._company_crawls: dict[str, dict] = {}
        #: Consecutive protected queries - the source gives up when they
        #: persist (and reports itself as blocked).
        self.protected_queries = 0
        self.metrics: dict[str, int] = {}
        #: The profile URLs this source has seen (canonical, lower case).
        self.seen_profiles: set[str] = set()

    # -- infrastructure --------------------------------------------------
    @property
    def fetcher(self) -> HttpFetcher:
        if self._fetcher is None:
            self._fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=self.throttle,
                robots=self.robots,
                protection_attempts=self.protection_attempts,
                protection_backoff_base=self.protection_backoff_base,
                protection_max_backoff=self.protection_max_backoff,
            )
        return self._fetcher

    @property
    def company_fetcher(self) -> HttpFetcher:
        """A client with the company-site allowance."""
        if self._company_fetcher is None:
            self._company_fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=self.company_throttle,
                robots=self.robots,
            )
        return self._company_fetcher

    @property
    def requests_made(self) -> int:  # type: ignore[override]
        return (
            self.fetcher.requests_made
            + self.company_fetcher.requests_made
            + self.wikipedia_fetcher.requests_made
            + self.wikidata_fetcher.requests_made
        )

    @property
    def wikipedia_fetcher(self) -> HttpFetcher:
        """A client with its own (slower) rate for the public article host."""
        if self._wikipedia_fetcher is None:
            self._wikipedia_fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=self.wikipedia_throttle,
                robots=self.robots,
            )
        return self._wikipedia_fetcher

    @property
    def wikidata_fetcher(self) -> HttpFetcher:
        """A client with its own rate for the public item host."""
        if self._wikidata_fetcher is None:
            self._wikidata_fetcher = HttpFetcher(
                user_agent=self.user_agent,
                timeout=self.timeout,
                throttle=DomainThrottle(min_interval=self.wikipedia_min_interval),
                robots=self.robots,
            )
        return self._wikidata_fetcher

    @property
    def per_page(self) -> int:
        return 30

    def page_size_for(self, query: Any) -> int:
        """One "page" of the company channel is one public document.

        The company channel walks a list of candidate team pages, so a
        page that holds no new record is the end of the list - not the
        end of the company.
        """
        filters = getattr(query, "filters", None) or {}
        if filters.get("channel") == "company_site":
            return 1
        return self.per_page

    @property
    def permission_basis(self) -> str:
        return str(self.source_config.get("permission_basis", "public_web"))

    # -- capability check -------------------------------------------------
    def check_access_local(self) -> dict[str, Any]:
        report = super().check_access_local()
        report.update(
            {
                "index": self.index_name,
                "index_url": self.index_url or self._default_index_url(),
                "host": urlparse(self.index_url or self._default_index_url()).netloc,
                "user_agent": self.user_agent,
                "min_interval_seconds": self.min_interval,
                "timeout_seconds": self.timeout,
                "requires_credentials": False,
                "authenticated": True,
            }
        )
        return report

    def _default_index_url(self) -> str:
        factory = BACKENDS.get(self.index_name)
        if factory is None:
            return ""
        return getattr(factory, "default_url", "") if factory else ""

    def check_access(self) -> dict[str, Any]:
        """Probe the configured index and report what is usable.

        The probe is a single, minimal query.  When the index refuses
        automated access the source is reported as *blocked* - the check
        fails loudly instead of letting the run start against a source
        that will not answer.  The reported facts are the observed
        ones: the HTTP status, the hostname and the failure category.
        """
        report = self.check_access_local()
        backend = self._backend()
        query = str(self.source_config.get("probe_query") or 'site:linkedin.com/in/ "CTO"')
        try:
            # The probe is a diagnostic: it does not retry, so the
            # check answers fast and states the refusal as it is.
            results = backend.search(query, protection_attempts=1)
        except SourceAccessDeniedError as exc:
            raise SourceBlockedError(
                f"the index '{self.index_name}' refused automated access: {exc}",
                host=exc.host or backend.host(),
                status=exc.status,
                category=exc.category,
            ) from exc
        except UnauthorizedAccessError as exc:
            raise SourceBlockedError(
                f"the index '{self.index_name}' refused the request: {exc}",
                host=backend.host(),
                status=403,
                category="http_403",
            ) from exc
        report.update(
            {
                "index_status": "available",
                "probe_results": len(results),
                "probe_query": query,
                "robots": (
                    "not applicable (operator-assisted pages)"
                    if self.index_name == "operator_html"
                    else "allowed by robots.txt"
                ),
                "failure_category": "",
                "channels": self._channel_report(),
            }
        )
        return report

    def _channel_report(self) -> dict[str, str]:
        if self.index_name == "operator_html":
            return {
                "search_index": "operator-assisted (saved result pages)",
                "company_site": "available",
            }
        allowed, reason = self.robots.allowed(self.index_url or self._default_index_url())
        return {
            "search_index": "available" if allowed else f"blocked: {reason}",
            "company_site": "available" if allowed else f"blocked: {reason}",
        }

    def _probe_query(self) -> str:
        return str(self.source_config.get("probe_query") or 'site:linkedin.com/in/ "CTO"')

    def _backend(self) -> IndexBackend:
        factory = BACKENDS.get(self.index_name)
        if factory is None:
            raise SourceError(
                f"unknown index '{self.index_name}' "
                f"(known: {', '.join(sorted(BACKENDS))})"
            )
        base_url = self.index_url or getattr(factory, "default_url", "")
        if not base_url:
            base_url = _DEFAULT_INDEX_URLS.get(self.index_name, "")
        return factory(self.fetcher, base_url=base_url, params=self.index_params)

    # -- query rendering --------------------------------------------------
    def build_search_query(self, query: Any) -> str:
        """Render the plan entry as the text that identifies the work.

        The search-index channel renders a site-restricted search query;
        the company-site channel renders the description of the company
        whose public team page is harvested.
        """
        from apps.leadgen.queries import render_query

        return render_query(query)

    def supports_query(self, query: Any) -> bool:
        filters = getattr(query, "filters", None) or {}
        if filters.get("channel") == "company_site":
            return bool(filters.get("company_name"))
        return bool(getattr(query, "title_group", None))

    # -- fetching ---------------------------------------------------------
    def fetch_people_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """Fetch one page of profile URLs for a planned query."""
        self.assert_can_execute()
        filters = getattr(query, "filters", None) or {}
        if filters.get("channel") == "company_site":
            return self._fetch_company_site_page(query, page=page)

        search_text = self.build_search_query(query)
        if not search_text:
            raise SourceProtocolError("the query has no searchable text")
        backend = self._backend()
        try:
            results = backend.search(search_text, page=page)
        except SourceAccessDeniedError as exc:
            self.protected_queries += 1
            self._bump("protected_queries")
            if self.protected_queries >= self.protection_limit:
                raise SourceBlockedError(
                    f"the index '{self.index_name}' refused automated access "
                    f"{self.protected_queries} times in a row (last: {exc})",
                    host=exc.host or backend.host(),
                    status=exc.status,
                    category=exc.category,
                ) from exc
            raise
        self.protected_queries = 0
        records = [
            record_from_result(
                result,
                source_name=self.name,
                permission_basis=self.permission_basis,
                query_text=search_text,
            )
            for result in results
        ]
        self._bump("raw_urls", len(results))
        self._bump("valid_linkedin_urls", len(records))
        self._bump("named_profiles", sum(1 for record in records if record.full_name))
        self._bump("relevant_roles", count_relevant_roles(records))
        for record in records:
            self.seen_profiles.add((record.profile_url or "").lower())
        # The counter holds the *total* of the run; the ledger stores
        # the difference to the previous execution.
        self.metrics["unique_profiles"] = len(self.seen_profiles)
        self._bump("pages", 1)
        return FetchResult(
            records=records,
            pages_fetched=1,
            checkpoint={
                "page": page + 1,
                "channel": "search_index",
                "index": self.index_name,
                "query": search_text,
            },
        )

    def fetch_companies_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """Fetch one page of employer pages for a planned query."""
        self.assert_can_execute()
        search_text = self.build_search_query(query)
        if not search_text:
            raise SourceProtocolError("the query has no searchable text")
        backend = self._backend()
        results = backend.search(search_text, page=page)
        companies = []
        for result in results:
            name = _clean_text(result.title)
            if not name:
                continue
            companies.append(
                RawCompanyRecord(
                    source_name=self.name,
                    source_record_id=result.url,
                    name=name.split(" - ")[0].split(" | ")[0].strip(),
                    linkedin_url=result.url,
                    permission_basis=self.permission_basis,
                    source_url=result.source_page,
                    observed_at=utcnow(),
                    raw={"title": result.title, "snippet": result.snippet},
                )
            )
        return FetchResult(
            company_records=companies,
            pages_fetched=1,
            checkpoint={"page": page + 1, "channel": "search_index"},
        )

    def _fetch_company_site_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """Harvest the profile links a company's own site publishes.

        The company's public pages are fetched with the company's own
        robots directives respected.  Only the links the company
        publishes are used, and the name/role are read from the same
        page.

        The walk is **bounded** (at most ``max_pages`` documents per
        company) and it follows the team's own navigation: a page that
        links further team pages (the engineering team, the executive
        team) contributes those to the queue.  The state lives in the
        adapter, so an interrupted run continues where it stopped.
        """
        self.assert_can_execute()
        filters = getattr(query, "filters", None) or {}
        company_name = str(filters.get("company_name") or "").strip()
        website = str(filters.get("company_website") or "").strip()
        website = website or self._resolve_website(company_name)
        if not website:
            # No website could be established from a permitted public
            # source: there is nothing to fetch, and nothing is guessed.
            return FetchResult(
                records=[],
                pages_fetched=0,
                done=True,
                checkpoint={"page": page + 1, "channel": "company_site", "pages": 0},
            )
        state = self._company_state(company_name, website, filters)
        max_pages = int(filters.get("max_pages", 4) or 4)
        if not state["queue"] or state["processed"] >= max_pages:
            state["finished"] = True
            return FetchResult(
                records=[],
                pages_fetched=0,
                done=True,
                checkpoint={
                    "page": page + 1,
                    "channel": "company_site",
                    "pages": state["processed"],
                },
            )

        url = state["queue"].pop(0)
        state["processed"] += 1
        records: list[RawContactRecord] = []
        try:
            outcome = self.company_fetcher.get(url)
        except SourceProtocolError:
            outcome = None
        except SourceBlockedError:
            outcome = None
        if outcome is not None:
            self.requested_urls.append(url)
            self._bump("pages", 1)
            records.extend(
                self._page_to_contacts(
                    outcome.text,
                    page_url=url,
                    company_name=company_name,
                    query=query,
                )
            )
            self._queue_team_links(outcome.text, page_url=outcome.final_url or url, state=state)
        self._bump("raw_urls", len(records))
        self._bump("valid_linkedin_urls", len(records))
        self._bump("named_profiles", sum(1 for record in records if record.full_name))
        self._bump("relevant_roles", count_relevant_roles(records))
        for record in records:
            self.seen_profiles.add((record.profile_url or "").lower())
        # The counter holds the *total* of the run; the ledger stores
        # the difference to the previous execution.
        self.metrics["unique_profiles"] = len(self.seen_profiles)
        done = not state["queue"] or state["processed"] >= max_pages
        return FetchResult(
            records=records,
            pages_fetched=1 if outcome is not None else 0,
            done=done,
            checkpoint={
                "page": page + 1,
                "channel": "company_site",
                "pages": state["processed"],
                "queued": len(state["queue"]),
            },
        )

    def _company_state(self, company_name: str, website: str, filters: dict) -> dict:
        """The crawl state of one company (created on the first visit)."""
        key = company_name or website
        state = self._company_crawls.get(key)
        if state is not None:
            return state
        explicit = filters.get("team_pages")
        if explicit:
            queue = [str(item) for item in explicit]
        else:
            queue = self._company_site_pages(website, filters)
        state = {"queue": list(queue), "processed": 0, "finished": False}
        self._company_crawls[key] = state
        return state

    def _queue_team_links(self, html: str, *, page_url: str, state: dict) -> None:
        """Add the further team pages a company page links.

        Only links of the company's own site are followed, and only the
        ones that look like a team/leadership listing.
        """
        try:
            from bs4 import BeautifulSoup
        except ImportError:  # pragma: no cover - dependency check
            return
        soup = BeautifulSoup(html, "html.parser")
        site = registrable_domain(domain_of(page_url))
        known = {url for url in state["queue"]}
        known.add(page_url)
        for anchor in soup.find_all("a", href=True):
            if len(state["queue"]) >= 8:
                return
            href = anchor.get("href", "").strip()
            if not href:
                continue
            absolute = urljoin(page_url, href)
            if registrable_domain(domain_of(absolute)) != site:
                continue
            if absolute in known:
                continue
            lowered = urlparse(absolute).path.lower()
            label = _clean_text(anchor.get_text(" ", strip=True)).lower()
            path_match = any(hint in lowered for hint in self.company_site_paths)
            label_match = any(
                word in label for word in ("team", "leadership", "people", "our people")
            )
            if not (path_match or label_match):
                continue
            known.add(absolute)
            state["queue"].append(absolute)

    def _resolve_website(self, company_name: str) -> str:
        """Find the company's own website through its public article.

        The article is a permitted public page and it states the
        website.  Nothing is guessed from the company name, and a name
        that is not a proper company name is never looked up.
        """
        if not company_name or not _is_proper_company_name(company_name):
            return ""
        if company_name in self._website_cache:
            return self._website_cache[company_name]
        url = f"{self.wikipedia_url}{company_name.strip().replace(' ', '_')}"
        website = ""
        try:
            outcome = self.wikipedia_fetcher.get(url)
        except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
            outcome = None
        except SourceError:
            outcome = None
        if outcome is not None:
            facts = parse_wikipedia_infobox(
                outcome.text, source_url=outcome.final_url or url
            )
            website = facts.website
            if not website and self.use_wikidata:
                item_id = wikidata_item_id(outcome.text)
                if item_id:
                    item_facts = self._wikidata_facts(item_id)
                    website = item_facts.website if item_facts else ""
        self._website_cache[company_name] = website
        return website

    def _company_site_pages(
        self, website: str, filters: dict
    ) -> list[str]:
        """The company pages that may carry a team listing.

        The company's own **sitemap** is read first: it is a public
        document of the company and it names every page it publishes,
        so the team page is found without guessing a path.  When there
        is no sitemap, the home page is read (it links the team's own
        pages) and the conventional team paths are used as a fallback.
        Every path is still subject to the company's own robots
        directives.
        """
        explicit = filters.get("team_pages")
        if explicit:
            return [str(item) for item in explicit]
        root = website if "://" in website else f"https://{website}"
        if not root.endswith("/"):
            root += "/"
        limit = int(filters.get("max_pages", 6) or 6)

        sitemap_pages = self._sitemap_team_pages(root, limit=limit)
        if sitemap_pages:
            return sitemap_pages

        pages: list[str] = []
        seen: set[str] = set()
        outcome = None
        try:
            outcome = self.company_fetcher.get(root)
        except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
            outcome = None
        except SourceError:
            outcome = None
        if outcome is not None:
            self.requested_urls.append(outcome.final_url or root)
            try:
                from bs4 import BeautifulSoup
            except ImportError:  # pragma: no cover - dependency check
                return []
            soup = BeautifulSoup(outcome.text, "html.parser")
            base = outcome.final_url or root
            site = registrable_domain(domain_of(root))
            for anchor in soup.find_all("a", href=True):
                href = anchor.get("href", "").strip()
                if not href:
                    continue
                absolute = urljoin(base, href)
                if registrable_domain(domain_of(absolute)) != site:
                    continue
                lowered = urlparse(absolute).path.lower()
                label = _clean_text(anchor.get_text(" ", strip=True)).lower()
                path_match = any(hint in lowered for hint in self.company_site_paths)
                label_match = any(
                    word in label
                    for word in ("team", "about", "leadership", "people", "company")
                )
                if not (path_match or label_match):
                    continue
                if absolute in seen:
                    continue
                seen.add(absolute)
                pages.append(absolute)
        pages.sort(key=_team_page_rank)
        pages = pages[:limit]
        # A company that does not link its team page from the home page
        # still publishes it at a conventional place.
        for path in CONVENTIONAL_TEAM_PATHS:
            if len(pages) >= limit:
                break
            candidate = urljoin(root, path)
            if candidate in seen:
                continue
            seen.add(candidate)
            pages.append(candidate)
        return pages

    def _sitemap_team_pages(self, root: str, *, limit: int) -> list[str]:
        """The team pages the company's own sitemap lists.

        A sitemap is a public document of the company; it is read with
        the same robots rules as every other page.  Only the URLs whose
        path looks like a team listing are used, so the walk stays
        bounded.
        """
        import re as _re

        loc_re = _re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", _re.IGNORECASE)
        candidates: list[str] = []
        seen: set[str] = set()
        site = registrable_domain(domain_of(root))
        for path in ("/sitemap.xml", "/sitemap_index.xml", "/sitemap/sitemap.xml"):
            url = urljoin(root, path)
            try:
                outcome = self.company_fetcher.get(url)
            except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
                continue
            except SourceError:
                continue
            text = outcome.text or ""
            locations = loc_re.findall(text)
            if not locations:
                continue
            self.requested_urls.append(outcome.final_url or url)
            child_sitemaps = [
                item
                for item in locations
                if item.rstrip("/").lower().endswith((".xml", "/sitemap"))
            ]
            if child_sitemaps and len(locations) <= len(child_sitemaps):
                # A sitemap index: read a bounded number of its children.
                for child in child_sitemaps[:3]:
                    try:
                        child_outcome = self.company_fetcher.get(child)
                    except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
                        continue
                    except SourceError:
                        continue
                    for item in loc_re.findall(child_outcome.text or ""):
                        absolute = urljoin(root, item)
                        if absolute in seen:
                            continue
                        seen.add(absolute)
                        candidates.append(absolute)
                continue
            for item in locations:
                absolute = urljoin(root, item)
                if absolute in seen:
                    continue
                seen.add(absolute)
                candidates.append(absolute)
        pages: list[str] = []
        for absolute in candidates:
            if registrable_domain(domain_of(absolute)) != site:
                continue
            lowered = urlparse(absolute).path.lower()
            if not any(hint in lowered for hint in self.company_site_paths):
                continue
            pages.append(absolute)
        # The most likely team page comes first: a page that names the
        # team is worth more than a page that merely mentions "about".
        pages.sort(key=_team_page_rank)
        return pages[:limit]

    def _page_to_contacts(
        self,
        html: str,
        *,
        page_url: str,
        company_name: str,
        query: Any,
    ) -> list[RawContactRecord]:
        """Read the profile links and the names a company page publishes."""
        try:
            from bs4 import BeautifulSoup
        except ImportError:  # pragma: no cover - dependency check
            return []
        soup = BeautifulSoup(html, "html.parser")
        records: list[RawContactRecord] = []
        seen: set[str] = set()
        for anchor in soup.find_all("a", href=True):
            canonical = normalize_profile_candidate(anchor.get("href", ""))
            if not canonical or canonical in seen:
                continue
            name, title = _person_from_anchor(anchor)
            seen.add(canonical)
            records.append(
                RawContactRecord(
                    source_name=self.name,
                    source_record_id=canonical,
                    full_name=name,
                    allow_missing_name=not name,
                    current_job_title=title,
                    profile_url=canonical,
                    current_company_name=company_name,
                    permission_basis=self.permission_basis,
                    source_url=page_url,
                    observed_at=utcnow(),
                    raw={"channel": "company_site", "page": page_url},
                )
            )
        return records

    # -- enrichment --------------------------------------------------------
    def enrich_person(self, person_id: str) -> RawContactRecord | None:
        """Profile pages are never fetched - there is nothing to enrich.

        The facts of a profile come from the index result that exposed
        the profile URL.  Fetching the profile page itself would mean
        requesting a page the operator has no permission for.
        """
        return None

    def enrich_organization(
        self,
        domain: str | None = None,
        *,
        linkedin_url: str | None = None,
        name: str | None = None,
    ) -> RawCompanyRecord | None:
        """Resolve the employee count of an employer from public sources.

        Three permitted sources are used, in order:

        1. the employer's Wikipedia article (its infobox states the
           employee count);
        2. the employer's **Wikidata item** - the item page states the
           employee count, the official website and the country;
        3. the employer's own public page (its own statement about its
           size).

        When none of them states a size, the company keeps an unknown
        size and stays in the review queue - it is never guessed.  The
        evidence URL and the observation time are recorded with it.
        """
        self.assert_can_execute()
        company_name = (name or "").strip()
        facts = self._wikipedia_facts(company_name)
        website_domain = domain or ""
        if facts is not None and not website_domain and facts.website:
            website_domain = facts.domain or domain_of(facts.website)
        website_facts = self._website_facts(website_domain) if website_domain else None
        if facts is None:
            facts = website_facts
        elif website_facts is not None:
            # The company states its own size; the public article states
            # the website and the country.
            if (
                facts.employee_count_exact is None
                and facts.employee_count_min is None
                and website_facts.employee_count_min is not None
            ):
                facts.employee_count_min = website_facts.employee_count_min
                facts.employee_count_max = website_facts.employee_count_max
                facts.employee_count_source = website_facts.employee_count_source
            if not facts.website and website_facts.website:
                facts.website = website_facts.website
                facts.domain = website_facts.domain
        if facts is None:
            return None
        self._bump("resolved_companies", 1)
        if facts.employee_count_exact is not None or facts.employee_count_min is not None:
            self._bump("verified_company_sizes", 1)
        return RawCompanyRecord(
            source_name=self.name,
            source_record_id=facts.source_url or company_name,
            name=company_name or facts.name,
            website=facts.website,
            domain=facts.domain,
            linkedin_url=linkedin_url or "",
            industry=facts.industry,
            employee_count_exact=facts.employee_count_exact,
            employee_count_min=facts.employee_count_min,
            employee_count_max=facts.employee_count_max,
            employee_count_source=facts.employee_count_source,
            country=facts.country,
            region=facts.region,
            permission_basis=self.permission_basis,
            source_url=facts.source_url,
            observed_at=facts.observed_at or utcnow(),
            raw=facts.raw,
        )

    def _wikipedia_facts(self, company_name: str) -> CompanyFacts | None:
        """The public article facts of an employer (size may be unknown).

        The article is also the place where the company's **own website**
        is published; that website is what makes the second size source
        (the company's own statement) reachable.
        """
        if not company_name or not _is_proper_company_name(company_name):
            return None
        if company_name in self._company_facts_cache:
            return self._company_facts_cache[company_name]
        title = company_name.strip().replace(" ", "_")
        url = f"{self.wikipedia_url}{title}"
        try:
            outcome = self.wikipedia_fetcher.get(url)
        except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
            self._company_facts_cache[company_name] = None
            return None
        except SourceError:
            self._company_facts_cache[company_name] = None
            return None
        self.requested_urls.append(outcome.final_url or url)
        facts = parse_wikipedia_infobox(
            outcome.text, source_url=outcome.final_url or url
        )
        raw: dict = {"channel": "wikipedia", "article": outcome.final_url or url}
        if self.use_wikidata:
            item_id = wikidata_item_id(outcome.text)
            if item_id:
                raw["wikidata_item"] = item_id
                item_facts = self._wikidata_facts(item_id)
                if item_facts is not None:
                    if (
                        facts.employee_count_exact is None
                        and facts.employee_count_min is None
                        and item_facts.employees is not None
                    ):
                        facts.employee_count_exact = item_facts.employees
                        facts.employee_count_source = item_facts.source_url
                        raw["employees_observed_at"] = item_facts.employees_observed_at
                    if not facts.website and item_facts.website:
                        facts.website = item_facts.website
                    if not facts.country and item_facts.country:
                        facts.country = item_facts.country
                    if not facts.industry and item_facts.industry:
                        facts.industry = item_facts.industry
        facts.domain = domain_of(facts.website)
        facts.raw = raw
        self._company_facts_cache[company_name] = facts
        return facts

    def _wikidata_facts(self, item_id: str):
        url = f"{self.wikidata_url}{item_id}"
        try:
            outcome = self.wikidata_fetcher.get(url)
        except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
            return None
        except SourceError:
            return None
        facts = parse_wikidata_item(outcome.text, source_url=outcome.final_url or url)
        self._bump("wikidata_items", 1)
        return facts

    def _website_facts(self, domain: str) -> CompanyFacts | None:
        root = domain if "://" in domain else f"https://{domain}"
        if not root.endswith("/"):
            root += "/"
        try:
            outcome = self.fetcher.get(root)
        except (SourceProtocolError, SourceBlockedError, UnauthorizedAccessError):
            return None
        except SourceError:
            return None
        self.requested_urls.append(outcome.final_url or root)
        low, high, _exact = parse_website_employee_statement(outcome.text)
        if low is None or high is None:
            return None
        facts = CompanyFacts(
            website=root,
            domain=domain_of(root),
            employee_count_min=low,
            employee_count_max=high,
            employee_count_source=outcome.final_url or root,
            source_url=outcome.final_url or root,
            observed_at=utcnow(),
        )
        facts.raw = {"channel": "company_website"}
        return facts

    # -- metrics ----------------------------------------------------------
    def _bump(self, key: str, amount: int = 1) -> None:
        self.metrics[key] = self.metrics.get(key, 0) + amount

    def metrics_snapshot(self) -> dict[str, int]:
        snapshot = dict(self.metrics)
        snapshot.setdefault("requests", self.requests_made)
        snapshot.setdefault("pages", 0)
        snapshot.setdefault("unique_profiles", len(self.seen_profiles))
        return snapshot


#: The default endpoint of every index backend.
_DEFAULT_INDEX_URLS: dict[str, str] = {
    "duckduckgo_html": "https://html.duckduckgo.com/html/",
    "duckduckgo_lite": "https://lite.duckduckgo.com/lite/",
    "mwmbl": "https://mwmbl.org/api/v1/search",
    "searxng": "http://localhost:8888/search",
    "operator_html": "",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _clean_text(text: str) -> str:
    return " ".join((text or "").split())


#: How likely a published path is to be the page that lists the people.
#: The lower the number, the more likely the page is the team page.
_TEAM_PAGE_RANKING: tuple[tuple[str, int], ...] = (
    ("/team", 0),
    ("/people", 1),
    ("/leadership", 2),
    ("/management", 3),
    ("/founders", 4),
    ("/executives", 5),
    ("/staff", 6),
    ("/who-we-are", 7),
    ("/meet", 8),
    ("/about", 9),
    ("/company", 10),
    ("/culture", 11),
    ("/careers", 12),
)


def _team_page_rank(url: str) -> tuple[int, str]:
    """The rank of a published path (the most likely team page first)."""
    lowered = (urlparse(url).path or url).lower()
    for hint, rank in _TEAM_PAGE_RANKING:
        if hint in lowered:
            return (rank, lowered)
    return (99, lowered)


def _is_proper_company_name(name: str) -> bool:
    """Whether a name may be looked up in the public article index.

    A public article is only looked up for a **properly written**
    company name.  A slug ("zest-co", "goodwall") would too easily
    resolve to a different entity, and attaching the employee count of
    the wrong company to a record is worse than having no size at all.
    """
    text = (name or "").strip()
    if len(text) < 2 or len(text) > 80:
        return False
    if not any(character.isupper() for character in text):
        return False
    return True


def fold(value: str) -> str:
    """Accent- and case-insensitive comparison key."""
    import unicodedata

    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.casefold()


#: The elements that usually carry a person's name or role on a page.
_LEAF_TAGS = ("span", "div", "p", "h1", "h2", "h3", "h4", "h5", "h6", "a", "strong", "b", "li", "td")


def _leaf_texts(node) -> list[str]:
    """The short texts of the leaf elements inside ``node``."""
    texts: list[str] = []
    for element in node.find_all(_LEAF_TAGS):
        if element.find(_LEAF_TAGS):
            # Not a leaf: its text is the text of its children.
            continue
        text = _clean_text(element.get_text(" ", strip=True))
        if text and len(text) <= 80:
            texts.append(text)
    return texts


def _direct_texts(node) -> list[str]:
    """The text that belongs to ``node`` itself (not to its children).

    A team page very often renders the card as
    ``<p><b><a ...>Name</a></b>, Role</p>``: the role is a text node
    next to the link, not an element of its own.  Without this the role
    would never be read and the record would stay unclassified.
    """
    try:
        strings = node.find_all(string=True, recursive=False)
    except AttributeError:  # pragma: no cover - defensive
        return []
    texts = []
    for item in strings:
        text = _clean_text(str(item))
        if text:
            texts.append(text)
    return texts


def _person_from_anchor(anchor) -> tuple[str, str]:
    """Read the name and the role that belong to a profile link.

    A team page usually renders a card: the person's name, their role
    and the link to the profile.  The card is found by walking up from
    the link until both a name and a role can be read.  The text that
    sits *next to* the link (the role of the card) counts as well.
    When only one of them is visible, the record keeps what the page
    really shows: a profile URL without a name stays a candidate.
    """
    name = ""
    role = ""

    node = anchor
    for _ in range(5):
        if node is None:
            break
        texts = _leaf_texts(node)
        if len(texts) > 40:
            break
        local_name = name
        local_role = role
        for text in texts:
            if not local_name and _looks_like_person_name(text):
                local_name = text
                continue
            if not local_role and text != local_name and _looks_like_job_title(text):
                local_role = text
        # The text next to the link often carries the role.
        for text in _direct_texts(node):
            cleaned = text.strip(" ,;:-–—|&•")
            if not cleaned:
                continue
            if not local_role and _looks_like_job_title(cleaned):
                local_role = cleaned
            elif not local_name and _looks_like_person_name(cleaned):
                local_name = cleaned
        if local_name and local_role:
            return local_name, local_role
        if local_name and not name:
            name = local_name
        if local_role and not role:
            role = local_role
        node = node.parent

    if not name:
        image = anchor.find("img")
        candidates = [
            _clean_text(anchor.get_text(" ", strip=True)),
            _clean_text(image.get("alt") if image is not None else ""),
            _clean_text(anchor.get("title") or ""),
            _clean_text(anchor.get("aria-label") or ""),
        ]
        for candidate in candidates:
            if not candidate or "linkedin" in candidate.lower():
                continue
            if _looks_like_person_name(candidate):
                name = candidate
                break
    return name, role
