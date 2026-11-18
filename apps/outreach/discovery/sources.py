"""The sources of the discovery worker.

Every source implements the same small contract:

``fetch(query, checkpoint) -> SourceOutcome``
    run one query and return the candidates it produced, together with
    the metrics of the run and the checkpoint used to resume it.

The worker never talks to a source directly - it only knows this
contract, so a new source is a new class and nothing else.

Compliance rules that are enforced here:

* a LinkedIn **profile page is never opened** - only the result list of
  the operator's own authenticated session is read;
* the platform's own limits are respected: when the account reports that
  it reached its search limit, the run stops with
  :class:`~apps.outreach.discovery.errors.SearchQuotaError`;
* a challenge is never solved: the run stops with
  :class:`~apps.outreach.discovery.errors.VerificationRequiredError`;
* no stealth, no fingerprint spoofing, no proxy rotation, no identity
  rotation - the existing session is reused as is.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlencode

from apps.outreach.discovery.config import QuerySpec
from apps.outreach.discovery.errors import (
    AuthenticationExpiredError,
    SearchQuotaError,
    VerificationRequiredError,
)
from apps.outreach.discovery.parser import SearchCandidate, parse_search_results_html


logger = logging.getLogger(__name__)

#: The people-search result URL of the operator's own session.
SEARCH_URL = "https://www.linkedin.com/search/results/people/"

#: Markers of the platform's monthly profile-search limit.
QUOTA_MARKERS: tuple[str, ...] = (
    "you've reached the monthly limit for profile searches",
    "you have reached the monthly limit",
    "monthly limit for profile searches",
    "upgrade your subscription to continue searching",
)

#: Markers of a challenge / verification wall.
CHALLENGE_MARKERS: tuple[str, ...] = (
    "checkpoint",
    "challenge",
    "captcha",
    "verify your identity",
    "verification required",
    "authwall",
    "sign in to continue",
)


@dataclass
class SourceOutcome:
    """The result of one source execution."""

    records: list[SearchCandidate] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    checkpoint: dict = field(default_factory=dict)
    done: bool = False
    errors: list[str] = field(default_factory=list)

    @property
    def returned(self) -> int:
        return len(self.records)


class DiscoverySource:
    """Base class of every discovery source."""

    name: str = "base"
    #: A source that needs the operator's browser session says so.
    requires_session: bool = False

    def fetch(
        self, query: QuerySpec, *, checkpoint: dict | None = None
    ) -> SourceOutcome:  # pragma: no cover - abstract
        raise NotImplementedError

    def close(self) -> None:
        """Release the resources of the source (browsers, files)."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


# ---------------------------------------------------------------------------
# LinkedIn people search (the operator's own session)
# ---------------------------------------------------------------------------


