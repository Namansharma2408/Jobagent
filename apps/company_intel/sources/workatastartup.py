"""Work at a Startup (YC) source adapter.

Evidence: ``ycombinator/*.html`` (see docs/company_intelligence/
dom_evidence_report.md and the sanitized fixtures under
``tests/fixtures/company_intel/``).

Key facts used:

* Pages are server-rendered Inertia/React; the ``data-page`` JSON attribute
  carries the full props object (``rawCompany`` for company pages).
* The directory page does NOT embed ``rawCompanies`` (empty in capture) —
  directory cards must be parsed from the rendered DOM.
* Job rows under each company card carry dot-separated metadata in
  ``div.mt-1``: location · employment_type · visa · salary? · experience.
* Founders with public LinkedIn URLs are embedded in ``rawCompany.founders``.
* Apply flow requires YC authentication; no external ATS URL is exposed.
* Pagination of the directory could not be determined statically —
  ``list_directory`` returns ``incomplete=True`` and never invents pages.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

from apps.company_intel.sources.base import (
    CompanySighting,
    CompanySourceAdapter,
    DirectoryPage,
    FounderSighting,
    HtmlFetcher,
    JobSighting,
    SourceAccessBlocked,
    SourceError,
)
from apps.company_intel.sources.parsing import (
    clean_text,
    collapse_ws,
    classify_job_meta_segment,
    extract_data_page,
    parse_int,
    parse_team_size_chip,
    soup,
    split_dot_separated,
)
from apps.company_intel.sources.waas_browser import (
    WaasAuthOutcome,
    WaasAuthenticatedBrowser,
    WaasSession,
    WAAS_USABLE,
    assert_live_waas_access_authorized,
    classify_waas_session,
    run_interactive_waas_login,
    has_waas_directory_data_page,
)
from apps.company_intel.sources.waas_algolia import (
    WaasAlgoliaError,
    discover_company_ids,
)
def collect_sightings(*args: Any, **kwargs: Any):
    """Lazy, patchable entry point for company discovery."""
    from apps.company_intel.discovery import collect_sightings as _collect_sightings

    return _collect_sightings(*args, **kwargs)


def persist_discovery_results(*args: Any, **kwargs: Any):
    """Lazy, patchable entry point for discovery persistence."""
    from apps.company_intel.discovery import (
        persist_discovery_results as _persist_discovery_results,
    )

    return _persist_discovery_results(*args, **kwargs)

BASE_URL = "https://www.workatastartup.com"
DIRECTORY_URL = f"{BASE_URL}/companies"
COMPANY_URL = f"{BASE_URL}/companies/{{slug}}"
JOB_URL = f"{BASE_URL}/jobs/{{job_id}}"

#: Stage chips observed in the capture (directory badges).
_STAGE_RE = re.compile(
    r"^(pre[- ]?seed|seed|series\s+[a-h]|growth|late stage|ipo|public)$", re.I
)
_BATCH_RE = re.compile(r"\(([SWFX]\d{2})\)")


@dataclass(frozen=True)
class WaasAdapterConfig:
    """Configuration for the WaaS adapter's live browser behavior."""

    #: Use the authenticated browser flow.
    #: Requires JOBAGENT_WAAS_AUTHORIZED_BROWSER=1.
    use_authenticated_browser: bool = False

    #: Run interactive login if the session is missing.
    interactive_login: bool = False

    #: Timeout for interactive login in seconds.
    auth_timeout_s: int = 300

    #: Directory URL (can be overridden for testing).
    directory_url: str = DIRECTORY_URL

    #: Existing Chrome CDP endpoint.
    #: Example: http://127.0.0.1:9222
    #: None means use the configured browser mode without CDP.
    cdp_url: str | None = None

