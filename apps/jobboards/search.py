from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Iterator
from urllib.parse import (
    parse_qs,
    quote,
    urlencode,
    urlparse,
)

from playwright.sync_api import Page

from apps.jobboards.remote_filter import check_job_remote, remote_only_enabled


# ============================================================
# Constants
# ============================================================

JOB_TYPE_CODES = {
    "Full-time": "F",
    "Part-time": "P",
    "Contract": "C",
    "Internship": "I",
    "Temporary": "T",
}

SEARCH_BASE = (
    "https://www.linkedin.com/jobs/search-results/"
)

JOB_LINK_SELECTOR = (
    "a[href*='/jobs/view/']"
)


# ============================================================
# Data model
# ============================================================


@dataclass
class JobCard:
    job_id: str
    title: str
    company: str
    url: str
    salary_text: str = ""
    parsed_salary: float | None = None
    search_keyword: str = ""
    location: str = ""

Job = JobCard


# ============================================================
# URL
# ============================================================


def build_search_url(
    keyword: str,
    location: str,
    job_types: list[str],
    easy_apply_only: bool,
) -> str:

    params: dict[str, str] = {
        "keywords": keyword,
        "location": location,
    }

    codes = [
        JOB_TYPE_CODES[job_type]
        for job_type in job_types
        if job_type in JOB_TYPE_CODES
    ]

    if codes:
        params["f_JT"] = ",".join(codes)

    # LinkedIn workplace filter: f_WT=2 restricts the
    # search to remote jobs server-side.
    if remote_only_enabled():
        params["f_WT"] = "2"

    if easy_apply_only:
        params["f_AL"] = "true"

    query = urlencode(
        params,
        quote_via=quote,
    )

    return f"{SEARCH_BASE}?{query}"

# ============================================================
# Salary
# ============================================================


def parse_salary(
    text: str,
) -> float | None:

    if not text:
        return None

    cleaned = (
        text
        .replace(",", "")
        .replace("₹", "")
        .replace("$", "")
        .replace("INR", "")
        .strip()
    )

    match = re.search(
        r"(?<![\w.])"
        r"(\d+(?:\.\d+)?)"
        r"\s*"
        r"(K|M|L|LPA)?"
        r"(?:\s*/?\s*"
        r"(yr|year|month|mo|hr|hour))?",
        cleaned,
        re.I,
    )

    if not match:
        return None

    try:
        number = float(
            match.group(1)
        )
    except (
        TypeError,
        ValueError,
    ):
        return None

    multiplier = (
        match.group(2) or ""
    ).lower()

    if multiplier == "k":
        number *= 1_000

    elif multiplier == "m":
        number *= 1_000_000

    elif multiplier in {
        "l",
        "lpa",
    }:
        number *= 100_000

    period = (
        match.group(3) or "yr"
    ).lower()

    if period in {
        "hr",
        "hour",
    }:
        number *= 40 * 52

    elif period in {
        "month",
        "mo",
    }:
        number *= 12

    return number


# ============================================================
# Job ID
# ============================================================


def _job_id_from_href(
    href: str,
) -> str | None:

    if not href:
        return None

    match = re.search(
        r"/jobs/view/(\d+)",
        href,
    )

    if match:
        return match.group(1)

    parsed = urlparse(href)

    params = parse_qs(
        parsed.query
    )

    for key in (
        "currentJobId",
        "currentJobID",
        "jobId",
        "job_id",
    ):

        values = params.get(
            key,
            [],
        )

        if not values:
            continue

        match = re.search(
            r"\d+",
            values[0],
        )

        if match:
            return match.group(0)

    return None


# ============================================================
# Direct job URL
# ============================================================


def _direct_job_url(
    job_id: str,
) -> str:

    return (
        "https://www.linkedin.com/jobs/view/"
        f"{job_id}/"
    )


# ============================================================
# Title cleanup
# ============================================================


def _clean_title(
    text: str,
) -> str:

    text = re.sub(
        r"\s+",
        " ",
        text,
    ).strip()

    bad_prefixes = (
        "try premium",
        "linkedin",
        "jobs",
    )

    lowered = text.lower()

    for prefix in bad_prefixes:

        if lowered.startswith(
            prefix
        ):
            return ""

    return text


# ============================================================
# Search link parser
# ============================================================


