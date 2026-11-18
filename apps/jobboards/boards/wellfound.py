from __future__ import annotations

import re
from typing import Iterator
from urllib.parse import quote

from playwright.sync_api import Page

from apps.authagent.auth_universal import (
    resolve_credentials,
    universal_login_fallback,
)

from apps.jobboards.boards.base import (
    ApplyResult,
    BoardContext,
    JobBoard,
    register_board,
)
from apps.jobboards.remote_filter import check_job_remote, remote_only_enabled
from apps.jobboards.search import JobCard, parse_salary


# ============================================================
# Constants
# ============================================================

BASE_URL = "https://wellfound.com"

JOBS_URL = "https://wellfound.com/jobs"

ROLE_BASE = "https://wellfound.com/role/r/"

CARD_SELECTOR = (
    "div[role='listitem'], "
    "a[href*='/jobs/']"
)

APPLY_BUTTON_SELECTOR = (
    "a[data-test='button-apply'], "
    "button:has-text('Apply'), "
    "a:has-text('Apply'), "
    "button:has-text(\"I'm interested\")"
)


# ============================================================
# Helpers
# ============================================================


def _slugify(
    text: str,
) -> str:

    return (
        text.strip()
        .lower()
        .replace(" ", "-")
    )


def _job_id_from_href(
    href: str,
) -> str | None:

    if not href:
        return None

    match = re.search(
        r"/jobs/([^/?#]+)",
        href,
    )

    if match:
        return match.group(1)

    match = re.search(
        r"/company/[^/]+/jobs/([^/?#]+)",
        href,
    )

    if match:
        return match.group(1)

    return None


def _is_login_wall(
    page: Page,
) -> bool:

    try:

        url = page.url.lower()

    except Exception:
        return False

    if "/login" in url:
        return True

    try:

        modal = page.locator(
            "[data-test='login-modal'], "
            "div[role='dialog']"
        )

        if modal.count() > 0:
            return True

    except Exception:
        pass

    return False


def _goto(
    page: Page,
    url: str,
    *,
    timeout_ms: int = 30_000,
    settle_ms: int = 1_500,
) -> bool:
    """
    Tolerant navigation.

    Wellfound keeps long-lived network activity, so we treat a
    commit (or a post-commit timeout) as success.
    """

    try:

        page.goto(
            url,
            wait_until="commit",
            timeout=timeout_ms,
        )

    except Exception as exc:

        print(
            f"[wellfound] goto warning: "
            f"{type(exc).__name__}: {exc}"
        )

        # Navigation timeouts after a commit are tolerated, but a closed
        # target cannot be used for the next keyword.
        try:
            if page.is_closed():
                return False
        except Exception:
            return False

    try:
        page.wait_for_timeout(
            settle_ms
        )
    except Exception:
        pass

    try:
        return not page.is_closed()
    except Exception:
        return False


def _extract_cards(
    page: Page,
) -> list[dict[str, str]]:
    """
    Extract raw job card info from the current results view.
    """

    cards = page.locator(
        CARD_SELECTOR
    )

    result: list[
        dict[str, str]
    ] = []

    try:
        count = cards.count()
    except Exception:
        return result

    seen_hrefs: set[str] = set()

    for index in range(count):

        card = cards.nth(index)

        try:

            href = (
                card.get_attribute(
                    "href",
                    timeout=1000,
                )
                or ""
            )

            if not href:

                anchor = card.locator(
                    "a[href*='/jobs/']"
                ).first

                try:

                    href = (
                        anchor.get_attribute(
                            "href"
                        )
                        or ""
                    )

                except Exception:
                    href = ""

            if "/jobs/" not in href:
                continue

            normalized = (
                href.split("?")[0]
            )

            if normalized in seen_hrefs:
                continue

            text = ""

            try:

                heading = card.locator(
                    "h2"
                ).first

                text = heading.inner_text(
                    timeout=1000
                )

            except Exception:
                text = ""

            if not text:

                try:

                    text = card.inner_text(
                        timeout=1000
                    )

                except Exception:
                    text = ""

            text = re.sub(
                r"\s+",
                " ",
                text,
            ).strip()

            if not text:
                continue

            company = ""

            try:

                company_el = card.locator(
                    "[data-test='StartupName']"
                ).first

                company = (
                    company_el.inner_text(
                        timeout=500
                    )
                )

            except Exception:
                company = ""

            if not company:

                try:

                    link_el = card.locator(
                        "a"
                    ).first

                    company = (
                        link_el.get_attribute(
                            "title",
                            timeout=1000,
                        )
                        or ""
                    )

                except Exception:
                    company = ""

            seen_hrefs.add(
                normalized
            )

            result.append(
                {
                    "href": href,
                    "text": text,
                    "company": re.sub(
                        r"\s+",
                        " ",
                        company,
                    ).strip(),
                }
            )

        except Exception:
            continue

    return result