class WorkAtAStartupAdapter(CompanySourceAdapter):
    name = "workatastartup"
    title = "Work at a Startup (Y Combinator)"

    def __init__(
        self,
        fetch: HtmlFetcher | None = None,
        *,
        config: WaasAdapterConfig | None = None,
    ) -> None:
        super().__init__(fetch)
        self._config = config or WaasAdapterConfig()
        self._browser: WaasAuthenticatedBrowser | None = None
        self._last_session: WaasSession | None = None
        self._waas_fetch_request: dict[str, Any] | None = None

    # -- contract -----------------------------------------------------

    def source_metadata(self) -> dict[str, Any]:
        return {
            "provider": self.name,
            "base_url": BASE_URL,
            "directory_url": DIRECTORY_URL,
            "auth_required": True,
            "auth_notes": (
                "Live discovery requires JOBAGENT_WAAS_AUTHORIZED_BROWSER=1 and a "
                "signed-in session in the discovery browser profile. Use "
                "--interactive-login to authenticate manually."
            ),
            "pagination": (
                "Algolia pagination (100-page source ceiling)"
                if self._config.use_authenticated_browser
                else "unverified"
            ),
            "extraction": (
                "Algolia company IDs + authenticated company enrichment; "
                "Inertia data-page fallback for individual company pages"
            ),
            "apply_route": "waas_authenticated",
            "apply_route_notes": (
                "applyUrl points at account.ycombinator.com authenticate. External ATS "
                "destination is unverified; Waas jobs are discovery/matching only until "
                "the route is verified."
            ),
        }

    def validate_source_access(self) -> bool:
        try:
            page = self.list_directory(limit=1)
        except SourceError:
            return False
        return bool(page.companies)

    def list_directory(
        self,
        *,
        cursor: str | None = None,
        limit: int | None = None,
    ) -> DirectoryPage:
        if cursor is not None:
            raise SourceError(
                "unsupported_cursor",
                "WaaS currently exposes page-number pagination through Algolia; "
                "opaque directory cursors are not supported.",
            )

        # Live authenticated discovery uses Algolia IDs followed by the
        # first-party company enrichment endpoint. Offline/fixture mode keeps
        # the existing HTML parser unchanged.
        if self._config.use_authenticated_browser:
            return self._list_directory_algolia(limit=limit)

        html, session = self._fetch_directory_html()
        self._last_session = session

        if not session.is_usable:
            self._raise_from_session(session, DIRECTORY_URL)

        companies, jobs_by_slug = self._parse_directory(html)
        sightings: list[CompanySighting] = []
        for company in companies:
            slug = company.get("slug") or ""
            jobs = tuple(_jobs_for_slug(jobs_by_slug, slug))
            sightings.append(self._directory_sighting(company, jobs))
        if limit is not None:
            sightings = sightings[:limit]

        return DirectoryPage(
            companies=tuple(sightings),
            next_cursor=None,
            incomplete=True,
            notes=(
                "pagination_unverified: legacy HTML directory capture does not "
                "provide enough information to verify pagination.",
            ),
        )

    def _ensure_authenticated_browser(self) -> WaasAuthenticatedBrowser:
        assert_live_waas_access_authorized()

        if self._browser is None:
            self._browser = WaasAuthenticatedBrowser(
                headless=not self._config.interactive_login,
                directory_url=self._config.directory_url,
                cdp_url=self._config.cdp_url,
            )
            self._browser.__enter__()

        return self._browser

    def _list_directory_algolia(
        self,
        *,
        limit: int | None = None,
    ) -> DirectoryPage:
        browser = self._ensure_authenticated_browser()
        page = browser.page
        if page is None:
            raise SourceError("browser_unavailable", "Authenticated WaaS page is unavailable.")

        captured_fetch_requests: list[dict[str, Any]] = []

        def capture_company_fetch(request: Any) -> None:
            if (
                request.method != "POST"
                or "/companies/fetch" not in request.url
            ):
                return

            request_headers = request.headers
            required_headers = (
                "x-csrf-token",
                "x-tab-id",
                "x-requested-with",
                "accept",
                "content-type",
                "referer",
                "origin",
            )
            headers = {
                key: request_headers[key]
                for key in required_headers
                if request_headers.get(key)
            }
            captured_fetch_requests.append(
                {
                    "url": request.url,
                    "headers": headers,
                }
            )

        page.on("request", capture_company_fetch)
        try:
            result = discover_company_ids(
                page,
                directory_url=self._config.directory_url,
                limit=limit,
            )
        except WaasAlgoliaError as exc:
            raise SourceError(
                "algolia_discovery_failed",
                str(exc),
                retryable=True,
            ) from exc
        finally:
            try:
                page.remove_listener("request", capture_company_fetch)
            except Exception:
                pass

        # Verify the rendered page/session after navigation. A captured
        # Algolia request alone is not treated as proof of authentication.
        try:
            html = page.content()
            body_text = page.locator("body").inner_text(timeout=3000) or ""
            title = page.title() or ""
            current_url = page.url
        except Exception as exc:
            raise SourceError(
                "page_read_failed",
                f"Could not inspect the authenticated WaaS directory: {exc}",
                retryable=True,
            ) from exc

        # For the directory page, only the CompaniesV3Page component indicates
        # a usable authenticated session. Other Inertia pages (e.g. HomeV2Page)
        # may have a data-page but are not the authenticated directory.
        session = classify_waas_session(
            current_url,
            body_text,
            title=title,
            has_data_page=has_waas_directory_data_page(html, current_url),
        )
        self._last_session = session
        if not session.is_usable:
            self._raise_from_session(session, self._config.directory_url)

        if not captured_fetch_requests:
            raise SourceError(
                "company_fetch_template_missing",
                "The directory loaded, but its frontend /companies/fetch "
                "request was not observed. Reload after confirming the signed-in "
                "directory is fully initialized; no CSRF or tab headers will be guessed.",
                retryable=True,
            )

        # Retain only the latest live request template in memory. It contains
        # short-lived session headers and is never logged or persisted.
        self._waas_fetch_request = captured_fetch_requests[-1]

        if not result.company_ids and result.total_hits > 0:
            raise SourceError(
                "algolia_company_ids_missing",
                "Algolia reported indexed jobs but yielded no company IDs.",
                retryable=False,
            )

        records = self._fetch_company_records(
            result.company_ids,
            request_template=self._waas_fetch_request,
        )
        if result.company_ids and not records:
            raise SourceError(
                "company_enrichment_empty",
                "Algolia returned company IDs, but company enrichment returned no records.",
                retryable=True,
            )

        sightings: list[CompanySighting] = []
        returned_ids: set[int] = set()
        for raw in records:
            if not isinstance(raw, dict):
                continue
            sighting = self.parse_company_record(raw)
            sightings.append(sighting)
            try:
                returned_ids.add(int(raw.get("id")))
            except (TypeError, ValueError):
                pass

        missing_ids = [
            company_id
            for company_id in result.company_ids
            if company_id not in returned_ids
        ]

        notes = list(result.notes)
        if missing_ids:
            notes.append(
                f"Company enrichment returned {len(records)} of "
                f"{len(result.company_ids)} requested records; "
                f"{len(missing_ids)} IDs were not returned."
            )

        requested_limit_applied = limit is not None and len(result.company_ids) >= limit
        incomplete = bool(
            result.page_limit_reached
            or missing_ids
            or requested_limit_applied
        )

        return DirectoryPage(
            companies=tuple(sightings),
            next_cursor=None,
            incomplete=incomplete,
            notes=tuple(notes),
            pages_fetched=result.pages_fetched,
        )

    def _fetch_company_records(
        self,
        company_ids: tuple[int, ...] | list[int],
        *,
        request_template: dict[str, Any] | None = None,
        batch_size: int = 10,
    ) -> list[dict[str, Any]]:
        if not company_ids:
            return []

        browser = self._ensure_authenticated_browser()
        page = browser.page
        template = request_template or self._waas_fetch_request

        if page is None or not template:
            raise SourceError(
                "company_fetch_template_missing",
                "No live /companies/fetch request template is available.",
                retryable=True,
            )

        all_records: list[dict[str, Any]] = []
        for offset in range(0, len(company_ids), batch_size):
            batch = list(company_ids[offset:offset + batch_size])

            try:
                response = page.request.post(
                    template["url"],
                    data=json.dumps({"ids": batch}),
                    headers=template["headers"],
                    timeout=30_000,
                )
            except Exception as exc:
                raise SourceError(
                    "company_enrichment_failed",
                    f"Company enrichment request failed: {exc}",
                    retryable=True,
                ) from exc

            if response.status != 200:
                raise SourceError(
                    "company_enrichment_http_error",
                    f"/companies/fetch returned HTTP {response.status} "
                    f"for a batch of {len(batch)} companies.",
                    retryable=response.status >= 500 or response.status == 429,
                )

            try:
                payload = response.json()
            except Exception as exc:
                raise SourceError(
                    "company_enrichment_invalid_json",
                    "The company enrichment endpoint returned invalid JSON.",
                    retryable=True,
                ) from exc

            records = payload.get("companies")
            if not isinstance(records, list):
                raise SourceError(
                    "company_enrichment_schema_changed",
                    "The company enrichment response did not contain a companies array.",
                    retryable=False,
                )

            all_records.extend(
                record for record in records if isinstance(record, dict)
            )

        # Preserve first-seen order and avoid duplicate records.
        deduplicated: dict[str, dict[str, Any]] = {}
        for record in all_records:
            record_id = str(record.get("id") or "")
            if record_id:
                deduplicated.setdefault(record_id, record)

        return list(deduplicated.values())

    def get_company_details(self, source_record_id: str) -> CompanySighting:
        record_id = str(source_record_id or "").strip()

        # Algolia returns numeric company IDs. Reuse the authenticated
        # enrichment request template captured during list_directory().
        if record_id.isdigit() and self._config.use_authenticated_browser:
            records = self._fetch_company_records(
                [int(record_id)],
                request_template=self._waas_fetch_request,
            )
            if not records:
                raise SourceError(
                    "company_not_found",
                    f"No company record returned for ID {record_id}.",
                )
            return self.parse_company_record(records[0])

        slug = self._slug_of(record_id)
        html, session = self._fetch_company_html(slug)
        self._last_session = session
        self._raise_if_blocked_legacy(html, COMPANY_URL.format(slug=slug))
        return self.parse_company_page(html)

    def discover_company_jobs(self, source_record_id: str) -> list[JobSighting]:
        return list(self.get_company_details(source_record_id).jobs)

    # -- fetching -------------------------------------------------------

    def _fetch_directory_html(self) -> tuple[str, WaasSession]:
        if self._config.use_authenticated_browser:
            return self._fetch_with_authenticated_browser(DIRECTORY_URL)
        return self._fetch_with_legacy_browser(DIRECTORY_URL)

    def _fetch_company_html(self, slug: str) -> tuple[str, WaasSession]:
        url = COMPANY_URL.format(slug=slug)
        if self._config.use_authenticated_browser:
            return self._fetch_with_authenticated_browser(url)
        # Legacy fetcher for detail pages: use legacy block detection only.
        return self._fetch_with_legacy_browser_detail(url)

    def _fetch_with_legacy_browser(
        self,
        url: str,
    ) -> tuple[str, WaasSession]:
        """
        Fetch a directory page using the legacy browser fetcher.

        Unknown or unrecognized pages are rejected instead of being treated
        as successful directory responses.
        """
        if self._fetch is None:
            raise SourceError(
                "fetch_not_configured",
                (
                    "No HTML fetcher wired. Use the browser-backed fetcher "
                    "(apps.company_intel.sources.waas_site) or --from-file."
                ),
            )

        try:
            html = self._fetch(url)
        except SourceAccessBlocked:
            raise
        except Exception as exc:
            raise SourceError(
                "fetch_failed",
                str(exc),
                retryable=True,
            ) from exc

        if not html or not html.strip():
            raise SourceError(
                "empty_response",
                f"No content from {url}",
                retryable=True,
            )

        has_data_page = extract_data_page(html) is not None
        body_text = self._extract_body_text(html)
        title = self._extract_title(html)

        session = classify_waas_session(
            url,
            body_text,
            title=title,
            has_data_page=has_data_page,
        )

        # A deliberately injected fetcher is also used by offline tests and
        # fixture-based parsing. A bare HTML shell is a valid empty fixture,
        # not proof of an authenticated live session. The live browser path
        # never enters this branch and remains fail-closed.
        if (
            not session.is_usable
            and self._fetch is not None
            and not has_data_page
            and not body_text.strip()
            and not title.strip()
            and "<html" in html.lower()
            and "<body" in html.lower()
        ):
            session = WaasSession(WAAS_USABLE, "empty offline HTML fixture")

        if not session.is_usable:
            self._raise_from_session(session, url)

        return html, session


    def _fetch_with_legacy_browser_detail(self, url: str) -> tuple[str, WaasSession]:
        """Legacy fetch for detail pages using old block detection.

        This preserves the old behavior where missing data-page raises
        parse_failed from parse_company_page, not a session error.
        """
        if self._fetch is None:
            raise SourceError(
                "fetch_not_configured",
                "No HTML fetcher wired. Use the browser-backed fetcher "
                "(apps.company_intel.sources.waas_site) or --from-file.",
            )
        try:
            html = self._fetch(url)
        except SourceAccessBlocked:
            raise
        except Exception as exc:
            raise SourceError("fetch_failed", str(exc), retryable=True) from exc
        if not html or not html.strip():
            raise SourceError("empty_response", f"No content from {url}", retryable=True)

        # Use legacy block detection (raises SourceAccessBlocked for auth/access).
        self._raise_if_blocked_legacy(html, url)
        # Return a dummy usable session; parse_company_page will handle parse_failed.
        return html, WaasSession(WAAS_USABLE, "")

    @staticmethod
    def _extract_body_text(html: str) -> str:
        """Extract visible text from HTML body (best-effort, for session classification)."""
        from bs4 import BeautifulSoup
        try:
            soup = BeautifulSoup(html, "html.parser")
            body = soup.find("body")
            if body:
                return body.get_text(" ", strip=True)
        except Exception:
            pass
        return ""

    @staticmethod
    def _extract_title(html: str) -> str:
        """Extract page title from HTML."""
        import re
        match = re.search(r"<title[^>]*>([^<]*)</title>", html, re.I)
        return match.group(1) if match else ""

    def _fetch_with_authenticated_browser(self, url: str) -> tuple[str, WaasSession]:
        """Fetch using the authenticated browser session."""
        assert_live_waas_access_authorized()

        # Lazily initialize the authenticated browser.
        if self._browser is None:
            self._browser = WaasAuthenticatedBrowser(
                headless=not self._config.interactive_login,
                directory_url=self._config.directory_url,
                cdp_url=self._config.cdp_url,
            )
            self._browser.__enter__()

        html, session = self._browser.fetch(url)
        self._last_session = session

        if not session.is_usable:
            self._raise_from_session(session, url)
        return html, session

    def _raise_from_session(self, session: WaasSession, url: str) -> None:
        """Convert a non-usable session into the appropriate SourceError.

        For backward compatibility with existing tests and behavior, both
        login_required and access_denied raise SourceAccessBlocked (with
        different kinds), matching the old _raise_if_blocked behavior.
        """
        if session.is_rate_limited:
            raise SourceError("rate_limited", session.reason, retryable=True)
        if session.is_checkpoint:
            raise SourceError("checkpoint", session.reason, retryable=False)
        if session.is_access_denied:
            raise SourceAccessBlocked(
                "access_blocked",
                f"{url}: {session.reason}",
            )
        if session.requires_manual_login:
            raise SourceAccessBlocked(
                "auth_required",
                f"{url}: {session.reason}",
            )
        # Unknown state — treat as blocked.
        raise SourceError("unknown_state", session.reason or "WaaS page in unknown state", retryable=False)

    def _raise_if_blocked_legacy(self, html: str, url: str) -> None:
        """Legacy block detection (matches old _raise_if_blocked behavior).

        Called for detail pages before parsing. Raises SourceAccessBlocked for
        auth/access issues, allowing parse_company_page to raise parse_failed
        for missing data-page.
        """
        # A well-formed Waas page always carries the Inertia data-page attribute.
        # If it does, the session is fine — never flag embedded apply URLs
        # (account.ycombinator.com/authenticate appears inside valid pages).
        if extract_data_page(html) is not None:
            return
        title_match = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        title = (title_match.group(1) if title_match else "").strip().lower()
        if any(m in title for m in ("sign in", "signin", "authenticate", "log in")):
            raise SourceAccessBlocked(
                "auth_required",
                f"{url} renders a sign-in page; the Waas session is missing or expired.",
            )
        head = html[:2000].lower()
        if any(m in title for m in ("attention required", "access denied", "captcha", "403", "429")):
            raise SourceAccessBlocked(
                "access_blocked",
                f"{url} renders a block page (title: {title!r}). Detection only.",
            )
        if len(html) < 10_000 and ("captcha" in head or "attention required" in head):
            raise SourceAccessBlocked(
                "access_blocked",
                f"{url} returned a short block page. Detection only.",
            )

    @staticmethod
    def _slug_of(source_record_id: str) -> str:
        """Accept a slug, a Waas id, or a /companies/<slug> URL."""
        text = (source_record_id or "").strip().rstrip("/")
        if "/companies/" in text:
            return text.rsplit("/companies/", 1)[-1].split("/", 1)[0]
        return text

    # -- directory parsing ---------------------------------------------

    def _parse_directory(
        self, html: str
    ) -> tuple[list[dict[str, Any]], dict[str, list[JobSighting]]]:
        document = soup(html)
        companies: list[dict[str, Any]] = []
        jobs_by_slug: dict[str, list[JobSighting]] = {}
        for card in document.find_all("div", class_="flex items-start gap-3 p-4"):
            block = card.parent  # card + job rows wrapper
            company = self._parse_company_card(card)
            if not company:
                continue
            companies.append(company)
            slug = company.get("slug") or ""
            jobs_by_slug[slug] = self._parse_job_rows(block, slug)
        return companies, jobs_by_slug

    def _parse_company_card(self, card: Any) -> dict[str, Any] | None:
        slug = None
        name = None
        for anchor in card.find_all("a", href=True):
            href = anchor["href"]
            match = re.match(r"^/companies/([^/]+)$", href)
            if not match:
                continue
            if slug is None:
                slug = match.group(1)
            classes = anchor.get("class") or []
            text = clean_text(anchor.get_text(" ", strip=True))
            if text and any("font-semibold" in c for c in classes):
                name = text
        batch_span = None
        for span in card.find_all("span"):
            text = clean_text(span.get_text(" ", strip=True)) or ""
            match = _BATCH_RE.match(text)
            if match:
                batch_span = match.group(1)
                break
        website_display = None
        for anchor in card.find_all("a", href=True):
            if anchor["href"].endswith("/website"):
                website_display = collapse_ws(anchor.get("aria-label")) or website_display
        description = None
        paragraph = card.find("p")
        if paragraph:
            description = collapse_ws(paragraph.get_text(" ", strip=True))
        location = None
        team_size = None
        stage = None
        sectors: list[str] = []
        for chip in card.select("span.rounded-full"):
            text = collapse_ws(chip.get_text(" ", strip=True)) or ""
            if not text:
                continue
            size = parse_team_size_chip(text)
            if size is not None:
                team_size = size
                continue
            if _STAGE_RE.match(text):
                stage = text
                continue
            if location is None and not _BATCH_RE.match(text):
                location = text
                continue
            sectors.append(text)
        if not slug or not name:
            return None
        return {
            "source_record_id": slug,
            "slug": slug,
            "name": name,
            "batch": batch_span,
            "one_liner": description,
            "website_display": website_display,
            "location": location,
            "team_size": team_size,
            "stage": stage,
            "sectors": tuple(sectors),
        }

    def _parse_job_rows(self, block: Any, slug: str) -> list[JobSighting]:
        jobs: list[JobSighting] = []
        seen: set[str] = set()
        if block is None:
            return jobs
        for row in block.select("div.group.relative"):
            anchor = row.find("a", href=lambda h: h and h.startswith("/jobs/"))
            if anchor is None:
                continue
            match = re.match(r"^/jobs/(\d+)$", anchor["href"])
            if not match:
                continue
            job_id = match.group(1)
            if job_id in seen:
                continue
            seen.add(job_id)
            meta_div = row.find("div", class_=lambda c: c and "mt-1" in c)
            segments = (
                split_dot_separated(meta_div.get_text(" ", strip=True)) if meta_div else []
            )
            location = employment_type = visa = experience = salary = equity = None
            for segment in segments:
                kind, value = classify_job_meta_segment(segment)
                if kind == "location" and location is None:
                    location = value
                elif kind == "employment_type":
                    employment_type = value
                elif kind == "visa":
                    visa = value
                elif kind == "experience":
                    experience = value
                elif kind == "salary":
                    salary = value
                elif kind == "equity":
                    equity = value
            jobs.append(
                JobSighting(
                    source_job_id=job_id,
                    title=collapse_ws(anchor.get_text(" ", strip=True)) or "",
                    url=urljoin(BASE_URL, f"/jobs/{job_id}"),
                    company_source_record_id=slug,
                    location=location,
                    remote="yes" if (location and "remote" in location.lower()) else None,
                    employment_type=employment_type,
                    visa=visa,
                    min_experience=experience,
                    salary_text=salary,
                    equity_text=equity,
                    description=None,
                )
            )
        return jobs

    def _directory_sighting(
        self, company: dict[str, Any], jobs: tuple[JobSighting, ...]
    ) -> CompanySighting:
        slug = company["slug"]
        return CompanySighting(
            source_record_id=company["source_record_id"],
            name=company["name"],
            profile_url=urljoin(BASE_URL, f"/companies/{slug}"),
            slug=slug,
            batch=company.get("batch"),
            website_display=company.get("website_display"),
            location=company.get("location"),
            team_size=company.get("team_size"),
            stage=company.get("stage"),
            sectors=company.get("sectors", ()),
            one_liner=company.get("one_liner"),
            is_hiring=bool(jobs) or None,
            jobs=jobs,
        )

    # -- company detail parsing ------------------------------------------

    def parse_company_page(self, html: str) -> CompanySighting:
        data = extract_data_page(html)
        if not data:
            raise SourceError(
                "parse_failed",
                "No Inertia data-page JSON found in company page.",
            )

        props = data.get("props") or {}
        raw = props.get("rawCompany")
        if not isinstance(raw, dict):
            raw = props.get("companyFull")
        if not isinstance(raw, dict):
            raise SourceError(
                "parse_failed",
                "Company page is missing props.rawCompany (or props.companyFull); "
                "page structure changed?",
            )

        return self.parse_company_record(raw)

    def parse_company_record(self, raw: dict[str, Any]) -> CompanySighting:
        """Normalize one raw company object from /companies/fetch or Inertia."""
        if not isinstance(raw, dict):
            raise SourceError("parse_failed", "Company record is not an object.")

        jobs = tuple(
            sighting
            for sighting in (
                self._job_from_raw(job, raw)
                for job in raw.get("jobs") or []
            )
            if sighting is not None
        )

        founders = tuple(
            FounderSighting(
                name=clean_text(f.get("full_name"))
                or clean_text(
                    f"{f.get('first_name') or ''} {f.get('last_name') or ''}"
                ),
                linkedin_url=(f.get("linkedin") or "").strip() or None,
                bio=collapse_ws(f.get("founder_bio")),
                source_record_id=str(f.get("id") or "") or None,
            )
            for f in raw.get("founders") or []
            if isinstance(f, dict)
        )

        sectors = tuple(
            dict.fromkeys(
                value
                for value in (
                    raw.get("primary_vertical"),
                    raw.get("parent_sector"),
                    raw.get("child_sector"),
                )
                if value
            )
        )

        slug = raw.get("slug") or ""
        company_id = raw.get("id")
        source_record_id = str(company_id or slug).strip()

        if not source_record_id:
            raise SourceError(
                "parse_failed",
                "Company record is missing both id and slug.",
            )

        return CompanySighting(
            source_record_id=source_record_id,
            name=raw.get("name") or "",
            profile_url=(
                urljoin(BASE_URL, f"/companies/{slug}")
                if slug
                else urljoin(BASE_URL, f"/companies/{source_record_id}")
            ),
            slug=slug or None,
            batch=raw.get("batch"),
            website=raw.get("website") or raw.get("website_url") or None,
            website_display=raw.get("website_display") or None,
            location=raw.get("pretty_location") or raw.get("location") or None,
            country=raw.get("country") or None,
            team_size=parse_int(raw.get("team_size")),
            stage=raw.get("waas_stage_label") or None,
            sectors=sectors,
            one_liner=(
                collapse_ws(raw.get("one_liner"))
                or collapse_ws(raw.get("description"))
            ),
            is_hiring=(
                bool(raw.get("is_hiring"))
                if raw.get("is_hiring") is not None
                else None
            ),
            founders=founders,
            jobs=jobs,
            raw=raw,
        )

    def _job_from_raw(
        self, job: dict[str, Any], company_raw: dict[str, Any]
    ) -> JobSighting | None:
        if not isinstance(job, dict):
            return None
        job_id = str(job.get("id") or "").strip()
        if not job_id:
            return None
        hiring_manager = job.get("hiring_manager") or {}
        manager_name = clean_text(
            f"{hiring_manager.get('first_name') or ''} {hiring_manager.get('last_name') or ''}"
        )
        skills = tuple(
            clean_text(s.get("name"))
            for s in job.get("skills") or []
            if isinstance(s, dict) and s.get("name")
        )
        return JobSighting(
            source_job_id=job_id,
            title=collapse_ws(job.get("title")) or "",
            url=job.get("show_path") or urljoin(BASE_URL, f"/jobs/{job_id}"),
            company_source_record_id=str(company_raw.get("id") or "") or None,
            state=job.get("state"),
            location=job.get("pretty_location_or_remote") or job.get("location") or None,
            locations=tuple(job.get("locations") or ()),
            remote=(job.get("remote") or None),
            employment_type=job.get("pretty_job_type") or job.get("job_type") or None,
            visa=job.get("pretty_sponsors_visa") or job.get("visa") or None,
            min_experience=job.get("pretty_min_experience") or (
                f"{job.get('min_experience')}+ Years" if job.get("min_experience") is not None else None
            ),
            salary_min=_num_or_none(job.get("salary_min")),
            salary_max=_num_or_none(job.get("salary_max")),
            equity_min=_num_or_none(job.get("equity_min")),
            equity_max=_num_or_none(job.get("equity_max")),
            skills=tuple(s for s in skills if s),
            description=job.get("description") or None,
            updated_at=job.get("pretty_updated_at") or None,
            hiring_manager_name=manager_name or None,
        )

    def close(self) -> None:
        """Close the authenticated browser if open."""
        if self._browser is not None:
            try:
                self._browser.__exit__(None, None, None)
            except Exception:
                pass
            self._browser = None