def _parse_search_link(
    link: dict[str, str],
    keyword: str,
) -> JobCard | None:

    href = link.get(
        "href",
        "",
    )

    # Only direct LinkedIn job links.
    if "/jobs/view/" not in href:
        return None

    job_id = _job_id_from_href(
        href
    )

    if not job_id:
        return None

    text = re.sub(
        r"\s+",
        " ",
        link.get(
            "text",
            "",
        ),
    ).strip()

    if not text:
        return None

    title = _clean_title(
        text
    )

    if not title:
        return None

    salary_match = re.search(
        r"(?:₹|\$|INR)?\s*"
        r"\d+(?:[.,]\d+)?"
        r"(?:\s*(?:K|M|L|LPA))?"
        r"(?:\s*/?\s*"
        r"(?:yr|year|month|mo|hr|hour))?",
        text,
        re.I,
    )

    salary_text = (
        salary_match.group(0)
        if salary_match
        else ""
    )

    # We intentionally do not derive company from arbitrary
    # search-link text.
    company = ""

    return JobCard(
        job_id=job_id,
        title=title[:200],
        company=company[:160],
        url=_direct_job_url(
            job_id
        ),
        salary_text=salary_text,
        parsed_salary=parse_salary(
            salary_text
        ),
        search_keyword=keyword,
    )


# ============================================================
# DOM extraction
# ============================================================


def _extract_job_links(
    page: Page,
) -> list[dict[str, str]]:

    links = page.locator(
        JOB_LINK_SELECTOR
    )

    result: list[
        dict[str, str]
    ] = []

    for index in range(
        links.count()
    ):

        link = links.nth(
            index
        )

        try:

            if not link.is_visible():
                continue

            href = (
                link.get_attribute(
                    "href"
                )
                or ""
            )

            if "/jobs/view/" not in href:
                continue

            text = (
                link.inner_text(
                    timeout=1000
                )
                .strip()
            )

            if not text:
                continue

            result.append(
                {
                    "href": href,
                    "text": text,
                }
            )

        except Exception:
            continue

    return result


# ============================================================
# URL / page state helpers
# ============================================================


def _is_linkedin_jobs_page(
    page: Page,
) -> bool:

    try:

        url = page.url.lower()

    except Exception:
        return False

    return (
        "linkedin.com/jobs" in url
        or "linkedin.com/jobs/search" in url
        or "linkedin.com/jobs/search-results"
        in url
    )


def _page_has_job_links(
    page: Page,
) -> bool:

    try:
        return (
            page.locator(
                JOB_LINK_SELECTOR
            ).count()
            > 0
        )
    except Exception:
        return False


# ============================================================
# Search navigation
# ============================================================


def _goto_search(
    page: Page,
    url: str,
    *,
    timeout_ms: int = 30_000,
    settle_ms: int = 1_500,
) -> bool:
    """
    Navigate to a LinkedIn search page.

    Important:
    We do not treat DOMContentLoaded as proof that the search
    results are ready. LinkedIn renders job cards dynamically.

    Success criteria:

        navigation commits
            OR navigation times out after committing

        AND

        the browser remains on a LinkedIn jobs page

    The caller separately waits for job links.
    """

    print(
        "[search] navigating..."
    )

    try:

        page.goto(
            url,
            wait_until="commit",
            timeout=timeout_ms,
        )

    except Exception as exc:

        print(
            "[search] goto warning: "
            f"{type(exc).__name__}: {exc}"
        )

        # A timeout after "commit" does not necessarily mean
        # navigation failed. LinkedIn can keep network activity
        # alive for a long time.

        if not _is_linkedin_jobs_page(
            page
        ):

            return False

        print(
            "[search] Navigation committed; "
            "continuing despite timeout."
        )

    # Let React start rendering.
    try:
        page.wait_for_timeout(
            settle_ms
        )
    except Exception:
        pass

    return _is_linkedin_jobs_page(
        page
    )


# ============================================================
# Wait for results
# ============================================================


def _wait_for_search_results(
    page: Page,
    *,
    timeout_ms: int = 12_000,
) -> bool:
    """
    Wait until LinkedIn has rendered the search results.

    We explicitly wait for direct /jobs/view/ links.
    """

    deadline = (
        time.monotonic()
        + timeout_ms / 1000
    )

    last_count = 0

    while time.monotonic() < deadline:

        try:

            links = page.locator(
                JOB_LINK_SELECTOR
            )

            count = links.count()

            if count > 0:

                print(
                    "[search] Job links detected: "
                    f"{count}"
                )

                return True

            if count != last_count:
                last_count = count

        except Exception:
            pass

        try:
            page.wait_for_timeout(
                300
            )
        except Exception:
            break

    return False


# ============================================================
# Restore search page
# ============================================================


