from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Iterator

from playwright.sync_api import Page

from apps.jobboards.boards.base import BoardContext, ApplyResult
from apps.jobboards.remote_filter import (
    RemoteOnlyRejection,
    check_job_remote,
    remote_only_enabled,
)
from apps.jobboards.search import JobCard


# ============================================================
# Constants
# ============================================================

GENERIC_HREF_PATTERN = (
    r"job|career|position|opening"
)

CONFIRMATION_URL_PATTERN = (
    r"/confirmation|/thanks|success"
)

CONFIRMATION_TEXT_MARKERS = (
    "thank you",
    "application received",
    "submitted",
)


# ============================================================
# Helpers
# ============================================================


def _absolute_url(
    href: str,
    base_url: str,
) -> str:

    if not href:
        return base_url

    if href.startswith("http"):
        return href

    if href.startswith("/"):
        root = "/".join(
            base_url.split("/")[:3]
        )

        return f"{root}{href}"

    return f"{base_url.rstrip('/')}/{href}"


def _clean_text(
    text: str,
) -> str:

    return re.sub(
        r"\s+",
        " ",
        text or "",
    ).strip()


GENERIC_PATH_SEGMENTS = {
    "job", "jobs",
    "career", "careers",
    "company", "companies",
    "listing", "listings",
    "en-us", "en-gb",
}

def _subdomain_company(
    url: str,
    marker: str,
) -> str:
    """
    Extract a company identifier from a career-board URL.

    Prefers the first meaningful path segment,
    e.g. https://boards.greenhouse.io/acme -> "acme";
    falls back to the tenant subdomain for sites without
    one, e.g. https://acme.workable.com/ -> "acme".
    """

    segments = [
        segment.lower().rstrip("/")
        for segment in url.rstrip("/").split("/")[3:]
        if segment
    ]

    for segment in segments:
        if segment not in GENERIC_PATH_SEGMENTS:
            return segment

    match = re.search(
        r"(?:https?://)?([^./]+)\."
        + marker,
        url,
        re.I,
    )

    if match:
        return match.group(1)

    return ""

def parse_labeled_pages(
    path: Path,
) -> list[tuple[str, str]]:
    """
    Parse career_pages.txt into (url, company_label) pairs.

    A comment line directly above a URL acts as its label;
    any parenthetical platform note is stripped:
    "# Airbnb (greenhouse)" -> "Airbnb".
    """

    try:
        raw = path.read_text(encoding="utf-8")
    except Exception:
        return []

    pairs: list[tuple[str, str]] = []
    label = ""

    for line in raw.splitlines():

        line = line.strip()

        if not line:
            label = ""
            continue

        if line.startswith("#"):
            candidate = re.sub(
                r"\([^)]*\)", "", line.lstrip("# ")
            ).strip()
            label = candidate
            continue

        pairs.append((line, label))
        label = ""

    return pairs


def _goto(
    page: Page,
    url: str,
    *,
    timeout_ms: int = 30_000,
    settle_ms: int = 1_500,
) -> bool:
    """
    Tolerant navigation shared across career sites.
    """

    print(f"[career] goto {url}")

    try:

        page.goto(
            url,
            wait_until="commit",
            timeout=timeout_ms,
        )

    except Exception as exc:

        print(
            "[career] goto warning: "
            f"{type(exc).__name__}: {exc}"
        )

    try:
        page.wait_for_timeout(
            settle_ms
        )
    except Exception:
        pass

    return True


# ============================================================
# Career page agent
# ============================================================


