"""Shared web toolkit: transport, robots enforcement and page parsing.

This module holds the parts that every permitted public-web source needs
and that must behave *identically* no matter which source they serve:

* :class:`RobotsGuard` - reads ``robots.txt`` at runtime and refuses a
  path the directives disallow;
* :class:`DomainThrottle` - a conservative per-host request rate with a
  per-run block list;
* :class:`HttpFetcher` - the HTTP client and its failure taxonomy
  (``403`` -> permanent refusal, ``404`` -> protocol error, ``429`` ->
  rate limit, ``5xx`` -> transient, an access-protection page -> a soft
  throttle that is retried with a bounded backoff);
* the parsers that turn a permitted page into profile URLs and into the
  professional facts a page actually exposes.

Nothing in this module talks to a provider: the *adapters* decide which
source is contacted and how its answers are read.  Keeping the transport
here is what lets every source be an independent adapter that shares one
audited compliance layer.

The parsing functions never invent anything.  A profile URL that does not
match the professional-profile pattern is rejected; a title that does not
follow the documented shape yields no facts; a company size that is not
stated stays unknown.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable
from urllib.parse import parse_qs, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

from apps.leadgen.sources.base import (
    RateLimitedError,
    RawContactRecord,
    SourceAccessDeniedError,
    SourceBlockedError,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
    utcnow,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration defaults
# ---------------------------------------------------------------------------

#: The identifier the crawler announces.  It names the tool and points at
#: a contact page - it never pretends to be a browser and it never
#: carries a credential.
DEFAULT_USER_AGENT = "JobAgent-leadgen/1.0 (+https://github.com/jobagent/leadgen)"

#: DuckDuckGo's no-JavaScript endpoint.  Its robots.txt allows every
#: path for every user agent.
DEFAULT_INDEX_URL = "https://html.duckduckgo.com/html/"

#: Wikipedia article pages are permitted for automated access
#: (``/wiki/<title>`` is not disallowed) and carry the employee count of
#: an employer in the infobox.
DEFAULT_WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/"

#: Conservative default: one request per host every 10 seconds.
DEFAULT_MIN_INTERVAL = 10.0

#: Default request timeout in seconds.
DEFAULT_TIMEOUT = 20.0

#: The rate for the public article host.  It is a single, shared host,
#: so it gets its own (slower) allowance.
DEFAULT_WIKIPEDIA_MIN_INTERVAL = 2.0

#: Maximum number of result pages fetched for one query.
DEFAULT_MAX_PAGES = 3

#: Path fragments that mark a "team"/"about" page on a company site.
TEAM_PATH_HINTS: tuple[str, ...] = (
    "team",
    "about",
    "leadership",
    "people",
    "company",
    "culture",
    "careers",
    "who-we-are",
    "staff",
    "management",
    "founders",
    "meet",
)

#: The conventional places a company publishes its team.
CONVENTIONAL_TEAM_PATHS: tuple[str, ...] = (
    "/about",
    "/about-us",
    "/company",
    "/company/about",
    "/company/team",
    "/team",
    "/our-team",
    "/people",
    "/leadership",
    "/who-we-are",
    "/meet-the-team",
    "/en/about",
    "/en/team",
)

#: A professional profile URL.  Only ``/in/<slug>`` (or the legacy
#: ``/pub/<slug>``) counts; a company, job, school or post page never
#: does.
_PROFILE_PATH_RE = re.compile(r"^/(?:in|pub)/([A-Za-z0-9._~%-]+)/?$")

#: The LinkedIn host pattern a profile URL must match.
_LINKEDIN_HOST_RE = re.compile(r"(^|\.)linkedin\.com$", re.IGNORECASE)

#: DuckDuckGo wraps results in a redirect: ``/l/?uddg=<encoded url>``.
_REDIRECT_PARAMS = ("uddg", "u3d", "url")

#: Suffixes that a search engine appends to a result title.
_TITLE_SUFFIXES = (" | LinkedIn", " - LinkedIn", "| LinkedIn", "– LinkedIn")

#: ``Number of employees`` style values inside a Wikipedia infobox.
_EMPLOYEE_LABEL_RE = re.compile(
    r"(?:number of employees|employees|staff|headcount)", re.IGNORECASE
)

#: An employee count written as a number (optionally with separators).
_NUMBER_RE = re.compile(r"\d[\d,\.\s]*")

#: A range of employees: "50-200", "51 – 200", "100 to 200".
_RANGE_RE = re.compile(r"(\d[\d,]*)\s*(?:-|–|—|to)\s*(\d[\d,]*)")
# ---------------------------------------------------------------------------
# HTTP plumbing
# ---------------------------------------------------------------------------


@dataclass
class HttpOutcome:
    """The result of one HTTP GET."""

    url: str
    final_url: str = ""
    status: int = 0
    text: str = ""
    content_type: str = ""

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


class RobotsGuard:
    """Read and enforce ``robots.txt`` at runtime.

    The directives are fetched with the same client (and the same
    timeout) as the pages themselves and are cached per host.  A host
    without a ``robots.txt`` is treated as *unrestricted* (RFC 9309),
    which is recorded in the report so the operator can see it.
    """

    def __init__(
        self,
        *,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        session=None,
        fetch=None,
    ):
        self.user_agent = user_agent
        self.timeout = timeout
        self._session = session
        self._fetch = fetch
        self._cache: dict[str, RobotFileParser | None] = {}
        self._hosts_without_robots: set[str] = set()

    # -- internals -------------------------------------------------------
    def _rules(self, url: str) -> RobotFileParser | None:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        if not host:
            return None
        if host in self._cache:
            return self._cache[host]
        robots_url = urlunparse((parsed.scheme or "https", host, "/robots.txt", "", "", ""))
        parser: RobotFileParser | None = None
        try:
            if self._fetch is not None:
                outcome = self._fetch(robots_url)
            else:
                outcome = self._http_get(robots_url)
            if outcome is not None and outcome.status == 200 and outcome.text:
                parser = RobotFileParser()
                parser.parse(outcome.text.splitlines())
            else:
                # No robots.txt (404) or it could not be read: the path
                # is not restricted, but the fact is recorded.
                self._hosts_without_robots.add(host)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("robots.txt for %s could not be read: %s", host, exc)
            self._hosts_without_robots.add(host)
        self._cache[host] = parser
        return parser

    def _http_get(self, url: str) -> HttpOutcome | None:
        try:
            import requests
        except ImportError:  # pragma: no cover - dependency check
            return None
        try:
            response = requests.get(
                url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout,
            )
        except Exception:  # pragma: no cover - network failure
            return None
        return HttpOutcome(
            url=url,
            final_url=response.url,
            status=response.status_code,
            text=response.text or "",
            content_type=response.headers.get("Content-Type", ""),
        )

    # -- public API ------------------------------------------------------
    def allowed(self, url: str) -> tuple[bool, str]:
        """Whether ``url`` may be fetched.  Returns ``(allowed, reason)``."""
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False, "not an http(s) URL"
        parser = self._rules(url)
        if parser is None:
            return True, "no robots.txt - path is unrestricted"
        try:
            permitted = parser.can_fetch(self.user_agent, url)
        except Exception:  # pragma: no cover - defensive
            permitted = True
        if permitted:
            return True, "allowed by robots.txt"
        return False, f"robots.txt of {parsed.netloc} disallows {parsed.path or '/'}"


class DomainThrottle:
    """A conservative per-host request rate.

    Every host has its own last-request timestamp.  A host that refuses
    access can be *blocked* for the rest of the run: it is then never
    contacted again.
    """

    def __init__(
        self,
        *,
        min_interval: float = DEFAULT_MIN_INTERVAL,
        sleep=time.sleep,
        clock=time.monotonic,
    ):
        self.min_interval = max(0.0, float(min_interval))
        self._sleep = sleep
        self._clock = clock
        self._last: dict[str, float] = {}
        self._blocked: dict[str, str] = {}
        self.waited_seconds = 0.0

    def block(self, host: str, reason: str) -> None:
        """Refuse every further request to ``host``."""
        self._blocked[host.lower()] = reason

    def is_blocked(self, host: str) -> bool:
        return host.lower() in self._blocked

    def blocked_reason(self, host: str) -> str:
        return self._blocked.get(host.lower(), "")

    def wait(self, host: str) -> float:
        """Block until the next request to ``host`` is allowed."""
        key = host.lower()
        if key in self._blocked:
            raise SourceBlockedError(
                f"host '{key}' is blocked for this run: {self._blocked[key]}"
            )
        now = self._clock()
        last = self._last.get(key)
        delay = 0.0
        if last is not None:
            delay = self.min_interval - (now - last)
            if delay > 0:
                self._sleep(delay)
                self.waited_seconds += delay
        self._last[key] = self._clock()
        return delay


class HttpFetcher:
    """A small HTTP client with the failure taxonomy the pipeline needs.

    * ``401``/``403``  -> :class:`UnauthorizedAccessError` (permanent)
    * ``404``          -> :class:`SourceProtocolError` (permanent)
    * ``429``          -> :class:`RateLimitedError` (transient)
    * ``5xx``          -> :class:`SourceError` (transient, retried)
    * other ``4xx``    -> :class:`SourceProtocolError` (permanent)
    * robots refusal   -> :class:`SourceBlockedError` (permanent)
    * access-protection page -> :class:`SourceAccessDeniedError`
      (a *soft* refusal: retried with a bounded backoff, never evaded)
    """

    def __init__(
        self,
        *,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = DEFAULT_TIMEOUT,
        throttle: DomainThrottle | None = None,
        robots: RobotsGuard | None = None,
        session=None,
        max_attempts: int = 3,
        backoff_base: float = 1.0,
        backoff_multiplier: float = 2.0,
        max_backoff: float = 30.0,
        protection_attempts: int = 3,
        protection_backoff_base: float = 25.0,
        protection_backoff_multiplier: float = 2.0,
        protection_max_backoff: float = 180.0,
        sleep=time.sleep,
    ):
        self.user_agent = user_agent
        self.timeout = timeout
        self.throttle = throttle or DomainThrottle()
        self.robots = robots
        self._session = session
        self.max_attempts = max(1, int(max_attempts))
        self.backoff_base = backoff_base
        self.backoff_multiplier = backoff_multiplier
        self.max_backoff = max_backoff
        #: How often an access-protection page is retried before the
        #: refusal is handed back to the caller.  The retries are spaced
        #: by an exponential backoff: the source asked us to slow down.
        self.protection_attempts = max(1, int(protection_attempts))
        self.protection_backoff_base = protection_backoff_base
        self.protection_backoff_multiplier = protection_backoff_multiplier
        self.protection_max_backoff = protection_max_backoff
        self._sleep = sleep
        self.requests_made = 0
        self.bytes_read = 0
        #: Per-host counter of the access-protection responses seen.
        self.protection_hits: dict[str, int] = {}
        #: The last refusal facts (host, status, category) - reported
        #: verbatim, never guessed.
        self.last_refusal: dict | None = None

    # -- internals -------------------------------------------------------
    def _session_get(self, url: str, params: dict | None):
        import requests

        if self._session is not None:
            return self._session.get(
                url, params=params, timeout=self.timeout, allow_redirects=True
            )
        return requests.get(
            url,
            params=params,
            headers={"User-Agent": self.user_agent},
            timeout=self.timeout,
            allow_redirects=True,
        )

    def _raise_for_status(self, response, url: str) -> None:
        status = response.status_code
        if status in (401, 403):
            raise UnauthorizedAccessError(
                f"source refused the request (HTTP {status}) for {url}; "
                "the host restricts automated access"
            )
        if status == 404:
            raise SourceProtocolError(f"{url} does not exist (HTTP 404)")
        if status == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitedError(
                f"source rate limited the request (HTTP 429) for {url}",
                retry_after=float(retry_after) if retry_after else None,
            )
        if status >= 500:
            raise SourceError(f"source returned HTTP {status} for {url}")
        if status >= 400:
            raise SourceProtocolError(f"source returned HTTP {status} for {url}")

    # -- public API ------------------------------------------------------
    def get(
        self,
        url: str,
        *,
        params: dict | None = None,
        protection_markers: Iterable[str] = (),
        protection_attempts: int | None = None,
    ) -> HttpOutcome:
        """Fetch one page, honouring robots, the rate limit and retries.

        ``protection_markers`` are the substrings that identify the
        source's own access-protection page.  A page that matches one is
        a *soft refusal*: it is retried with a bounded backoff (the
        source asked us to slow down) and, when the refusals persist,
        handed back as :class:`SourceAccessDeniedError`.  The protection
        is never worked around - the user-agent is not changed, no proxy
        is used and no challenge is solved.
        """
        host = urlparse(url).netloc.lower()
        if self.throttle.is_blocked(host):
            raise SourceBlockedError(
                f"host '{host}' is blocked for this run: "
                f"{self.throttle.blocked_reason(host)}",
                host=host,
                status=0,
                category="blocked_for_this_run",
            )
        if self.robots is not None:
            allowed, reason = self.robots.allowed(url)
            if not allowed:
                raise SourceBlockedError(
                    f"{url} is not permitted: {reason}",
                    host=host,
                    status=0,
                    category="robots_disallow",
                )

        markers = tuple(marker.lower() for marker in protection_markers if marker)
        last_error: Exception | None = None
        attempt = 0
        while attempt < self.max_attempts:
            attempt += 1
            self.throttle.wait(host)
            try:
                response = self._session_get(url, params)
            except Exception as exc:  # pragma: no cover - network failure
                last_error = SourceError(f"request to {url} failed: {exc}")
                if attempt >= self.max_attempts:
                    raise last_error
                self._sleep(min(self.backoff_base * (self.backoff_multiplier ** (attempt - 1)), self.max_backoff))
                continue

            self.requests_made += 1
            try:
                self._raise_for_status(response, url)
            except RateLimitedError as exc:
                last_error = exc
                if attempt >= self.max_attempts:
                    raise
                delay = exc.retry_after if exc.retry_after is not None else (
                    self.backoff_base * (self.backoff_multiplier ** (attempt - 1))
                )
                self._sleep(min(float(delay), self.max_backoff))
                continue
            except (UnauthorizedAccessError, SourceProtocolError):
                # Permanent: never retried, and the host is not hammered.
                if response.status_code in (401, 403):
                    self.throttle.block(
                        host, f"the host refused automated access (HTTP {response.status_code})"
                    )
                raise
            except SourceError as exc:
                last_error = exc
                if attempt >= self.max_attempts:
                    raise
                self._sleep(
                    min(self.backoff_base * (self.backoff_multiplier ** (attempt - 1)), self.max_backoff)
                )
                continue

            text = response.text or ""
            self.bytes_read += len(text)

            marker = _match_protection(text, markers)
            if marker:
                self.protection_hits[host] = self.protection_hits.get(host, 0) + 1
                strikes = self.protection_hits[host]
                allowed_attempts = (
                    self.protection_attempts
                    if protection_attempts is None
                    else max(1, int(protection_attempts))
                )
                self.last_refusal = {
                    "host": host,
                    "status": response.status_code,
                    "category": "access_protection",
                    "marker": marker,
                    "url": url,
                    "strikes": strikes,
                }
                if strikes <= allowed_attempts:
                    delay = min(
                        self.protection_backoff_base
                        * (self.protection_backoff_multiplier ** (strikes - 1)),
                        self.protection_max_backoff,
                    )
                    logger.info(
                        "the source answered with its access-protection page "
                        "(%s, HTTP %s); waiting %.0fs before the next attempt",
                        host,
                        response.status_code,
                        delay,
                    )
                    self._sleep(delay)
                    attempt -= 1  # the protection retry does not use up a normal attempt
                    continue
                raise SourceAccessDeniedError(
                    f"the source '{host}' answered with its access-protection page "
                    f"(HTTP {response.status_code}, marker '{marker}') for {url}; "
                    "the client is asked to slow down and the refusal is reported "
                    "instead of being worked around",
                    host=host,
                    status=response.status_code,
                    category="access_protection",
                )

            self.protection_hits.pop(host, None)
            return HttpOutcome(
                url=url,
                final_url=response.url,
                status=response.status_code,
                text=text,
                content_type=response.headers.get("Content-Type", ""),
            )
        raise last_error or SourceError(f"request to {url} failed")
# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


@dataclass
class IndexedResult:
    """One result of a search index (or one profile link on a page)."""

    url: str
    title: str = ""
    snippet: str = ""
    source_page: str = ""
    channel: str = "search_index"

    @property
    def identifier(self) -> str:
        match = _PROFILE_PATH_RE.match(urlparse(self.url).path or "")
        return match.group(1) if match else ""


@dataclass
class ProfileFacts:
    """The professional facts a permitted page exposes about a profile."""

    name: str = ""
    title: str = ""
    company: str = ""
    location: str = ""
    raw_title: str = ""


def normalize_profile_candidate(url: str) -> str:
    """Canonicalise a LinkedIn profile URL, or return ``""``.

    Only ``linkedin.com/in/<slug>`` (and the legacy ``/pub/<slug>``) is
    accepted; the slug is kept verbatim apart from case-folding of the
    host.  Nothing is invented: a URL that does not carry the profile
    path is rejected.
    """
    raw = (url or "").strip()
    if not raw:
        return ""
    if raw.startswith("//"):
        raw = f"https:{raw}"
    try:
        parsed = urlparse(raw)
    except ValueError:
        return ""
    host = parsed.netloc.lower().split("@")[-1].split(":")[0]
    if not _LINKEDIN_HOST_RE.search(host):
        return ""
    match = _PROFILE_PATH_RE.match(parsed.path or "")
    if not match:
        return ""
    slug = match.group(1)
    if len(slug) < 2:
        return ""
    return f"https://www.linkedin.com/in/{slug}"


def _unwrap_redirect(href: str, base_url: str) -> str:
    """Resolve a search-engine redirect to the real target URL."""
    if not href:
        return ""
    absolute = urljoin(base_url, href)
    parsed = urlparse(absolute)
    query = parse_qs(parsed.query or "")
    for key in _REDIRECT_PARAMS:
        values = query.get(key)
        if values:
            return values[0]
    return absolute


def _clean_text(text: str) -> str:
    return " ".join((text or "").split())


def _match_protection(text: str, markers: Iterable[str]) -> str:
    """The first protection marker the body contains ("" when there is none).

    The markers describe the source's **own** access-protection page.
    Matching one is a statement about what the source answered - it is
    never a guess, and it never leads to a change of identity.
    """
    if not text or not markers:
        return ""
    lowered = text.lower()
    for marker in markers:
        if marker and marker in lowered:
            return marker
    return ""


def detect_access_protection(text: str, markers: Iterable[str]) -> str:
    """Public wrapper around :func:`_match_protection`."""
    return _match_protection(text, markers)


def parse_index_results(
    html: str,
    *,
    base_url: str = "",
    channel: str = "search_index",
) -> list[IndexedResult]:
    """Extract the profile links a permitted result page exposes.

    The parser is structural (it looks for anchors and their enclosing
    result block), not a regular expression over the whole document, and
    it only accepts URLs that match the professional-profile pattern.
    """
    if not html:
        return []
    try:
        from bs4 import BeautifulSoup
    except ImportError as exc:  # pragma: no cover - dependency check
        raise SourceProtocolError(
            "the 'beautifulsoup4' package is required by the web_discovery adapter"
        ) from exc

    soup = BeautifulSoup(html, "html.parser")
    results: list[IndexedResult] = []
    seen: set[str] = set()

    for anchor in soup.find_all("a", href=True):
        target = _unwrap_redirect(anchor.get("href", ""), base_url or "")
        canonical = normalize_profile_candidate(target)
        if not canonical or canonical in seen:
            continue
        title = _clean_text(anchor.get_text(" ", strip=True))
        snippet = _extract_snippet(anchor)
        seen.add(canonical)
        results.append(
            IndexedResult(
                url=canonical,
                title=title,
                snippet=snippet,
                source_page=base_url or "",
                channel=channel,
            )
        )
    return results


def _extract_snippet(anchor) -> str:
    """Find the descriptive text that belongs to a result anchor."""
    node = anchor
    for _ in range(3):
        node = node.parent
        if node is None:
            return ""
        classes = " ".join(node.get("class") or []) if hasattr(node, "get") else ""
        if "snippet" in classes or "description" in classes:
            return _clean_text(node.get_text(" ", strip=True))
    # Fall back to the enclosing result block: everything that is not the
    # anchor text itself.
    block = anchor.find_parent(["article", "li", "div"])
    if block is None:
        return ""
    text = _clean_text(block.get_text(" ", strip=True))
    anchor_text = _clean_text(anchor.get_text(" ", strip=True))
    if anchor_text and text.startswith(anchor_text):
        text = text[len(anchor_text) :].strip()
    return text[:600]


def parse_profile_facts(title: str, snippet: str = "") -> ProfileFacts:
    """Read the professional facts a result title exposes.

    A public search result title for a professional profile normally
    reads ``<Name> - <Title> at <Company> | LinkedIn``.  Only that
    structure is understood; nothing is guessed.  When the title does
    not carry a name, the facts stay empty and the record is a
    *candidate* that needs review.
    """
    facts = ProfileFacts()
    raw = _clean_text(title)
    if not raw:
        return facts

    for suffix in _TITLE_SUFFIXES:
        if raw.endswith(suffix):
            raw = raw[: -len(suffix)].strip()
            break
    raw = raw.strip(" |–—-").strip()

    head, separator, tail = raw.partition(" - ")
    if not separator:
        head, separator, tail = raw.partition(" – ")
    if not separator:
        head, separator, tail = raw.partition(" — ")
    if not separator:
        return facts

    name = _clean_text(head)
    rest = _clean_text(tail)
    if not _looks_like_person_name(name):
        return facts

    facts.name = name
    facts.raw_title = raw

    title_part, company_part = _split_title_and_company(rest)
    facts.title = title_part
    facts.company = company_part

    location = _extract_location(snippet)
    facts.location = location
    return facts


#: The link labels a page uses for the profile button.  They describe
#: the *link*, not the person behind it, so they are never stored as a
#: name.
LINK_LABELS: tuple[str, ...] = (
    "linkedin",
    "connect",
    "follow",
    "view profile",
    "see profile",
    "profile",
    "my network",
    "sign in",
    "log in",
    "learn more",
    "read more",
    "click here",
    "here",
    "more",
)


def _looks_like_person_name(name: str) -> bool:
    """A conservative check that a string looks like a person's name."""
    if not name or len(name) > 80:
        return False
    if any(char in name for char in ":;<>[]{}|/\\"):
        return False
    lowered = name.casefold()
    if any(label in lowered for label in LINK_LABELS):
        # A link label ("Follow on LinkedIn", "Connect", "LinkedIn")
        # describes the link, not the person.
        return False
    if _looks_like_job_title(name):
        return False
    words = name.split()
    if not 1 <= len(words) <= 5:
        return False
    for word in words:
        if len(word) < 1:
            return False
        if not any(character.isalpha() for character in word):
            return False
        if word.isupper() and len(word) > 3:
            # "SR", "CEO" and similar acronyms are not names.
            return False
    return True