def _card_location_hint(
    text: str,
) -> str:
    """
    Derive a workplace/location hint from the card
    text, e.g.

        "Onsite or remote • New York City"
        "Remote • India"
    """

    match = re.search(
        r"\b("
        r"onsite(?:\s+or\s+remote)?"
        r"|remote"
        r"|hybrid"
        r")\s*(?:•|\|)\s*(.+?)(?:\s{2,}|\s+\d+\s+years?|\s+\d+\s+(?:days?|weeks?|months?)\s+ago|$)",
        text,
        re.IGNORECASE,
    )

    if not match:
        return ""

    workplace = match.group(1).strip()

    place = re.sub(
        r"\s*\+\d+\s*$",
        "",
        match.group(2).strip(),
    ).strip()

    return (
        f"{workplace} • {place}".strip(" •")
    )


def _parse_card(
    entry: dict[str, str],
    keyword: str,
) -> JobCard | None:

    href = entry.get(
        "href",
        "",
    )

    job_id = _job_id_from_href(
        href
    )

    if not job_id:
        return None

    text = entry.get(
        "text",
        "",
    )

    title = text[:200]

    if not title:
        return None

    salary_match = re.search(
        r"\$\s*\d+(?:[.,]\d+)?\s*K?"
        r"(?:\s*[–-]\s*"
        r"\$?\s*\d+(?:[.,]\d+)?\s*K?)?",
        text,
        re.I,
    )

    salary_text = (
        salary_match.group(0)
        if salary_match
        else ""
    )

    url = (
        href
        if href.startswith("http")
        else f"{BASE_URL}{href}"
    )

    return JobCard(
        job_id=job_id,
        title=title,
        company=entry.get(
            "company",
            "",
        )[:160],
        url=url,
        salary_text=salary_text,
        parsed_salary=parse_salary(
            salary_text
        ),
        search_keyword=keyword,
        location=_card_location_hint(text),
    )


# ============================================================
# Board
# ============================================================