class CareerPageAgent:
    """
    Direct applications on company career sites.

    Supports Greenhouse, Lever, Ashby and Workday job boards,
    plus a generic keyword-driven fallback.
    """

    def __init__(
        self,
        ctx: BoardContext,
        career_pages_path: Path = Path(
            "config/career_pages.txt"
        ),
        keywords: list[str] | None = None,
        location: str | None = None,
        max_pages_per_company: int = 2,
    ) -> None:

        self.ctx = ctx
        self.career_pages_path = (
            career_pages_path
        )
        self.keywords = keywords or []
        self.location = location
        self.max_pages_per_company = (
            max_pages_per_company
        )
        self.page: Page | None = None

    # ----------------------------------------------------
    # Page list
    # ----------------------------------------------------

    def load_pages(self) -> list[str]:
        """
        Read non-comment, non-empty lines.
        """

        pages: list[str] = []

        try:

            raw = (
                self.career_pages_path.read_text(
                    encoding="utf-8"
                )
            )

        except Exception as exc:

            print(
                "[career] could not read "
                f"{self.career_pages_path}: "
                f"{type(exc).__name__}"
            )

            return pages

        for line in raw.splitlines():

            line = line.strip()

            if not line:
                continue

            if line.startswith("#"):
                continue

            pages.append(line)

        return pages

    def load_pages_with_labels(self) -> list[tuple[str, str]]:
        """
        Same filtering as load_pages, but pairs each URL with
        the company label from its preceding comment line.
        """

        return [
            (url, label)
            for url, label in parse_labeled_pages(
                self.career_pages_path
            )
            if not url.startswith("#") and url
        ]

    # ----------------------------------------------------
    # Platform detection
    # ----------------------------------------------------

    def detect_platform(
        self,
        url: str,
    ) -> str:

        lowered = url.lower()

        if (
            "boards.greenhouse.io"
            in lowered
            or "job-boards.greenhouse.io"
            in lowered
        ):
            return "greenhouse"

        if (
            "jobs.lever.co" in lowered
            or "jobs.eu.lever.co"
            in lowered
        ):
            return "lever"

        if (
            "jobs.ashbyhq.com"
            in lowered
        ):
            return "ashby"

        if (
            "myworkdayjobs.com"
            in lowered
            or re.search(
                r"wd\d+\.myworkday",
                lowered,
            )
        ):
            return "workday"

        return "generic"

    # ----------------------------------------------------
    # Job discovery
    # ----------------------------------------------------

    def stream_jobs(
        self,
    ) -> Iterator[JobCard]:

        if self.page is None:

            self.page = (
                self.ctx.context.new_page()
            )

        page = self.page

        seen: set[str] = set()

        for url in self.load_pages():

            _, jobs = self.extract_jobs_for_url(
                page,
                url,
            )

            for job in jobs:

                if job.job_id in seen:
                    continue

                seen.add(job.job_id)

                print(
                    f"[career] job "
                    f"{job.title[:80]} | "
                    f"id={job.job_id}"
                )

                yield job

    def extract_jobs_for_url(
        self,
        page: Page,
        url: str,
        *,
        filter_by_keywords: bool = True,
    ) -> tuple[str, list[JobCard]]:
        """
        Navigate to one career page and return
        (platform, [JobCard, ...]).

        Shared by stream_jobs() and the daily monitor so both
        use identical discovery logic.
        """

        platform = self.detect_platform(url)

        print(f"[career] {platform}: {url}")

        entries = self._collect_entries(
            page,
            url,
            platform,
        )

        jobs: list[JobCard] = []

        local_seen: set[str] = set()

        for entry in entries:

            title = _clean_text(
                entry.get("title", "")
            )

            if not title:
                continue

            if filter_by_keywords and self.keywords:

                lowered = title.lower()

                if not any(
                    keyword.lower() in lowered
                    for keyword in self.keywords
                ):
                    continue

            raw_id = entry.get("id", "")

            company = _clean_text(
                entry.get("company", "")
            )

            job_id = (
                f"{platform}:"
                f"{company}:{raw_id}"
            )

            if job_id in local_seen:
                continue

            local_seen.add(job_id)

            jobs.append(
                JobCard(
                    job_id=job_id,
                    title=title[:200],
                    company=company[:160],
                    url=_absolute_url(
                        entry.get("href", ""),
                        url,
                    ),
                    search_keyword=(
                        "career_pages"
                    ),
                )
            )

        return platform, jobs

    def _collect_entries(
        self,
        page: Page,
        url: str,
        platform: str,
    ) -> list[dict[str, str]]:

        _goto(page, url)

        handler = {
            "greenhouse": (
                self._entries_greenhouse
            ),
            "lever": self._entries_lever,
            "ashby": self._entries_ashby,
            "workday": (
                self._entries_workday
            ),
            "generic": (
                self._entries_generic
            ),
        }.get(
            platform,
            self._entries_generic,
        )

        try:

            return handler(page, url)

        except Exception as exc:

            print(
                "[career] extraction failed "
                f"for {url}: "
                f"{type(exc).__name__}: {exc}"
            )

            return []

    # ----------------------------------------------------
    # Platform extractors
    # ----------------------------------------------------

    def _entries_greenhouse(
        self,
        page: Page,
        url: str,
    ) -> list[dict[str, str]]:

        company = _subdomain_company(
            url,
            r"greenhouse\.io",
        )

        links = page.locator(
            "div.opening "
            "a[href*='/jobs/']"
        )

        return self._links_to_entries(
            page,
            links,
            company=company,
        )

    def _entries_lever(
        self,
        page: Page,
        url: str,
    ) -> list[dict[str, str]]:

        company = _subdomain_company(
            url,
            r"(?:eu\.)?lever\.co",
        )

        links = page.locator(
            "a.posting-title[href], "
            "div.posting > a[href*='lever.co']"
        )

        return self._links_to_entries(
            page,
            links,
            company=company,
        )

    def _entries_ashby(
        self,
        page: Page,
        url: str,
    ) -> list[dict[str, str]]:

        company = _subdomain_company(
            url,
            r"ashbyhq\.com",
        )

        links = page.locator(
            "a[href*='/postings/']"
        )

        entries = self._links_to_entries(
            page,
            links,
            company=company,
        )

        for entry in entries:

            match = re.search(
                r"/postings/([^/?#]+)",
                entry.get("href", ""),
            )

            if match:
                entry["id"] = (
                    match.group(1)
                )

        return entries

    def _entries_workday(
        self,
        page: Page,
        url: str,
    ) -> list[dict[str, str]]:
        """
        Workday is a complex SPA; best effort only.
        """

        links = page.locator(
            "a[data-automation-id='jobTitle']"
        )

        try:

            count = links.count()

        except Exception:
            count = 0

        if count == 0:

            print(
                "[career] Workday page "
                "skipped (SPA)"
            )

            return []

        company = ""

        match = re.search(
            r"(?:https?://)?([^.<>]+)\."
            r"myworkdayjobs\.com",
            url,
            re.I,
        )

        if match:
            company = match.group(1)

        return self._links_to_entries(
            page,
            links,
            company=company,
        )

    def _entries_generic(
        self,
        page: Page,
        url: str,
    ) -> list[dict[str, str]]:

        links = page.locator("a[href]")

        result: list[
            dict[str, str]
        ] = []

        try:
            count = links.count()
        except Exception:
            return result

        keywords_lower = [
            keyword.lower()
            for keyword in self.keywords
        ]

        for index in range(count):

            link = links.nth(index)

            try:

                if (
                    not link.is_visible()
                ):
                    continue

                href = (
                    link.get_attribute(
                        "href"
                    )
                    or ""
                )

                if not href.startswith(
                    "#"
                ) and "javascript" in href:
                    continue

                text = _clean_text(
                    link.inner_text(
                        timeout=500
                    )
                )

                if not text:
                    continue

                if keywords_lower:

                    lowered = text.lower()

                    if not any(
                        keyword in lowered
                        for keyword in (
                            keywords_lower
                        )
                    ):
                        continue

                if not re.search(
                    GENERIC_HREF_PATTERN,
                    href,
                    re.I,
                ):
                    continue

                result.append(
                    {
                        "id": href,
                        "title": text,
                        "company": "",
                        "href": href,
                    }
                )

            except Exception:
                continue

        return result

    def _links_to_entries(
        self,
        page: Page,
        links,
        *,
        company: str,
    ) -> list[dict[str, str]]:

        result: list[
            dict[str, str]
        ] = []

        try:
            count = links.count()
        except Exception:
            return result

        for index in range(count):

            link = links.nth(index)

            try:

                href = (
                    link.get_attribute(
                        "href"
                    )
                    or ""
                )

                if not href:
                    continue

                title = _clean_text(
                    link.inner_text(
                        timeout=500
                    )
                )

                if not title:
                    continue

                result.append(
                    {
                        "id": href,
                        "title": title,
                        "company": company,
                        "href": href,
                    }
                )

            except Exception:
                continue

        return result

    # ----------------------------------------------------
    # Apply
    # ----------------------------------------------------

    def apply_to_job(
        self,
        job: JobCard,
    ) -> ApplyResult:

        if self.page is None:

            self.page = (
                self.ctx.context.new_page()
            )

        page = self.page

        platform = (
            self.detect_platform(job.url)
        )

        print(
            f"[career] applying ({platform}) "
            f"to {job.title[:80]}"
        )

        _goto(page, job.url)

        # ----------------------------------------------------
        # Remote-only gate: inspect the live job page for
        # remote / onsite signals before touching the form.
        # ----------------------------------------------------

        if remote_only_enabled():

            try:

                page_text = page.locator(
                    "body"
                ).inner_text(
                    timeout=5000,
                )

            except Exception:

                page_text = ""

            try:

                check_job_remote(
                    title=job.title,
                    location=getattr(
                        job,
                        "location",
                        "",
                    ),
                    enabled=self.ctx.search_config.get("remote_only"),
                    description=page_text[
                        :4000
                    ],
                    source=(
                        f"career:{platform}"
                    ),
                )

            except RemoteOnlyRejection as rejection:

                print(
                    f"[career] REJECTED: "
                    f"{rejection}"
                )

                return ApplyResult(
                    "rejected_non_remote",
                    note=str(rejection),
                    application_url=job.url,
                )

        profile = self.ctx.profile

        try:

            if (
                platform == "greenhouse"
            ):
                return (
                    self._apply_greenhouse(
                        page,
                        job,
                        profile,
                    )
                )

            if platform == "lever":
                return (
                    self._apply_lever(
                        page,
                        job,
                        profile,
                    )
                )

            if platform == "ashby":
                return (
                    self._apply_ashby(
                        page,
                        job,
                        profile,
                    )
                )

            return self._apply_generic(
                page,
                job,
                profile,
            )

        except Exception as exc:

            print(
                "[career] apply error: "
                f"{type(exc).__name__}: {exc}"
            )

            return ApplyResult(
                "failed",
                note=(
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
                application_url=job.url,
            )

    # ----------------------------------------------------
    # Greenhouse
    # ----------------------------------------------------

    def _apply_greenhouse(
        self,
        page: Page,
        job: JobCard,
        profile: dict,
    ) -> ApplyResult:

        form = page.locator(
            "form#application_form"
        ).first

        try:

            if not form.is_visible():

                print(
                    "[career] no Greenhouse "
                    "application form on page."
                )

                return ApplyResult(
                    "failed",
                    note="no application form",
                    application_url=(
                        job.url
                    ),
                )

        except Exception:

            return ApplyResult(
                "failed",
                note="no application form",
                application_url=job.url,
            )

        self._fill_named_fields(
            form,
            {
                "first_name": profile.get(
                    "first_name",
                    "",
                ),
                "last_name": profile.get(
                    "last_name",
                    "",
                ),
                "email": profile.get(
                    "email",
                    "",
                ),
                "phone": (
                    profile.get(
                        "phone_country_code",
                        "",
                    )
                    + profile.get(
                        "phone",
                        "",
                    )
                ),
            },
        )

        self._fill_by_id_keywords(
            form,
            profile,
        )

        try:

            cover_letter = (
                form.locator(
                    "textarea[name='cover_letter_text'], "
                    "textarea#cover_letter_text"
                ).first
            )

            if cover_letter.is_visible():

                cover_letter.fill(
                    profile.get(
                        "default_answers",
                        {},
                    ).get(
                        "reason",
                        profile.get(
                            "job_search",
                            {},
                        ).get(
                            "reason",
                            "",
                        ),
                    )
                )

        except Exception:
            pass

        self._attach_resume(
            form,
            profile,
            preferred_selector=(
                "input#resume_or_cv"
            ),
        )

        return self._submit_form(
            page,
            form,
            job,
            submit_selector=(
                "input[type='submit']"
            ),
        )

    # ----------------------------------------------------
    # Lever
    # ----------------------------------------------------

    def _apply_lever(
        self,
        page: Page,
        job: JobCard,
        profile: dict,
    ) -> ApplyResult:
        """
        Lever postings sometimes show an 'Apply' link that
        opens the form; sometimes the form is inline.
        """

        try:

            apply_link = page.locator(
                "a.apply"
            ).first

            if apply_link.is_visible():

                apply_link.click(
                    timeout=5_000
                )

                page.wait_for_timeout(
                    1_000
                )

        except Exception:
            pass

        form = page.locator(
            "form.application-form, "
            "form[action*='apply'], "
            "form"
        ).first

        try:

            if not form.is_visible():

                print(
                    "[career] no Lever "
                    "application form found."
                )

                return ApplyResult(
                    "failed",
                    note="no application form",
                    application_url=(
                        job.url
                    ),
                )

        except Exception:

            return ApplyResult(
                "failed",
                note="no application form",
                application_url=job.url,
            )

        self._fill_named_fields(
            form,
            {
                "name": profile.get(
                    "name",
                    "",
                ),
                "email": profile.get(
                    "email",
                    "",
                ),
                "phone": (
                    profile.get(
                        "phone_country_code",
                        "",
                    )
                    + profile.get(
                        "phone",
                        "",
                    )
                ),
                "url": profile.get(
                    "linkedin",
                    "",
                ),
            },
        )

        self._attach_resume(
            form,
            profile,
            preferred_selector=(
                "input[name='resume']"
            ),
        )

        return self._submit_form(
            page,
            form,
            job,
            submit_selector=(
                "input[type='submit']"
            ),
        )

    # ----------------------------------------------------
    # Ashby
    # ----------------------------------------------------

    def _apply_ashby(
        self,
        page: Page,
        job: JobCard,
        profile: dict,
    ) -> ApplyResult:

        form = page.locator(
            "form"
        ).first

        try:

            if not form.is_visible():

                print(
                    "[career] no Ashby "
                    "application form found."
                )

                return ApplyResult(
                    "failed",
                    note="no application form",
                    application_url=(
                        job.url
                    ),
                )

        except Exception:

            return ApplyResult(
                "failed",
                note="no application form",
                application_url=job.url,
            )

        self._fill_labelled_fields(
            form,
            profile,
        )

        self._attach_resume(
            form,
            profile,
            preferred_selector=(
                "input[type='file']"
            ),
        )

        return self._submit_form(
            page,
            form,
            job,
            submit_selector=(
                "button[type='submit']"
            ),
        )

    # ----------------------------------------------------
    # Generic
    # ----------------------------------------------------

    def _apply_generic(
        self,
        page: Page,
        job: JobCard,
        profile: dict,
    ) -> ApplyResult:
        """
        Find a visible form or an apply button, fill
        heuristically, and only submit when auto_submit.
        """

        form = None

        try:

            candidate = page.locator(
                "form"
            ).first

            if candidate.is_visible():
                form = candidate

        except Exception:
            form = None

        if form is None:

            try:

                button = page.locator(
                    "a:has-text('Apply'), "
                    "button:has-text('Apply'), "
                    "a:has-text('Apply Now'), "
                    "button:has-text('Apply Now')"
                ).first

                if button.is_visible():

                    button.click(
                        timeout=5_000
                    )

                    page.wait_for_timeout(
                        1_500
                    )

                    form = page.locator(
                        "form"
                    ).first

            except Exception:
                form = None

        if form is None:

            print(
                "[career] no form or apply "
                "button found."
            )

            return ApplyResult(
                "failed",
                note="no application form",
                application_url=job.url,
            )

        self._fill_labelled_fields(
            form,
            profile,
        )

        self._attach_resume(
            form,
            profile,
            preferred_selector=(
                "input[type='file']"
            ),
        )

        return self._submit_form(
            page,
            form,
            job,
            submit_selector=(
                "button[type='submit'], "
                "input[type='submit'], "
                "button:has-text('Apply'), "
                "button:has-text('Submit')"
            ),
        )

    # ----------------------------------------------------
    # Shared form helpers
    # ----------------------------------------------------

    def _fill_named_fields(
        self,
        form,
        name_value_map: dict[str, str],
    ) -> None:

        for name, value in (
            name_value_map.items()
        ):

            if not value:
                continue

            for selector in (
                f"[name='{name}']",
                f"#{name}",
            ):

                try:

                    field = form.locator(
                        selector
                    ).first

                    if (
                        not field.is_visible()
                    ):
                        continue

                    tag = field.evaluate(
                        "el => el.tagName.toLowerCase()"
                    )

                    if tag == "textarea":

                        field.fill(value)

                    else:

                        field.fill(value)

                    break

                except Exception:
                    continue

    def _fill_by_id_keywords(
        self,
        form,
        profile: dict,
    ) -> None:
        """
        Greenhouse custom questions use ids like
        question_<id>; fill text/textarea fields by
        matching keywords in their labels/ids.
        """

        value_map = {
            "linkedin": profile.get(
                "linkedin",
                "",
            ),
            "website": profile.get(
                "portfolio",
                "",
            )
            or profile.get(
                "personal_website",
                "",
            ),
            "location": profile.get(
                "location",
                "",
            ),
            "city": profile.get(
                "current_city",
                "",
            ),
        }

        inputs = form.locator(
            "input[type='text'], "
            "input:not([type]), textarea"
        )

        try:
            count = inputs.count()
        except Exception:
            return

        for index in range(count):

            field = inputs.nth(index)

            try:

                if (
                    not field.is_visible()
                ):
                    continue

                current = ""

                try:

                    current = (
                        field.input_value(
                            timeout=1_000
                        )
                    )

                except Exception:
                    pass

                if current:
                    continue

                label = (
                    field.get_attribute(
                        "placeholder"
                    )
                    or field.get_attribute(
                        "name"
                    )
                    or field.get_attribute(
                        "id"
                    )
                    or ""
                ).lower()

                for key, value in (
                    value_map.items()
                ):

                    if (
                        key in label
                        and value
                    ):

                        field.fill(value)

                        break

            except Exception:
                continue

    def _fill_labelled_fields(
        self,
        form,
        profile: dict,
    ) -> None:
        """
        Heuristic fill driven by aria-label / name / id /
        placeholder keywords.
        """

        first_name = profile.get(
            "first_name",
            "",
        )

        last_name = profile.get(
            "last_name",
            "",
        )

        value_map = {
            "first name": first_name,
            "firstname": first_name,
            "given name": first_name,
            "last name": last_name,
            "lastname": last_name,
            "surname": last_name,
            "full name": profile.get(
                "name",
                "",
            ),
            "name": profile.get(
                "name",
                "",
            ),
            "email": profile.get(
                "email",
                "",
            ),
            "phone": (
                profile.get(
                    "phone_country_code",
                    "",
                )
                + profile.get(
                    "phone",
                    "",
                )
            ),
            "mobile": (
                profile.get(
                    "phone_country_code",
                    "",
                )
                + profile.get(
                    "phone",
                    "",
                )
            ),
            "linkedin": profile.get(
                "linkedin",
                "",
            ),
            "github": profile.get(
                "github",
                "",
            ),
            "website": (
                profile.get(
                    "portfolio",
                    "",
                )
                or profile.get(
                    "personal_website",
                    "",
                )
            ),
            "location": profile.get(
                "location",
                "",
            ),
            "city": profile.get(
                "current_city",
                "",
            ),
        }

        inputs = form.locator(
            "input[type='text'], "
            "input[type='email'], "
            "input[type='tel'], "
            "input[type='url'], "
            "input:not([type]), "
            "textarea, select"
        )

        try:
            count = inputs.count()
        except Exception:
            return

        for index in range(count):

            field = inputs.nth(index)

            try:

                if (
                    not field.is_visible()
                ):
                    continue

                input_type = (
                    field.get_attribute(
                        "type"
                    )
                    or ""
                ).lower()

                if input_type == "file":
                    continue

                current = ""

                try:

                    current = (
                        field.input_value(
                            timeout=1_000
                        )
                    )

                except Exception:
                    pass

                if current:
                    continue

                label = (
                    field.get_attribute(
                        "aria-label"
                    )
                    or field.get_attribute(
                        "placeholder"
                    )
                    or field.get_attribute(
                        "name"
                    )
                    or field.get_attribute(
                        "id"
                    )
                    or ""
                ).lower()

                value = ""

                for key, candidate in (
                    value_map.items()
                ):

                    if (
                        key in label
                        and candidate
                    ):

                        value = candidate

                        break

                if not value:
                    continue

                tag = field.evaluate(
                    "el => el.tagName.toLowerCase()"
                )

                if tag == "select":

                    try:

                        field.select_option(
                            label=value
                        )

                    except Exception:

                        try:

                            field.select_option(
                                index=1
                            )

                        except Exception:
                            pass

                else:

                    field.fill(value)

            except Exception:
                continue

    def _attach_resume(
        self,
        form,
        profile: dict,
        *,
        preferred_selector: str,
    ) -> None:

        resume_path = profile.get(
            "resume_path",
            "",
        ) or ""

        if not resume_path:

            return

        if not os.path.exists(
            resume_path
        ):

            print(
                "[career] resume file not "
                f"found at {resume_path}."
            )

            return

        selectors = [
            preferred_selector,
            "input[type='file']",
        ]

        for selector in selectors:

            try:

                file_input = form.locator(
                    selector
                ).first

                if (
                    file_input.count()
                    == 0
                ):
                    continue

                file_input.set_input_files(
                    resume_path
                )

                print(
                    "[career] resume attached."
                )

                return

            except Exception:
                continue

        print(
            "[career] no file input found."
        )

    def _submit_form(
        self,
        page: Page,
        form,
        job: JobCard,
        *,
        submit_selector: str,
    ) -> ApplyResult:

        submit_button = None

        try:

            candidate = form.locator(
                submit_selector
            ).first

            if candidate.is_visible():
                submit_button = candidate

        except Exception:
            submit_button = None

        if submit_button is None:

            try:

                candidate = form.locator(
                    "button:has-text('Submit'), "
                    "button:has-text('Send'), "
                    "input[type='submit']"
                ).first

                if candidate.is_visible():
                    submit_button = (
                        candidate
                    )

            except Exception:
                submit_button = None

        if submit_button is None:

            print(
                "[career] no submit button "
                "found."
            )

            return ApplyResult(
                "failed",
                note="no submit button",
                application_url=job.url,
            )

        if not self.ctx.auto_submit:

            print(
                "[career] dry run: would "
                "submit."
            )

            return ApplyResult(
                "dry_run",
                note="would submit",
                application_url=job.url,
            )

        try:

            submit_button.click(
                timeout=8_000
            )

            page.wait_for_timeout(3_000)

        except Exception as exc:

            print(
                "[career] submit click "
                f"failed: {type(exc).__name__}"
            )

            return ApplyResult(
                "failed",
                note=(
                    f"submit click failed: "
                    f"{type(exc).__name__}"
                ),
                application_url=job.url,
            )

        return self._check_confirmation(
            page,
            job,
        )

    def _check_confirmation(
        self,
        page: Page,
        job: JobCard,
    ) -> ApplyResult:

        url = ""

        try:
            url = page.url
        except Exception:
            pass

        if re.search(
            CONFIRMATION_URL_PATTERN,
            url,
            re.I,
        ):

            print(
                "[career] confirmation via "
                "URL."
            )

            return ApplyResult(
                "applied",
                note="confirmation url",
                application_url=job.url,
            )

        try:

            body = page.locator(
                "body"
            ).inner_text(
                timeout=3_000
            ).lower()

            for marker in (
                CONFIRMATION_TEXT_MARKERS
            ):

                if marker in body:

                    print(
                        "[career] confirmation "
                        f"text: '{marker}'"
                    )

                    return ApplyResult(
                        "applied",
                        note=(
                            "confirmation text"
                        ),
                        application_url=(
                            job.url
                        ),
                    )

        except Exception:
            pass

        print(
            "[career] no confirmation "
            "detected."
        )

        return ApplyResult(
            "failed",
            note="no confirmation",
            application_url=job.url,
        )

    # ----------------------------------------------------
    # Runner
    # ----------------------------------------------------

    def run(
        self,
        max_applications: int | None = None,
    ) -> dict:

        processed = 0
        applied = 0

        results: list[dict] = []

        if self.page is None:

            self.page = (
                self.ctx.context.new_page()
            )

        for job in self.stream_jobs():

            processed += 1

            result = self.apply_to_job(
                job
            )

            # ------------------------------------------------
            # Dry-run accounting: when auto_submit is off,
            # nothing was actually submitted, so every
            # non-applied attempt is reported as a dry run.
            # ------------------------------------------------

            if (
                not self.ctx.auto_submit
                and result.status
                not in (
                    "applied",
                    "rejected_non_remote",
                )
            ):

                print(
                    f"[career] dry run "
                    f"({result.status}: "
                    f"{result.note})."
                )

                result = ApplyResult(
                    "dry_run",
                    note=(
                        result.note
                        or "would submit"
                    ),
                    application_url=(
                        result.application_url
                        or job.url
                    ),
                )

            if result.status == "applied":
                applied += 1

            results.append(
                {
                    "job_id": job.job_id,
                    "title": job.title,
                    "company": job.company,
                    "url": job.url,
                    "status": result.status,
                    "note": result.note,
                }
            )

            if (
                max_applications
                is not None
                and applied
                >= max_applications
            ):

                print(
                    "[career] reached max "
                    "applications "
                    f"({max_applications})."
                )

                break

        print(
            f"[career] done: processed="
            f"{processed} applied={applied}"
        )

        return {
            "processed": processed,
            "applied": applied,
            "results": results,
        }