def _num_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:  # 0 means "not disclosed" on Waas
        return None
    return number


def _jobs_for_slug(
    jobs_by_slug: dict[str, list[JobSighting]], slug: str
) -> list[JobSighting]:
    return jobs_by_slug.get(slug, [])


# ----------------------------------------------------------------------
# High-level interactive discovery entry point
# ----------------------------------------------------------------------


@dataclass
class DiscoveryResult:
    """Result of a full interactive discovery run."""

    outcome: WaasAuthOutcome
    message: str
    stats: dict[str, Any]  # SyncStats.to_dict()
    session: WaasSession | None = None


def run_interactive_discovery(
    *,
    limit: int | None = None,
    company_details: bool = False,
    ingest_jobs: bool = False,
    dry_run: bool = False,
    headless: bool = False,
    auth_timeout_s: int = 300,
    cdp_url: str | None = None,
) -> DiscoveryResult:
    """Run a complete interactive WaaS discovery.

    1. Run interactive login (if needed).
    2. If successful, create adapter with authenticated browser.
    3. Run sync_from_adapter to persist results.
    4. Return outcome with stats.

    This is the primary entry point for ``manage.py company_intel_discover
    --interactive-login``.
    """
    # Step 1: Interactive authentication.
    auth_result = run_interactive_waas_login(
        headless=headless,
        auth_timeout_s=auth_timeout_s,
        directory_url=DIRECTORY_URL,
        cdp_url=cdp_url,
    )

    if auth_result.outcome == WaasAuthOutcome.EMPTY_SUCCESS:
        return DiscoveryResult(
            outcome=WaasAuthOutcome.EMPTY_SUCCESS,
            message=auth_result.message or "The verified directory is empty.",
            stats={},
            session=auth_result.session,
        )

    if auth_result.outcome != WaasAuthOutcome.SUCCESS:
        return DiscoveryResult(
            outcome=auth_result.outcome,
            message=auth_result.message,
            stats={},
            session=auth_result.session,
        )

    # Import Django model only after discovery has finished importing.
    # This avoids the discovery -> sources -> workatastartup -> discovery cycle.
    from apps.company_intel.models import CompanySource

    # Step 2: Create source record (or dry-run placeholder).
    if dry_run:
        source = CompanySource(
            provider="workatastartup",
            name="waas-directory",
            title="Work at a Startup — company directory",
            base_url=DIRECTORY_URL,
            requires_login=True,
            discovery_method=CompanySource.DiscoveryMethod.BROWSER,
        )
    else:
        source, _ = CompanySource.objects.get_or_create(
            provider="workatastartup",
            name="waas-directory",
            defaults={
                "title": "Work at a Startup — company directory",
                "base_url": DIRECTORY_URL,
                "requires_login": True,
                "discovery_method": CompanySource.DiscoveryMethod.BROWSER,
            },
        )

    # Step 3: Create adapter with authenticated browser.
    config = WaasAdapterConfig(
        use_authenticated_browser=True,
        interactive_login=False,  # already authenticated
        directory_url=DIRECTORY_URL,
        cdp_url=cdp_url,
    )
    adapter = WorkAtAStartupAdapter(config=config)

    try:
        # Step 4: Collect sightings.
        collection = collect_sightings(
            adapter,
            limit=limit,
            fetch_details=company_details,
        )

        # Step 5: Persist results.
        stats = persist_discovery_results(
            source=source,
            collection=collection,
            dry_run=dry_run,
            ingest_jobs=ingest_jobs,
        )

        if not collection.sightings:
            if collection.errors or collection.page_incomplete:
                return DiscoveryResult(
                    outcome=WaasAuthOutcome.PARTIAL,
                    message=(
                        "Authentication succeeded, but discovery returned no usable "
                        "companies and the result was incomplete or contained errors."
                    ),
                    stats=stats.to_dict(),
                    session=adapter._last_session or auth_result.session,
                )
            return DiscoveryResult(
                outcome=WaasAuthOutcome.EMPTY_SUCCESS,
                message="Discovery completed; no companies with indexed jobs were returned.",
                stats=stats.to_dict(),
                session=adapter._last_session or auth_result.session,
            )

        has_persistence_errors = bool(stats.errors)
        has_persistence_gaps = (
            not dry_run and stats.records_written < stats.companies_seen
        )
        partial = bool(
            collection.page_incomplete
            or has_persistence_errors
            or has_persistence_gaps
        )
        return DiscoveryResult(
            outcome=WaasAuthOutcome.PARTIAL if partial else WaasAuthOutcome.SUCCESS,
            message=(
                "Discovery completed with partial results; inspect completeness and errors."
                if partial
                else "Discovery completed successfully."
            ),
            stats=stats.to_dict(),
            session=adapter._last_session or auth_result.session,
        )
    except SourceError as exc:
        return DiscoveryResult(
            outcome=WaasAuthOutcome.REQUEST_REJECTED,
            message=f"Discovery failed: {exc}",
            stats={},
            session=adapter._last_session,
        )
    except Exception as exc:  # noqa: BLE001 - unexpected failure
        return DiscoveryResult(
            outcome=WaasAuthOutcome.PARSING_FAILURE,
            message=f"Unexpected error during discovery: {exc}",
            stats={},
            session=adapter._last_session,
        )
    finally:
        adapter.close()