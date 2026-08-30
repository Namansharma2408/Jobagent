"""Daily monitoring of company career pages.

PageMonitor visits every enabled page from the registry, extracts the
postings currently listed (using the exact same discovery logic as the
application agent), fingerprints them, and diffs against the SQLite
snapshot. Jobs never seen before are returned as "new openings"; the
daily runner decides which of them to apply to.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import Page

from apps.jobboards.career_pages import CareerPageAgent, parse_labeled_pages
from apps.jobboards.page_store import (
    PageEntry,
    PagesStore,
    company_from_url,
    job_fingerprint,
    utc_now,
)
from apps.jobboards.search import JobCard


CHALLENGE_URL_MARKERS = (
    "captcha",
    "checkpoint",
    "challenge",
    "verify",
)

SETTLE_MS = 2_000
GOTO_TIMEOUT_MS = 30_000


@dataclass
class PageCheckResult:
    url: str
    company: str = ""
    platform: str = "generic"
    status: str = "unknown"          # ok | empty | broken
    http_status: int | None = None
    job_count: int = 0
    new_count: int = 0
    error: str = ""


@dataclass
class ScanSummary:
    started_at: str = ""
    finished_at: str = ""
    pages_checked: int = 0
    total_jobs_seen: int = 0
    results: list[PageCheckResult] = field(default_factory=list)
    new_jobs: list[tuple[str, JobCard]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "pages_checked": self.pages_checked,
            "total_jobs_seen": self.total_jobs_seen,
            "new_openings": len(self.new_jobs),
            "pages": [
                {
                    "url": r.url,
                    "company": r.company,
                    "platform": r.platform,
                    "status": r.status,
                    "http_status": r.http_status,
                    "jobs": r.job_count,
                    "new": r.new_count,
                    "error": r.error,
                }
                for r in self.results
            ],
        }


def sync_store_from_file(
    store: PagesStore,
    pages_path: Path,
    agent: CareerPageAgent,
) -> dict[str, int]:
    """Mirror config/career_pages.txt into the SQLite registry."""

    entries: list[PageEntry] = []

    for raw_url, label in parse_labeled_pages(pages_path):

        url = raw_url.rstrip("/")
        if not url.startswith("http"):
            continue

        entries.append(
            PageEntry(
                url=url,
                company=label or company_from_url(url),
                platform=agent.detect_platform(url),
            )
        )

    return store.sync_registry(entries)


class PageMonitor:
    """Scans all registered career pages and detects new openings."""

    def __init__(
        self,
        ctx,
        store: PagesStore,
        agent: CareerPageAgent,
    ) -> None:
        self.ctx = ctx
        self.store = store
        self.agent = agent

    # ----------------------------------------------------
    # Single page check
    # ----------------------------------------------------

    def check_page(
        self,
        page: Page,
        url: str,
        *,
        label: str = "",
        register: bool = True,
    ) -> tuple[PageCheckResult, list[tuple[str, JobCard]]]:
        result = PageCheckResult(url=url, company=label)

        result.platform = self.agent.detect_platform(url)

        stored = {row["url"]: row for row in self.store.all_pages()}
        if url in stored and stored[url]["company"]:
            result.company = stored[url]["company"]

        http_status: int | None = None
        goto_error = ""

        try:
            response = page.goto(
                url,
                wait_until="commit",
                timeout=GOTO_TIMEOUT_MS,
            )
            if response is not None:
                http_status = getattr(response, "status", None)
        except Exception as exc:
            goto_error = f"{type(exc).__name__}: {exc}"

        try:
            page.wait_for_timeout(SETTLE_MS)
        except Exception:
            pass

        final_url = ""
        try:
            final_url = (page.url or "").lower()
        except Exception:
            pass

        target_host = _host_of(url.lower())

        # A goto exception only means failure when we did not even
        # reach the target host; slow SPAs often exceed timeouts
        # after the navigation has committed.
        committed = final_url.startswith("http") and (
            target_host in final_url
        )

        if goto_error and not committed:
            result.status = "broken"
            result.error = goto_error
            self._persist(result, scanned=True)
            return result, []

        if any(marker in final_url for marker in CHALLENGE_URL_MARKERS):
            result.status = "broken"
            result.error = "challenge/captcha redirect detected"
            result.http_status = http_status
            self._persist(result, scanned=True)
            return result, []

        if http_status is not None and http_status >= 400:
            result.status = "broken"
            result.error = f"http {http_status}"
            result.http_status = http_status
            self._persist(result, scanned=True)
            return result, []

        _, jobs = self.agent.extract_jobs_for_url(
            page,
            url,
            filter_by_keywords=False,
        )

        result.http_status = http_status
        result.job_count = len(jobs)

        new_here: list[tuple[str, JobCard]] = []

        for job in jobs:

            fallback_company = (
                job.company
                or result.company
                or company_from_url(url)
            )

            key = job_fingerprint(
                platform=result.platform,
                company=fallback_company,
                raw_id=job.job_id.rsplit(":", 1)[-1],
                title=job.title,
                href_or_url=job.url,
            )

            is_new = False
            if register:
                is_new = self.store.register_seen(
                    key,
                    page_url=url.rstrip("/"),
                    title=job.title,
                    company=fallback_company,
                    job_url=job.url,
                )

            if is_new:
                new_here.append((key, job))

        result.status = "ok" if jobs else "empty"
        result.new_count = len(new_here)

        self._persist(result, scanned=True)

        return result, new_here

    # ----------------------------------------------------
    # Full scan
    # ----------------------------------------------------

    def scan(
        self,
        *,
        limit_pages: int | None = None,
        only_urls: list[str] | None = None,
    ) -> ScanSummary:
        summary = ScanSummary(started_at=utc_now())

        if self.agent.page is None:
            self.agent.page = self.ctx.context.new_page()

        page = self.agent.page

        wanted = (
            {u.rstrip("/") for u in only_urls}
            if only_urls
            else None
        )

        pages = [
            row
            for row in self.store.enabled_pages()
            if wanted is None or row["url"].rstrip("/") in wanted
        ]

        if limit_pages is not None:
            pages = pages[:limit_pages]

        print(f"[monitor] scanning {len(pages)} page(s)...")

        for row in pages:

            url = row["url"]
            label = row["company"] or ""

            try:
                result, new_here = self.check_page(
                    page,
                    url,
                    label=label,
                )
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                result = PageCheckResult(
                    url=url,
                    company=label,
                    platform=self.agent.detect_platform(url),
                    status="broken",
                    error=f"{type(exc).__name__}: {exc}",
                )
                self._persist(result, scanned=True)
                new_here = []

            summary.pages_checked += 1
            summary.total_jobs_seen += result.job_count
            summary.results.append(result)
            summary.new_jobs.extend(new_here)

            line = (
                f"[monitor] {result.company or url}: "
                f"{result.status} jobs={result.job_count} "
                f"new={result.new_count}"
            )
            if result.error:
                line += f" error={result.error}"
            print(line)

        summary.finished_at = utc_now()
        self.store.set_meta("last_scan_at", summary.finished_at)
        return summary

    # ----------------------------------------------------
    # Internals
    # ----------------------------------------------------

    def _persist(
        self,
        result: PageCheckResult,
        *,
        scanned: bool,
    ) -> None:
        try:
            self.store.record_health(
                result.url,
                status=result.status,
                http_status=result.http_status,
                error=result.error,
                job_count=result.job_count,
                scanned=scanned,
            )
            self.store.set_platform(result.url, result.platform)
        except Exception as exc:
            print(f"[monitor] store update failed: {exc}")


def _host_of(url: str) -> str:
    parts = url.split("/")
    return parts[2] if len(parts) > 2 else ""