#: The words that mark a text as a role rather than a person's name.
#: They are matched on word boundaries: "Ben Cook" is a name, not a
#: "COO".
ROLE_WORDS: tuple[str, ...] = (
    "manager",
    "director",
    "head of",
    "lead",
    "leads",
    "chief",
    "officer",
    "ceo",
    "cto",
    "cfo",
    "coo",
    "vp",
    "vice president",
    "founder",
    "co-founder",
    "cofounder",
    "president",
    "recruit",
    "recruiter",
    "recruitment",
    "talent",
    "engineer",
    "developer",
    "designer",
    "scientist",
    "analyst",
    "architect",
    "partner",
    "principal",
    "staff",
    "senior",
    "junior",
    "intern",
    "coordinator",
    "specialist",
    "administrator",
    "consultant",
    "programmer",
    "marketer",
    "account executive",
    "operations",
    "product",
    "marketing",
    "sales",
    "customer",
    "board member",
)

#: The role words as one word-boundary pattern.
_ROLE_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(word) for word in ROLE_WORDS) + r")\b",
    re.IGNORECASE,
)


def _looks_like_job_title(text: str) -> bool:
    """Whether a short text reads like a role rather than a name."""
    raw = _clean_text(text)
    if not raw or len(raw) > 80:
        return False
    if len(raw.split()) > 6:
        # A sentence, not a role.
        return False
    if "'s " in raw or raw.endswith("'s"):
        # "founder's letter" is a phrase, not a job title.
        return False
    if _ROLE_PATTERN.search(raw):
        return True
    # A single all-caps acronym (CEO, CTO, COO, VP) is a role.
    if raw.isupper() and len(raw) <= 5 and raw.isalpha():
        return True
    return False


