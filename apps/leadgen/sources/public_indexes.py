"""Independent adapters for the permitted public search indexes.

Each index is a **separate adapter** with its own capability check, its
own request shape and its own result parser.  A source that refuses
automated collection is reported as *blocked* by that source alone; it
never stops the other sources, and it is never worked around.

Which indexes are supported here
--------------------------------

``duckduckgo_html``
    The no-JavaScript endpoint of DuckDuckGo.  Its ``robots.txt``
    allows every path for every user agent and the endpoint exists for
    clients that cannot run JavaScript.  The index may answer with its
    own access-protection page; that is a *soft* refusal and is handled
    as a bounded, backed-off retry - never as an excuse to change the
    announced identity.

``duckduckgo_lite``
    The lightweight endpoint of the same index.  Different markup, same
    published access rules.

``mwmbl``
    An independent, open search index with **no** ``robots.txt`` at all
    (unrestricted per RFC 9309).  Its index is small and it does not
    understand the ``site:`` operator, so its yield is low - the
    source-yield report states that honestly instead of hiding it.

``searxng``
    A SearxNG instance the operator runs themselves.  Public instances
    answer with a rate limit or a browser check; those are reported as
    blocked, never bypassed.

Indexes whose published rules forbid retrieval (``/search`` disallowed in
``robots.txt``) are deliberately **not** implemented here.  They are
listed in the discovery report as rejected candidates with the reason,
so the decision is visible and auditable.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    SourceAccessDeniedError,
    SourceBlockedError,
    SourceCapabilities,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
)
from apps.leadgen.sources.web_toolkit import (
    DEFAULT_MIN_INTERVAL,
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    DomainThrottle,
    HttpFetcher,
    IndexedResult,
    RobotsGuard,
    count_relevant_roles,
    detect_access_protection,
    normalize_profile_candidate,
    parse_index_results,
    record_from_result,
)


logger = logging.getLogger(__name__)


#: DuckDuckGo's no-JavaScript endpoint (robots.txt allows every path).
DUCKDUCKGO_HTML_URL = "https://html.duckduckgo.com/html/"

#: DuckDuckGo's lightweight endpoint (robots.txt allows every path).
DUCKDUCKGO_LITE_URL = "https://lite.duckduckgo.com/lite/"

#: An independent open index without a robots.txt (unrestricted).
MWMBL_URL = "https://mwmbl.org/api/v1/search"

#: The markers of the access-protection pages of the public indexes.
DUCKDUCKGO_PROTECTION_MARKERS: tuple[str, ...] = (
    "anomaly",
    "bots use duckduckgo",
    "unusual traffic",
)

SEARXNG_PROTECTION_MARKERS: tuple[str, ...] = (
    "captcha",
    "verify your browser",
    "security check",
    "verifying your browser",
)

MWMBL_PROTECTION_MARKERS: tuple[str, ...] = (
    "captcha",
    "verify your browser",
    "security check",
)


class IndexBackend:
    """One public search index: how it is asked and how it is read."""

    name = "index"

    #: Substrings that identify the index's own access-protection page.
    protection_markers: tuple[str, ...] = ()

    def __init__(self, fetcher: HttpFetcher, *, base_url: str, params: dict | None = None):
        self.fetcher = fetcher
        self.base_url = base_url
        self.params = dict(params or {})

    # -- to be implemented by a concrete index ---------------------------
    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        raise NotImplementedError  # pragma: no cover - abstract

    # -- shared helpers --------------------------------------------------
    def host(self) -> str:
        from urllib.parse import urlparse

        return urlparse(self.base_url).netloc.lower()

    def fetch(
        self, url: str, *, params: dict | None = None, protection_attempts: int | None = None
    ) -> Any:
        """Fetch a page and turn a protection page into a soft refusal.

        The transport already retries a protection page with a bounded
        backoff; the check here is the *last* line of defence, so a page
        that still carries the protection marker is never parsed as if it
        were a result page.
        """
        outcome = self.fetcher.get(
            url,
            params=params,
            protection_markers=self.protection_markers,
            protection_attempts=protection_attempts,
        )
        marker = detect_access_protection(getattr(outcome, "text", "") or "", self.protection_markers)
        if marker:
            raise SourceAccessDeniedError(
                f"the source '{self.host()}' answered with its access-protection "
                f"page (marker '{marker}') for {url}; the client is asked to "
                "slow down and the refusal is reported instead of being "
                "worked around",
                host=self.host(),
                status=getattr(outcome, "status", 0),
                category="access_protection",
            )
        return outcome


class DuckDuckGoHtmlBackend(IndexBackend):
    """DuckDuckGo's no-JavaScript endpoint.

    The endpoint's ``robots.txt`` allows every path for every user
    agent and the endpoint exists for clients that cannot run
    JavaScript.  The backend does **not** work around the index's access
    protection: when the index answers with its protection page the
    request is retried with a bounded backoff and, if the refusal
    persists, the source is reported as blocked.
    """

    name = "duckduckgo_html"
    default_url = DUCKDUCKGO_HTML_URL
    protection_markers = DUCKDUCKGO_PROTECTION_MARKERS

    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        params = dict(self.params)
        params["q"] = query
        if page > 1:
            # The endpoint paginates with an offset; the value is the
            # number of results already shown.
            params["s"] = str((page - 1) * 30)
        outcome = self.fetch(
            self.base_url, params=params, protection_attempts=protection_attempts
        )
        return parse_index_results(
            outcome.text,
            base_url=outcome.final_url or self.base_url,
            channel=self.name,
        )


class DuckDuckGoLiteBackend(IndexBackend):
    """DuckDuckGo's lightweight endpoint.

    Same published access rules as the HTML endpoint, different markup
    (a table of results instead of result blocks).
    """

    name = "duckduckgo_lite"
    default_url = DUCKDUCKGO_LITE_URL
    protection_markers = DUCKDUCKGO_PROTECTION_MARKERS

    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        params = dict(self.params)
        params["q"] = query
        if page > 1:
            params["s"] = str((page - 1) * 30)
        outcome = self.fetch(
            self.base_url, params=params, protection_attempts=protection_attempts
        )
        results = parse_index_results(
            outcome.text,
            base_url=outcome.final_url or self.base_url,
            channel=self.name,
        )
        if results:
            return results
        # The lightweight endpoint publishes the target URL in the
        # ``uddg`` parameter of its redirect link; the shared parser
        # already unwraps it.  When the page uses a different redirect
        # parameter the fallback below tries the documented ones.
        return self._fallback_parse(outcome.text, outcome.final_url or self.base_url)

    def _fallback_parse(self, html: str, base_url: str) -> list[IndexedResult]:
        from urllib.parse import parse_qs, urljoin, urlparse

        try:
            from bs4 import BeautifulSoup
        except ImportError:  # pragma: no cover - dependency check
            return []
        soup = BeautifulSoup(html, "html.parser")
        results: list[IndexedResult] = []
        seen: set[str] = set()
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            absolute = urljoin(base_url, href)
            query = parse_qs(urlparse(absolute).query or "")
            for key in ("uddg", "u3d", "url"):
                values = query.get(key)
                if values:
                    absolute = values[0]
                    break
            canonical = normalize_profile_candidate(absolute)
            if not canonical or canonical in seen:
                continue
            seen.add(canonical)
            results.append(
                IndexedResult(
                    url=canonical,
                    title=" ".join(anchor.get_text(" ", strip=True).split()),
                    snippet="",
                    source_page=base_url,
                    channel=self.name,
                )
            )
        return results


class SearxNgBackend(IndexBackend):
    """A (self-hosted) SearxNG instance.

    The JSON output is preferred; the HTML output is parsed when the
    instance does not expose JSON.  An instance that answers with a
    browser check or a rate limit is reported, never bypassed.
    """

    name = "searxng"
    default_url = "http://localhost:8888/search"
    protection_markers = SEARXNG_PROTECTION_MARKERS

    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        params = dict(self.params)
        params["q"] = query
        params["pageno"] = str(page)
        params["format"] = "json"
        outcome = self.fetch(
            self.base_url, params=params, protection_attempts=protection_attempts
        )
        text = outcome.text or ""
        if text.lstrip().startswith("{"):
            return self._parse_json(text, outcome.final_url or self.base_url)
        params.pop("format", None)
        html_outcome = self.fetch(self.base_url, params=params)
        return parse_index_results(
            html_outcome.text,
            base_url=html_outcome.final_url or self.base_url,
            channel=self.name,
        )

    def _parse_json(self, text: str, base_url: str) -> list[IndexedResult]:
        try:
            payload = json.loads(text)
        except ValueError as exc:
            raise SourceProtocolError(
                "the SearxNG instance answered with a non-JSON response"
            ) from exc
        rows = payload.get("results")
        if not isinstance(rows, list):
            raise SourceProtocolError(
                "the SearxNG response did not contain the documented 'results' array"
            )
        results: list[IndexedResult] = []
        seen: set[str] = set()
        for row in rows:
            if not isinstance(row, dict):
                continue
            canonical = normalize_profile_candidate(str(row.get("url") or ""))
            if not canonical or canonical in seen:
                continue
            seen.add(canonical)
            results.append(
                IndexedResult(
                    url=canonical,
                    title=" ".join(str(row.get("title") or "").split()),
                    snippet=" ".join(str(row.get("content") or "").split()),
                    source_page=base_url,
                    channel=self.name,
                )
            )
        return results


class MwmblBackend(IndexBackend):
    """An independent open search index (no ``robots.txt``).

    The index publishes a documented JSON API.  It is small and it does
    not understand the ``site:`` operator, so its yield for professional
    profile URLs is low; the source-yield report says so.
    """

    name = "mwmbl"
    default_url = MWMBL_URL
    protection_markers = MWMBL_PROTECTION_MARKERS

    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        params = dict(self.params)
        params["s"] = query
        if page > 1:
            params["p"] = str(page)
        outcome = self.fetch(
            self.base_url, params=params, protection_attempts=protection_attempts
        )
        try:
            payload = json.loads(outcome.text or "[]")
        except ValueError as exc:
            raise SourceProtocolError(
                "the index answered with a non-JSON response"
            ) from exc
        rows = payload if isinstance(payload, list) else payload.get("results", [])
        results: list[IndexedResult] = []
        seen: set[str] = set()
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            canonical = normalize_profile_candidate(str(row.get("url") or ""))
            if not canonical or canonical in seen:
                continue
            seen.add(canonical)
            results.append(
                IndexedResult(
                    url=canonical,
                    title=_plain(row.get("title")),
                    snippet=_plain(row.get("extract")),
                    source_page=outcome.final_url or self.base_url,
                    channel=self.name,
                )
            )
        return results


def _plain(value: Any) -> str:
    """The plain text of a field the index may render as rich text."""
    if value is None:
        return ""
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(str(item.get("value") or ""))
            else:
                parts.append(str(item))
        return " ".join(" ".join(parts).split())
    return " ".join(str(value).split())


class OperatorHtmlBackend(IndexBackend):
    """The operator-assisted workflow: saved result pages.

    When a public search index does not permit automated collection,
    the operator may search in their **own browser** and save the
    result page.  This backend reads those saved pages from a local
    directory and parses them with exactly the same parser the online
    backend uses.

    Nothing is fetched from the search engine here: the directory is
    the only input, so the operator stays in control of what is
    collected and when.
    """

    name = "operator_html"
    default_url = ""
    protection_markers = ()

    def search(
        self, query: str, *, page: int = 1, protection_attempts: int | None = None
    ) -> list[IndexedResult]:
        directory = Path(self.base_url)
        if not directory.is_dir():
            raise SourceProtocolError(
                f"the operator result directory '{directory}' does not exist"
            )
        files = sorted(
            path
            for path in directory.glob("*.html")
            if query.strip().casefold() in path.name.casefold()
        )
        if not files:
            files = sorted(directory.glob("*.html"))
        if not files:
            raise SourceProtocolError(
                f"the operator result directory '{directory}' holds no saved result page"
            )
        index = max(0, page - 1)
        if index >= len(files):
            return []
        path = files[index]
        html = path.read_text(encoding="utf-8", errors="replace")
        return parse_index_results(html, base_url=path.as_uri(), channel=self.name)


#: The backends that can be selected by name.
BACKENDS: dict[str, type[IndexBackend]] = {
    DuckDuckGoHtmlBackend.name: DuckDuckGoHtmlBackend,
    DuckDuckGoLiteBackend.name: DuckDuckGoLiteBackend,
    SearxNgBackend.name: SearxNgBackend,
    MwmblBackend.name: MwmblBackend,
    OperatorHtmlBackend.name: OperatorHtmlBackend,
}


# ---------------------------------------------------------------------------
# The adapters
# ---------------------------------------------------------------------------


class PublicIndexAdapter(ContactSourceAdapter):
    """Discover professional profile URLs from one permitted index.

    The adapter is deliberately small: it renders the plan entry into the
    query text of the ``web`` dialect, asks its backend for one page and
    turns the results into raw contact records.  Everything that is
    *not* the source's business (robots, rate, retries, taxonomy) comes
    from the shared toolkit.
    """

    name = "public_index"
    type = "public_index"
    dialect = "web"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=True,
        manual_import_required=False,
        supports_pagination=True,
        requires_credentials=False,
        supports_native_filters=False,
        notes=(
            "Public search index.  robots.txt is read at runtime, the "
            "request rate is conservative, and a source that refuses "
            "automated access is reported as blocked - never evaded."
        ),
    )

    #: The backend this adapter talks to.
    backend_name = "duckduckgo_html"

    #: The default endpoint of the backend.
    default_index_url = DUCKDUCKGO_HTML_URL

    def __init__(self, source_config: dict | None = None, *, policy=None, fetcher=None):
        super().__init__(source_config, policy=policy)
        self.user_agent = str(self.source_config.get("user_agent") or DEFAULT_USER_AGENT)
        self.timeout = float(self.source_config.get("timeout", DEFAULT_TIMEOUT))
        self.min_interval = float(
            self.source_config.get("min_interval", DEFAULT_MIN_INTERVAL)
        )
        self.max_pages = max(1, int(self.source_config.get("max_pages", 3)))
        self.protection_attempts = max(
            1, int(self.source_config.get("protection_attempts", 3))
        )
        self.protection_backoff_base = float(
            self.source_config.get("protection_backoff_base", 25.0)
        )
        self.protection_max_backoff = float(
            self.source_config.get("protection_max_backoff", 180.0)
        )
        self.index_url = str(self.source_config.get("index_url") or self.default_index_url)
        self.index_params = dict(self.source_config.get("index_params") or {})
        self.throttle = DomainThrottle(min_interval=self.min_interval)
        self.robots = RobotsGuard(user_agent=self.user_agent, timeout=self.timeout)
        self._fetcher = fetcher
        #: Consecutive protected queries - the run gives up on the source
        #: when they persist.
        self.protected_queries = 0
        self.protection_limit = max(
            1, int(self.source_config.get("protection_limit", 5))
        )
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
    def requests_made(self) -> int:  # type: ignore[override]
        return self.fetcher.requests_made

    @property
    def per_page(self) -> int:
        return 30

    def backend(self) -> IndexBackend:
        factory = BACKENDS.get(self.backend_name)
        if factory is None:  # pragma: no cover - defensive
            raise SourceError(f"unknown index backend '{self.backend_name}'")
        return factory(self.fetcher, base_url=self.index_url, params=self.index_params)

    @property
    def permission_basis(self) -> str:
        return str(self.source_config.get("permission_basis", "public_web"))

    # -- capability check -------------------------------------------------
    def check_access_local(self) -> dict[str, Any]:
        report = super().check_access_local()
        report.update(
            {
                "index": self.backend_name,
                "index_url": self.index_url,
                "host": self.backend().host(),
                "user_agent": self.user_agent,
                "min_interval_seconds": self.min_interval,
                "timeout_seconds": self.timeout,
                "requires_credentials": False,
                "authenticated": True,
            }
        )
        return report

    def check_access(self) -> dict[str, Any]:
        """Probe the index with one minimal query and report the facts.

        The report states the **observed** facts: the HTTP status, the
        hostname and the failure category.  A source that refuses
        automated access is reported as blocked - the check never
        changes the announced identity to get a different answer.
        """
        report = self.check_access_local()
        backend = self.backend()
        allowed, reason = self.robots.allowed(self.index_url)
        if not allowed:
            raise SourceBlockedError(
                f"the index '{self.backend_name}' is not permitted: {reason}",
                host=backend.host(),
                status=0,
                category="robots_disallow",
            )
        query = str(self.source_config.get("probe_query") or 'site:linkedin.com/in/ "CTO"')
        try:
            results = backend.search(query, protection_attempts=1)
        except SourceAccessDeniedError as exc:
            raise SourceBlockedError(
                f"the index '{self.backend_name}' refused automated access: {exc}",
                host=exc.host or backend.host(),
                status=exc.status,
                category=exc.category,
            ) from exc
        except UnauthorizedAccessError as exc:
            raise SourceBlockedError(
                f"the index '{self.backend_name}' refused the request: {exc}",
                host=backend.host(),
                status=403,
                category="http_403",
            ) from exc
        report.update(
            {
                "index_status": "available",
                "probe_results": len(results),
                "probe_query": query,
                "robots": "allowed by robots.txt",
                "failure_category": "",
                "http_status": 200,
            }
        )
        return report

    # -- execution --------------------------------------------------------
    def build_search_query(self, query: Any) -> str:
        from apps.leadgen.queries import render_query

        return render_query(query)

    def supports_query(self, query: Any) -> bool:
        return bool(getattr(query, "title_group", None))

    def fetch_people_page(self, query: Any, *, page: int = 1) -> FetchResult:
        self.assert_can_execute()
        search_text = self.build_search_query(query)
        if not search_text:
            raise SourceProtocolError("the query has no searchable text")
        backend = self.backend()
        try:
            results = backend.search(search_text, page=page)
        except SourceAccessDeniedError as exc:
            self.protected_queries += 1
            self._bump("protected_queries")
            if self.protected_queries >= self.protection_limit:
                raise SourceBlockedError(
                    f"the index '{self.backend_name}' refused automated access "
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
        self._bump("named_profiles", sum(1 for r in records if r.full_name))
        self._bump("relevant_roles", count_relevant_roles(records))
        for record in records:
            self.seen_profiles.add((record.profile_url or "").lower())
        # The counter holds the *total* of the run; the ledger stores
        # the difference to the previous execution.
        self.metrics["unique_profiles"] = len(self.seen_profiles)
        return FetchResult(
            records=records,
            pages_fetched=1,
            checkpoint={
                "page": page + 1,
                "channel": "search_index",
                "index": self.backend_name,
                "query": search_text,
            },
        )

    def fetch_companies_page(self, query: Any, *, page: int = 1) -> FetchResult:
        """The index does not discover employers; it discovers people."""
        raise SourceProtocolError(
            f"the source '{self.name}' discovers people, not employers"
        )

    def enrich_person(self, person_id: str):
        """Profile pages are never fetched - there is nothing to enrich."""
        return None

    # -- metrics ----------------------------------------------------------
    def _bump(self, key: str, amount: int = 1) -> None:
        self.metrics[key] = self.metrics.get(key, 0) + amount

    def metrics_snapshot(self) -> dict[str, int]:
        snapshot = dict(self.metrics)
        snapshot.setdefault("requests", self.requests_made)
        snapshot.setdefault("pages", 0)
        snapshot.setdefault("unique_profiles", len(self.seen_profiles))
        return snapshot


class DuckDuckGoHtmlIndexAdapter(PublicIndexAdapter):
    """DuckDuckGo's no-JavaScript endpoint as an independent source."""

    name = "index_duckduckgo_html"
    type = "index_duckduckgo_html"
    backend_name = "duckduckgo_html"
    default_index_url = DUCKDUCKGO_HTML_URL