def _restore_search_page(
    page: Page,
    search_url: str,
    page_number: int,
) -> bool:
    """
    Restore the search page after processing a job.

    We use the same robust navigation path as initial search.
    """

    if not _goto_search(
        page,
        search_url,
        timeout_ms=30_000,
        settle_ms=1_000,
    ):
        return False

    if not _wait_for_search_results(
        page,
        timeout_ms=12_000,
    ):
        return False

    # Recreate the approximate scroll position.
    # We intentionally do not require the exact previous DOM.
    if page_number > 1:

        for _ in range(
            page_number - 1
        ):

            try:

                page.mouse.wheel(
                    0,
                    1800,
                )

                page.wait_for_timeout(
                    700
                )

            except Exception:
                return False

    return True


# ============================================================
# Main job streamer
# ============================================================


def stream_jobs(
    page: Page,
    keywords: list[str],
    location: str,
    job_types: list[str],
    min_salary: float,
    easy_apply_only: bool = True,
    max_pages_per_keyword: int = 3,
) -> Iterator[JobCard]:

    seen: set[str] = set()

    for keyword in keywords:

        search_url = (
            build_search_url(
                keyword,
                location,
                job_types,
                easy_apply_only,
            )
        )

        print(
            f"\n[search] {keyword}"
        )

        # ====================================================
        # Initial navigation
        # ====================================================

        if not _goto_search(
            page,
            search_url,
        ):

            print(
                "[search] navigation failed."
            )

            continue

        # ====================================================
        # Wait for dynamic LinkedIn search results
        # ====================================================

        if not _wait_for_search_results(
            page
        ):

            print(
                "[search] No job results "
                "rendered."
            )

            continue

        # ====================================================
        # Search pages
        # ====================================================

        for page_number in range(
            1,
            max_pages_per_keyword + 1,
        ):

            print(
                f"[search] reading page "
                f"{page_number}"
            )

            # ------------------------------------------------
            # Extract links
            # ------------------------------------------------

            links = _extract_job_links(
                page
            )

            jobs: list[
                JobCard
            ] = []

            for link in links:

                job = (
                    _parse_search_link(
                        link,
                        keyword,
                    )
                )

                if job is None:
                    continue

                if job.job_id in seen:
                    continue

                # ------------------------------------------------
                # Salary filter
                # ------------------------------------------------

                if (
                    min_salary
                    and job.parsed_salary
                    is not None
                    and job.parsed_salary
                    < min_salary
                ):
                    continue

                # ------------------------------------------------
                # Remote-only gate (jobs from the server-side
                # remote filtered search are trusted as remote,
                # unless their title contradicts it).
                # ------------------------------------------------

                if remote_only_enabled():
                    job.location = (
                        job.location or "Remote"
                    )

                try:

                    check_job_remote(
                        title=job.title,
                        location=job.location,
                        source="linkedin",
                    )

                except Exception as rejection:

                    print(
                        f"[search] rejected: "
                        f"{rejection}"
                    )

                    continue

                seen.add(
                    job.job_id
                )

                jobs.append(
                    job
                )

            print(
                f"[search] {keyword} "
                f"page {page_number}: "
                f"{len(jobs)} new job(s)"
            )

            # ------------------------------------------------
            # Process jobs one at a time.
            # ------------------------------------------------

            for job in jobs:

                print(
                    f"[job] {job.title[:100]}"
                    f" | id={job.job_id}"
                )

                yield job

                # ------------------------------------------------
                # The application agent leaves us on the job page.
                # Restore search before continuing.
                # ------------------------------------------------

                restored = (
                    _restore_search_page(
                        page,
                        search_url,
                        page_number,
                    )
                )

                if not restored:

                    print(
                        "[search] Could not restore "
                        "search page."
                    )

                    return

            # ------------------------------------------------
            # Scroll to expose more results.
            # ------------------------------------------------

            before_ids = {
                job.job_id
                for job in jobs
            }

            try:

                page.mouse.wheel(
                    0,
                    1800,
                )

            except Exception as exc:

                print(
                    "[search] Scroll failed: "
                    f"{type(exc).__name__}: {exc}"
                )

                break

            try:

                page.wait_for_timeout(
                    1200
                )

            except Exception:
                break

            # ------------------------------------------------
            # Wait for new job links.
            # ------------------------------------------------

            after_links = (
                _extract_job_links(
                    page
                )
            )

            after_ids = {
                _job_id_from_href(
                    link.get(
                        "href",
                        "",
                    )
                )
                for link in after_links
            }

            after_ids.discard(
                None
            )

            new_ids = (
                after_ids
                - seen
                - before_ids
            )

            if not new_ids:

                print(
                    "[search] No new jobs "
                    "after scroll."
                )

                break