def _split_title_and_company(text: str) -> tuple[str, str]:
    """Split ``"Senior Engineer at Google"`` into title and company."""
    for separator in (" at ", " @ "):
        if separator in text:
            head, _, tail = text.rpartition(separator)
            if head.strip() and tail.strip():
                company = tail.split("|")[0].strip()
                return head.strip(), company
    return text.strip(), ""


def _extract_location(snippet: str) -> str:
    """Read an explicitly labelled location out of a result snippet."""
    if not snippet:
        return ""
    match = re.search(
        r"\b(?:location|based in|located in)\s*[:–-]\s*([^|·•\n]{2,80})",
        snippet,
        re.IGNORECASE,
    )
    if not match:
        return ""
    return _clean_text(match.group(1))


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------


def record_from_result(
    result: IndexedResult,
    *,
    source_name: str,
    permission_basis: str = "public_web",
    query_text: str = "",
) -> "RawContactRecord":
    """Turn one index result into a raw contact record.

    The professional facts come from the **result title and snippet** the
    index published - never from the profile page, which is never
    fetched.  A result whose title carries no verifiable name becomes a
    *candidate* (the profile URL is a real fact, the name is not known
    yet) instead of being dropped.
    """
    facts = parse_profile_facts(result.title, result.snippet)
    if not facts.name:
        return RawContactRecord(
            source_name=source_name,
            source_record_id=result.url,
            full_name="",
            allow_missing_name=True,
            profile_url=result.url,
            permission_basis=permission_basis,
            source_url=result.source_page,
            observed_at=utcnow(),
            raw={
                "channel": result.channel,
                "title": result.title,
                "snippet": result.snippet,
                "query": query_text,
            },
        )
    country = ""
    region = ""
    if facts.location:
        from apps.leadgen.geo import resolve_country

        country, region, _status = resolve_country(facts.location)
    return RawContactRecord(
        source_name=source_name,
        source_record_id=result.url,
        full_name=facts.name,
        current_job_title=facts.title,
        profile_url=result.url,
        current_company_name=facts.company,
        country=country,
        region=region,
        city=facts.location,
        permission_basis=permission_basis,
        source_url=result.source_page,
        observed_at=utcnow(),
        raw={
            "channel": result.channel,
            "title": result.title,
            "snippet": result.snippet,
            "query": query_text,
        },
    )