class DuckDuckGoLiteIndexAdapter(PublicIndexAdapter):
    """DuckDuckGo's lightweight endpoint as an independent source."""

    name = "index_duckduckgo_lite"
    type = "index_duckduckgo_lite"
    backend_name = "duckduckgo_lite"
    default_index_url = DUCKDUCKGO_LITE_URL


class MwmblIndexAdapter(PublicIndexAdapter):
    """The independent open index (no robots.txt) as its own source."""

    name = "index_mwmbl"
    type = "index_mwmbl"
    backend_name = "mwmbl"
    default_index_url = MWMBL_URL


class SearxNgIndexAdapter(PublicIndexAdapter):
    """A self-hosted SearxNG instance as an independent source."""

    name = "index_searxng"
    type = "index_searxng"
    backend_name = "searxng"
    default_index_url = "http://localhost:8888/search"


#: The index adapters that can be selected by type.
INDEX_ADAPTERS: dict[str, type[PublicIndexAdapter]] = {
    DuckDuckGoHtmlIndexAdapter.type: DuckDuckGoHtmlIndexAdapter,
    DuckDuckGoLiteIndexAdapter.type: DuckDuckGoLiteIndexAdapter,
    MwmblIndexAdapter.type: MwmblIndexAdapter,
    SearxNgIndexAdapter.type: SearxNgIndexAdapter,
}


def detect_protection(text: str, markers: tuple[str, ...]) -> str:
    """The protection marker a body contains ("" when there is none)."""
    return detect_access_protection(text, markers)