@register_board
class WellfoundBoard(JobBoard):

    name = "wellfound"

    def __init__(
        self,
        ctx: BoardContext,
    ) -> None:

        super().__init__(ctx)

        self.page: Page | None = None

    # ----------------------------------------------------
    # Login
    # ----------------------------------------------------

    def login(self) -> Page:
        """
        Wellfound allows logged-out browsing.

        We open the jobs page and only attempt email/password
        login when a wall is detected. Failure is non-fatal.
        """

        self.page = (
            self.ctx.context.new_page()
        )

        page = self.page

        _goto(
            page,
            JOBS_URL,
        )

        if not _is_login_wall(
            page
        ):

            print(
                "[wellfound] browsing "
                "logged-out."
            )

            return page

        print(
            "[wellfound] login wall "
            "detected; attempting "
            "email/password login."
        )

        try:

            email, password = resolve_credentials(
                "wellfound",
            )

        except Exception as exc:

            print(
                "[wellfound] WARNING: no "
                f"credentials ({exc}); "
                "continuing logged-out."
            )

            return page

        try:

            page.fill(
                "input[type='email']",
                email,
                timeout=5_000,
            )

            page.fill(
                "input[type='password']",
                password,
                timeout=5_000,
            )

            try:

                page.click(
                    "button[type='submit']",
                    timeout=3_000,
                )

            except Exception:

                page.click(
                    "text=Log in",
                    timeout=3_000,
                )

            page.wait_for_timeout(
                3_000
            )

            if _is_login_wall(page):

                print(
                    "[wellfound] native flow "
                    "failed; trying universal "
                    "auth engine..."
                )

                fallback = universal_login_fallback(
                    self.ctx.context,
                    page,
                    "wellfound",
                    headless=self.ctx.headless,
                )

                if not fallback.ok or _is_login_wall(page):

                    print(
                        "[wellfound] WARNING: "
                        "login appears to have "
                        "failed; continuing "
                        "logged-out."
                    )

                else:

                    print(
                        "[wellfound] login ok."
                    )

            else:

                print(
                    "[wellfound] login ok."
                )

        except Exception as exc:

            print(
                "[wellfound] WARNING: login "
                f"error ({type(exc).__name__}: "
                f"{exc}); continuing "
                "logged-out."
            )

        return page

    # ----------------------------------------------------
    # Search
    # ----------------------------------------------------

    def stream_jobs(
        self,
        keywords: list[str],
        location: str,
        job_types: list[str] | None = None,
        min_salary: float = 0,
        max_pages_per_keyword: int = 3,
    ) -> Iterator[JobCard]:

        if self.page is None:
            self.login()

        page = self.page

        seen: set[str] = set()

        for keyword in keywords:

            slug = _slugify(
                keyword
            )

            search_url = (
                f"{ROLE_BASE}{slug}"
            )

            if remote_only_enabled():

                # Wellfound remote filter.
                search_url += (
                    "?remote=true"
                )

            elif location:

                search_url += (
                    "?location="
                    + quote(location)
                )

            print(
                f"\n[wellfound] {keyword}"
            )

            if not _goto(
                page,
                search_url,
            ):
                print("[wellfound] browser page closed; stopping discovery.")
                return

            # --------------------------------------------
            # Fallback URL if the role route is empty.
            # --------------------------------------------

            try:

                if (
                    page.locator(
                        CARD_SELECTOR
                    ).count()
                    == 0
                ):

                    fallback = (
                        "https://wellfound.com/jobs"
                        f"?keyword={quote(keyword)}"
                    )

                    print(
                        "[wellfound] falling back "
                        "to keyword search."
                    )

                    if not _goto(
                        page,
                        fallback,
                    ):
                        print("[wellfound] browser page closed; stopping discovery.")
                        return

            except Exception:
                pass

            for page_number in range(
                1,
                max_pages_per_keyword + 1,
            ):

                print(
                    f"[wellfound] reading page "
                    f"{page_number}"
                )

                entries = _extract_cards(
                    page
                )

                new_jobs: list[
                    JobCard
                ] = []

                for entry in entries:

                    job = _parse_card(
                        entry,
                        keyword,
                    )

                    if job is None:
                        continue

                    # ----------------------------------------
                    # Remote-only gate
                    # ----------------------------------------

                    if remote_only_enabled():

                        # Jobs from the remote
                        # filtered search are
                        # trusted as remote.
                        job.location = (
                            job.location
                            or "Remote"
                        )

                    try:

                        check_job_remote(
                            title=job.title,
                            location=job.location,
                            source="wellfound",
                            enabled=self.ctx.search_config.get("remote_only"),
                        )

                    except Exception as rejection:

                        print(
                            f"[wellfound] rejected: "
                            f"{rejection}"
                        )

                        continue

                    if (
                        job.job_id
                        in seen
                    ):
                        continue

                    if (
                        min_salary
                        and job.parsed_salary
                        is not None
                        and job.parsed_salary
                        < min_salary
                    ):
                        continue

                    seen.add(
                        job.job_id
                    )

                    new_jobs.append(
                        job
                    )

                print(
                    f"[wellfound] {keyword} "
                    f"page {page_number}: "
                    f"{len(new_jobs)} new "
                    "job(s)"
                )

                for job in new_jobs:

                    print(
                        f"[wellfound] job "
                        f"{job.title[:80]} | "
                        f"id={job.job_id}"
                    )

                    yield job

                # ----------------------------------------
                # Scroll to load more results.
                # ----------------------------------------

                before_count = len(
                    entries
                )

                try:

                    page.mouse.wheel(
                        0,
                        1800,
                    )

                    page.wait_for_timeout(
                        1200
                    )

                except Exception as exc:

                    print(
                        "[wellfound] scroll "
                        "failed: "
                        f"{type(exc).__name__}"
                    )

                    try:
                        if page.is_closed():
                            print("[wellfound] browser page closed; stopping discovery.")
                            return
                    except Exception:
                        print("[wellfound] browser page closed; stopping discovery.")
                        return

                    break

                after_entries = (
                    _extract_cards(page)
                )

                if (
                    len(after_entries)
                    <= before_count
                ):

                    print(
                        "[wellfound] no new jobs "
                        "after scroll."
                    )

                    break

    # ----------------------------------------------------
    # Apply
    # ----------------------------------------------------

    def apply_to_job(
        self,
        job: JobCard,
    ) -> ApplyResult:

        page = self.page

        if page is not None and page.is_closed():

            # Recreate a dead page instead of
            # failing every remaining job.
            try:

                page = (
                    self.ctx.context.new_page()
                )

                self.page = page

            except Exception:

                self.page = None
                page = None

        if page is None:

            return ApplyResult(
                "failed",
                note="no page",
            )

        print(
            f"[wellfound] applying to "
            f"{job.title[:80]}"
        )

        _goto(
            page,
            job.url,
        )

        # ----------------------------------------------------
        # Open the application CTA.
        # ----------------------------------------------------

        try:

            cta = page.locator(
                APPLY_BUTTON_SELECTOR
            ).first

            cta.click(
                timeout=8_000
            )

            page.wait_for_timeout(
                1_500
            )

        except Exception as exc:

            print(
                "[wellfound] no apply CTA "
                f"found ({type(exc).__name__})."
            )

            return ApplyResult(
                "failed",
                note="no apply button",
                application_url=job.url,
            )

        profile = self.ctx.profile

        resume_path = (
            profile.get(
                "resume_path",
                "",
            )
            or ""
        )

        import os

        resume_exists = bool(
            resume_path
            and os.path.exists(
                resume_path
            )
        )

        # ----------------------------------------------------
        # Step loop through the modal form.
        # ----------------------------------------------------

        for step in range(
            self.ctx.max_agent_steps
        ):

            body_text = ""

            try:

                body_text = (
                    page.locator("body")
                    .inner_text(
                        timeout=2_000
                    )
                    .lower()
                )

            except Exception:
                pass

            # --------------------------------------------
            # Success markers.
            # --------------------------------------------

            for marker in (
                "application sent",
                "applied",
                "thanks",
            ):

                if marker in body_text:

                    print(
                        "[wellfound] success "
                        f"marker: '{marker}'"
                    )

                    return ApplyResult(
                        "applied",
                        note=(
                            "confirmed via page "
                            "text"
                        ),
                        application_url=(
                            job.url
                        ),
                    )

            # --------------------------------------------
            # Fill visible inputs heuristically.
            # --------------------------------------------

            self._fill_visible_inputs(
                page,
                profile,
                resume_exists,
                resume_path,
            )

            self._handle_choices(
                page
            )

            # --------------------------------------------
            # Final submit vs dry run.
            # --------------------------------------------

            submit_button = None

            for label in (
                "Submit Application",
                "Submit",
                "Send Application",
            ):

                try:

                    candidate = (
                        page.locator(
                            "button:has-text("
                            f"'{label}')"
                        ).first
                    )

                    if (
                        candidate.is_visible()
                    ):

                        submit_button = (
                            candidate
                        )

                        break

                except Exception:
                    continue

            if submit_button is not None:

                if (
                    not self.ctx.auto_submit
                ):

                    print(
                        "[wellfound] dry run: "
                        "final submit visible "
                        "but auto_submit=False."
                    )

                    return ApplyResult(
                        "dry_run",
                        note=(
                            "would submit"
                        ),
                        application_url=(
                            job.url
                        ),
                    )

                try:

                    submit_button.click(
                        timeout=5_000
                    )

                    page.wait_for_timeout(
                        2_000
                    )

                    print(
                        "[wellfound] submitted."
                    )

                except Exception as exc:

                    print(
                        "[wellfound] submit "
                        f"click failed: "
                        f"{type(exc).__name__}"
                    )

            # --------------------------------------------
            # Advance to the next step.
            # --------------------------------------------

            advanced = False

            for label in (
                "Next",
                "Continue",
                "Review",
            ):

                try:

                    next_button = (
                        page.locator(
                            "button:has-text("
                            f"'{label}')"
                        ).first
                    )

                    if (
                        next_button.is_visible()
                    ):

                        next_button.click(
                            timeout=3_000
                        )

                        page.wait_for_timeout(
                            1_200
                        )

                        advanced = True

                        break

                except Exception:
                    continue

            if not advanced:

                try:

                    close_or_done = (
                        page.locator(
                            "button:has-text('Done'), "
                            "button[aria-label='Close']"
                        ).first
                    )

                    if (
                        close_or_done.is_visible()
                    ):

                        break

                except Exception:
                    pass

                print(
                    "[wellfound] stuck at step "
                    f"{step + 1}; no advance "
                    "control found."
                )

        print(
            "[wellfound] max steps reached."
        )

        return ApplyResult(
            "failed",
            note="max steps reached",
            application_url=job.url,
        )

    # ----------------------------------------------------
    # Form filling helpers
    # ----------------------------------------------------

    def _fill_visible_inputs(
        self,
        page: Page,
        profile: dict,
        resume_exists: bool,
        resume_path: str,
    ) -> None:

        first_name = profile.get(
            "first_name",
            "",
        )

        last_name = profile.get(
            "last_name",
            "",
        )

        full_name = profile.get(
            "name",
            "",
        )

        value_map = {
            "first name": first_name,
            "firstname": first_name,
            "last name": last_name,
            "lastname": last_name,
            "full name": full_name,
            "name": full_name,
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
            "url": profile.get(
                "linkedin",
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

        inputs = page.locator(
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

                tag = field.evaluate(
                    "el => el.tagName.toLowerCase()"
                )

                input_type = (
                    field.get_attribute(
                        "type"
                    )
                    or ""
                ).lower()

                if input_type == "file":

                    if resume_exists:

                        field.set_input_files(
                            resume_path
                        )

                        print(
                            "[wellfound] resume "
                            "attached."
                        )

                    continue

                current_value = ""

                try:

                    current_value = (
                        field.input_value(
                            timeout=1_000
                        )
                    )

                except Exception:
                    pass

                if current_value:
                    continue

                label = (
                    field.get_attribute(
                        "placeholder"
                    )
                    or field.get_attribute(
                        "name"
                    )
                    or field.get_attribute(
                        "aria-label"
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

    def _handle_choices(
        self,
        page: Page,
    ) -> None:
        """
        Required checkboxes get checked; radio groups get
        their first option selected.
        """

        checkboxes = page.locator(
            "input[type='checkbox']"
        )

        try:
            cb_count = (
                checkboxes.count()
            )
        except Exception:
            cb_count = 0

        for index in range(cb_count):

            box = checkboxes.nth(index)

            try:

                if (
                    not box.is_visible()
                ):
                    continue

                if (
                    not box.is_checked()
                ):

                    box.check(
                        timeout=2_000
                    )

            except Exception:
                continue

        radios = page.locator(
            "input[type='radio']"
        )

        try:
            radio_count = (
                radios.count()
            )
        except Exception:
            radio_count = 0

        handled_groups: set[
            str
        ] = set()

        for index in range(radio_count):

            radio = radios.nth(index)

            try:

                if (
                    not radio.is_visible()
                ):
                    continue

                group = (
                    radio.get_attribute(
                        "name"
                    )
                    or f"__idx_{index}"
                )

                if group in handled_groups:
                    continue

                handled_groups.add(
                    group
                )

                if (
                    not radio.is_checked()
                ):

                    radio.check(
                        timeout=2_000
                    )

            except Exception:
                continue