# ---------------------------------------------------------------------------
# Company facts
# ---------------------------------------------------------------------------


@dataclass
class CompanyFacts:
    """What a permitted public page says about an employer."""

    name: str = ""
    website: str = ""
    domain: str = ""
    linkedin_url: str = ""
    industry: str = ""
    employee_count_exact: int | None = None
    employee_count_min: int | None = None
    employee_count_max: int | None = None
    employee_count_source: str = ""
    country: str = ""
    region: str = ""
    source_url: str = ""
    observed_at: datetime | None = None
    raw: dict = field(default_factory=dict)


def parse_employee_count(text: str) -> tuple[int | None, int | None, int | None]:
    """Read an employee count out of a free-text fragment.

    Returns ``(exact, minimum, maximum)``.  A range yields a minimum and
    a maximum; a single number yields an exact count; anything else
    yields ``(None, None, None)`` - the size stays *unknown*.
    """
    raw = _clean_text(text or "")
    if not raw:
        return None, None, None
    range_match = _RANGE_RE.search(raw)
    if range_match:
        low = _to_int(range_match.group(1))
        high = _to_int(range_match.group(2))
        if low is not None and high is not None and 0 < low <= high:
            return None, low, high
    number_match = _NUMBER_RE.search(raw)
    if number_match:
        value = _to_int(number_match.group(0))
        if value is not None and value > 0:
            return value, None, None
    return None, None, None