class LinkedInSearchSource(DiscoverySource):
    """Read the people-search result list of the operator's session.

    The source never opens a profile page and never sends anything.  It
    only reads the result cards of the search page and hands them to the
    parser.
    """

    name = "linkedin_search"
    requires_session = True

    def __init__(
        self,
        *,
        headless: bool = True,
        limit_per_query: int = 25,
        pages_per_query: int = 1,
        timeout_ms: int = 30_000,
        wait_ms: int = 2500,
        permission_basis: str = "operator_session",
        sleep: callable = time.sleep,
    ):
        self.headless = headless
        self.limit_per_query = max(1, int(limit_per_query or 25))
        self.pages_per_query = max(1, int(pages_per_query or 1))
        self.timeout_ms = timeout_ms
        self.wait_ms = wait_ms
        self.permission_basis = permission_basis
        self.sleep = sleep
        self._auth = None
        self._page = None

    # -- session ---------------------------------------------------------
    def _ensure_page(self):
        if self._page is not None:
            return self._page
        from apps.authagent.auth import LinkedInAuth

        self._auth = LinkedInAuth(headless=self.headless, discovery=True)
        self._auth.start()
        try:
            self._page = self._auth.login()
        except Exception:
            self.close()
            raise
        return self._page

    def close(self) -> None:
        if self._auth is not None:
            try:
                self._auth.stop()
            except Exception:  # pragma: no cover - defensive
                logger.warning("could not stop the browser cleanly")
        self._auth = None
        self._page = None

    # -- execution -------------------------------------------------------
    def _search_url(self, query: QuerySpec, page: int) -> str:
        params = {"keywords": query.text}
        if page > 1:
            params["page"] = str(page)
        return f"{SEARCH_URL}?{urlencode(params)}"

    def _guard(self, page) -> None:
        url = (page.url or "").lower()
        text = ""
        try:
            text = (page.locator("body").inner_text(timeout=5000) or "").lower()
        except Exception:
            text = ""
        blob = f"{url} {text}"
        if any(marker in blob for marker in QUOTA_MARKERS):
            raise SearchQuotaError(
                "LinkedIn reports that the monthly profile-search limit is reached"
            )
        if any(marker in blob for marker in CHALLENGE_MARKERS):
            raise VerificationRequiredError(
                "LinkedIn requires a verification/challenge; resolve it manually"
            )
        if "/login" in url or "/uas/" in url:
            raise AuthenticationExpiredError("the LinkedIn session is no longer valid")

    def fetch(
        self, query: QuerySpec, *, checkpoint: dict | None = None
    ) -> SourceOutcome:
        checkpoint = dict(checkpoint or {})
        page_number = int(checkpoint.get("page") or 1)
        outcome = SourceOutcome(checkpoint=checkpoint)

        page = self._ensure_page()
        url = self._search_url(query, page_number)
        page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
        try:
            page.wait_for_timeout(self.wait_ms)
        except Exception:
            pass
        self._guard(page)

        html = page.content()
        parsed = parse_search_results_html(
            html,
            query=query.text,
            source=self.name,
            source_url=url,
        )
        outcome.records = parsed.records
        outcome.metrics = {
            "cards": parsed.diagnostics.cards,
            "profile_links": parsed.diagnostics.profile_links,
            "records": parsed.diagnostics.records,
            "duplicates": parsed.diagnostics.duplicates,
            "rejected": len(parsed.diagnostics.rejected),
            "parse_errors": len(parsed.diagnostics.errors),
            "pages_fetched": 1,
        }
        outcome.checkpoint = {
            "page": page_number,
            "url": url,
            "last_result": query.text,
        }
        outcome.done = page_number >= self.pages_per_query or not outcome.records
        return outcome


# ---------------------------------------------------------------------------
# Saved result pages (no network)
# ---------------------------------------------------------------------------


class HtmlFileSource(DiscoverySource):
    """Parse result pages the operator saved earlier.

    The source reads local files only: it never opens a browser and
    never touches the network.  It is the honest way to re-process a
    result page that was captured manually.
    """

    name = "linkedin_html"

    def __init__(
        self,
        paths: list[str | Path] | None = None,
        *,
        permission_basis: str = "operator_saved_page",
    ):
        self.paths = [Path(path) for path in (paths or [])]
        self.permission_basis = permission_basis

    def add_path(self, path: str | Path) -> None:
        self.paths.append(Path(path))

    def fetch(
        self, query: QuerySpec, *, checkpoint: dict | None = None
    ) -> SourceOutcome:
        checkpoint = dict(checkpoint or {})
        outcome = SourceOutcome(checkpoint=checkpoint)
        index = int(checkpoint.get("file_index") or 0)
        records: list[SearchCandidate] = []
        metrics = {"pages_fetched": 0, "records": 0, "cards": 0}

        while index < len(self.paths):
            path = self.paths[index]
            try:
                html = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                outcome.errors.append(f"{path}: {exc}")
                index += 1
                continue
            parsed = parse_search_results_html(
                html,
                query=query.text,
                source=self.name,
                source_url=path.as_uri(),
            )
            records.extend(parsed.records)
            metrics["pages_fetched"] += 1
            metrics["records"] += parsed.diagnostics.records
            metrics["cards"] += parsed.diagnostics.cards
            index += 1

        outcome.records = records
        outcome.metrics = metrics
        outcome.checkpoint = {"file_index": index}
        outcome.done = True
        return outcome


def build_source(spec, *, config=None):
    """Instantiate a source from its configuration."""
    options = dict(spec.options or {})
    source_type = (spec.type or spec.name or "").lower()
    if source_type in {"linkedin_search", "linkedin_people_search", "browser"}:
        return LinkedInSearchSource(
            headless=bool(options.get("headless", getattr(config, "headless", True))),
            limit_per_query=int(
                options.get("limit_per_query", getattr(config, "limit_per_query", 25))
            ),
            pages_per_query=int(options.get("pages_per_query", 1)),
            timeout_ms=int(options.get("timeout_ms", 30_000)),
            wait_ms=int(options.get("wait_ms", 2500)),
            permission_basis=spec.permission_basis,
        )
    if source_type in {"linkedin_html", "html_file", "saved_pages"}:
        return HtmlFileSource(
            options.get("paths") or [],
            permission_basis=spec.permission_basis,
        )
    raise ValueError(f"unknown discovery source type: {spec.type or spec.name}")