def _to_int(text: str) -> int | None:
    cleaned = re.sub(r"[^\d]", "", text or "")
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:  # pragma: no cover - defensive
        return None


def parse_wikipedia_infobox(html: str, *, source_url: str = "") -> CompanyFacts:
    """Read the employer facts from a Wikipedia article.

    The infobox carries the employee count, the website, the industry
    and the headquarters.  A field that is absent stays empty: it is
    never guessed from the article text.
    """
    facts = CompanyFacts(source_url=source_url, observed_at=utcnow())
    if not html:
        return facts
    try:
        from bs4 import BeautifulSoup
    except ImportError:  # pragma: no cover - dependency check
        return facts
    soup = BeautifulSoup(html, "html.parser")
    box = soup.select_one("table.infobox")
    if box is None:
        return facts
    for row in box.find_all("tr"):
        header = row.find("th")
        cell = row.find("td")
        if header is None or cell is None:
            continue
        label = _clean_text(header.get_text(" ", strip=True)).lower()
        value_text = _clean_text(cell.get_text(" ", strip=True))
        if _EMPLOYEE_LABEL_RE.search(label):
            exact, low, high = parse_employee_count(value_text)
            if exact is not None:
                facts.employee_count_exact = exact
                facts.employee_count_source = source_url
            elif low is not None and high is not None:
                facts.employee_count_min = low
                facts.employee_count_max = high
                facts.employee_count_source = source_url
        elif label in ("website", "website url"):
            anchor = cell.find("a", href=True)
            raw = anchor.get("href") if anchor else value_text
            if raw:
                facts.website = _absolute(raw, source_url)
        elif label == "industry":
            facts.industry = value_text
        elif label in ("headquarters", "location", "hq location"):
            facts.country = _country_from_headquarters(value_text)
    facts.domain = _domain_of(facts.website)
    return facts


def _absolute(url: str, base_url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    if raw.startswith("//"):
        return f"https:{raw}"
    if "://" in raw:
        return raw
    if raw.startswith("/") and base_url:
        parsed = urlparse(base_url)
        return urlunparse((parsed.scheme, parsed.netloc, raw, "", "", ""))
    return raw


def _domain_of(url: str) -> str:
    if not url:
        return ""
    raw = url if "://" in url else f"https://{url}"
    host = urlparse(raw).netloc.lower().split("@")[-1].split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _registrable_domain(host: str) -> str:
    """The domain a company owns, without the sub-domain prefix.

    A team page is often published on ``about.example.com`` or
    ``team.example.com``; that is still the company's own site.
    """
    name = (host or "").lower().split(":")[0]
    if name.startswith("www."):
        name = name[4:]
    parts = name.split(".")
    if len(parts) <= 2:
        return name
    return ".".join(parts[-2:])


#: Public aliases of the two domain helpers.
domain_of = _domain_of
registrable_domain = _registrable_domain


def _country_from_headquarters(text: str) -> str:
    """Best-effort country from a headquarters string.

    The last comma-separated part is usually the country; it is only
    accepted when it names a known country.
    """
    from apps.leadgen.geo import resolve_country

    if not text:
        return ""
    parts = [part.strip() for part in text.split(",") if part.strip()]
    for candidate in reversed(parts):
        country, _region, status = resolve_country(candidate)
        if status == "resolved":
            return country
    return ""


def parse_website_employee_statement(html: str) -> tuple[int | None, int | None, int | None]:
    """Read an employee count a company's own page states.

    Only explicit statements count: "over 500 employees", "a team of
    200", "500+ employees".  A page without such a statement yields
    ``(None, None, None)``.
    """
    if not html:
        return None, None, None
    try:
        from bs4 import BeautifulSoup
    except ImportError:  # pragma: no cover - dependency check
        return None, None, None
    text = _clean_text(BeautifulSoup(html, "html.parser").get_text(" ", strip=True))
    if not text:
        return None, None, None
    pattern = re.compile(
        r"((?:over|more than|around|about|nearly|up to)?\s*[\d][\d,]{0,9}\s*"
        r"(?:\+\s*)?(?:\+|or more|employees|staff|team members|people))",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        fragment = match.group(1)
        if not re.search(r"employee|staff|team|people", fragment, re.IGNORECASE):
            continue
        exact, low, high = parse_employee_count(fragment)
        if exact is not None:
            return None, None, None  # "500 employees" is a claim, not a count
        if low is not None and high is not None:
            return None, low, high
    return None, None, None


def count_relevant_roles(records: Iterable[Any]) -> int:
    """How many records carry a hiring-manager role.

    The role is classified with the *same* deterministic classifier the
    pipeline uses, so the metric and the stored persona can never
    disagree.
    """
    from apps.leadgen.personas import classify_title

    relevant = 0
    for record in records:
        title = getattr(record, "current_job_title", "") or ""
        if not title:
            continue
        if classify_title(title).is_persona:
            relevant += 1
    return relevant


def unique_profile_urls(urls: Iterable[str]) -> list[str]:
    """De-duplicate profile URLs, keeping the first occurrence."""
    seen: set[str] = set()
    result: list[str] = []
    for url in urls:
        canonical = normalize_profile_candidate(url)
        if not canonical or canonical in seen:
            continue
        seen.add(canonical)
        result.append(canonical)
    return result
