from __future__ import annotations

import os
import re
from typing import Any, Iterator
from urllib.parse import quote, urlencode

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

from apps.jobboards.remote_filter import check_job_remote
from apps.jobboards.search import JobCard, parse_salary


# ============================================================
# Constants
# ============================================================

TAG = "[indeed]"

HOME_URL = "https://www.indeed.com/"

SEARCH_BASE = "https://www.indeed.com/jobs"

JOB_URL_BASE = "https://www.indeed.com/viewjob?jk="

LOGIN_URL_MARKERS = (
    "/account/login",
)

CARD_SELECTORS = (
    "div.job_seen_beacon",
)

LINK_SELECTOR = "h2.jobTitle a[href*='/viewjob?jk=']"


# ============================================================
# Generic apply flow
# ============================================================


class _GenericApplyFlow:
    """
    Self-contained generic application flow for Indeed.

    Opens the job page, clicks the primary apply control and
    then walks whatever multi-step form appears:

        fill visible fields -> click continue/next -> repeat

    until a success marker is seen or steps are exhausted.
    """

    def __init__(
        self,
        page: Page,
        ctx: BoardContext,
    ) -> None:

        self.page = page
        self.ctx = ctx

    # ========================================================
    # Result helper
    # ========================================================

    def _result(
        self,
        status: str,
        note: str = "",
    ) -> ApplyResult:

        try:
            url = self.page.url
        except Exception:
            url = ""

        return ApplyResult(
            status=status,
            note=note,
            application_url=url,
        )

    # ========================================================
    # Profile value helpers
    # ========================================================

    def _profile_value(
        self,
        key: str,
        default: str = "",
    ) -> str:

        value = self.ctx.profile.get(
            key
        )

        if value is None:
            return default

        return str(value)

    def _cover_letter(self) -> str:

        headline = self._profile_value(
            "current_role"
        )

        skills = self.ctx.profile.get(
            "skills",
            [],
        )

        if isinstance(skills, list):
            top_skills = ", ".join(
                skills[:6]
            )
        else:
            top_skills = str(skills)

        return (
            f"I am applying for this position. I work as a "
            f"{headline} with hands-on experience in "
            f"{top_skills}. I would be glad to contribute "
            f"and learn with your team."
        )

    # ========================================================
    # Field classification
    # ========================================================

    def _field_context_text(
        self,
        field: Any,
    ) -> str:

        parts: list[str] = []

        for attr in (
            "placeholder",
            "aria-label",
            "name",
            "id",
        ):

            try:

                value = field.get_attribute(
                    attr,
                    timeout=500,
                )

                if value:
                    parts.append(value)

            except Exception:
                continue

        # Associated label element.

        try:

            label_id = field.get_attribute(
                "id",
                timeout=500,
            )

            if label_id:

                label = self.page.locator(
                    f"label[for='{label_id}']"
                )

                if label.count() > 0:

                    parts.append(
                        label.first.inner_text(
                            timeout=500
                        )
                    )

        except Exception:
            pass

        return " ".join(parts).lower()

    def _value_for_field(
        self,
        context: str,
    ) -> str | None:

        profile = self.ctx.profile

        if re.search(
            r"email|e-mail",
            context,
        ):
            return self._profile_value(
                "email"
            )

        if re.search(
            r"phone|mobile|tel",
            context,
        ):
            return self._profile_value(
                "phone"
            )

        if re.search(
            r"linkedin",
            context,
        ):
            return self._profile_value(
                "linkedin"
            )

        if re.search(
            r"github",
            context,
        ):
            return self._profile_value(
                "github"
            )

        if re.search(
            r"website|portfolio|url|link(?!edin)",
            context,
        ):
            return self._profile_value(
                "resume_link"
            )

        if re.search(
            r"first.?name",
            context,
        ):
            return self._profile_value(
                "first_name"
            )

        if re.search(
            r"last.?name|surname",
            context,
        ):
            return self._profile_value(
                "last_name"
            )

        if re.search(
            r"full.?name|^name$|\bname\b",
            context,
        ):
            return self._profile_value(
                "name"
            )

        if re.search(
            r"location|city",
            context,
        ):
            return self._profile_value(
                "current_city"
            )

        if re.search(
            r"cover.?(letter|note)|message|summary|about",
            context,
        ):
            return self._cover_letter()

        if re.search(
            r"company",
            context,
        ):
            return self._profile_value(
                "current_company"
            )

        if re.search(
            r"title|role|position",
            context,
        ):
            return self._profile_value(
                "current_role"
            )

        return None

    # ========================================================
    # Field filling
    # ========================================================

    def _fill_visible_fields(self) -> int:

        filled = 0

        selector = (
            "input[type='text'], "
            "input[type='email'], "
            "input[type='tel'], "
            "input[type='url'], "
            "input:not([type]), "
            "textarea"
        )

        try:
            fields = self.page.locator(
                selector
            )
            count = fields.count()
        except Exception:
            return 0

        for index in range(count):

            field = fields.nth(index)

            try:

                if not field.is_visible():
                    continue

                input_type = (
                    field.get_attribute(
                        "type",
                        timeout=500,
                    )
                    or ""
                ).lower()

                if input_type in {
                    "hidden",
                    "file",
                    "checkbox",
                    "radio",
                    "submit",
                    "button",
                }:
                    continue

                current = (
                    field.input_value(
                        timeout=1000
                    )
                )

                if current.strip():
                    continue

                context = (
                    self._field_context_text(
                        field
                    )
                )

                value = self._value_for_field(
                    context
                )

                if not value:
                    continue

                field.fill(
                    value,
                    timeout=3000,
                )

                filled += 1

                print(
                    f"{TAG} filled field "
                    f"(#{index}) <- {context[:60]!r}"
                )

            except Exception:
                continue

        # ----------------------------------------------------
        # Resume upload
        # ----------------------------------------------------

        resume_path = self._profile_value(
            "resume_path"
        )

        if resume_path and os.path.exists(
            resume_path
        ):

            try:

                file_input = (
                    self.page.locator(
                        "input[type='file']"
                    )
                )

                if file_input.count() > 0:

                    file_input.first.set_input_files(
                        resume_path,
                        timeout=5000,
                    )

                    filled += 1

                    print(
                        f"{TAG} resume uploaded."
                    )

            except Exception as exc:

                print(
                    f"{TAG} resume upload skipped: "
                    f"{type(exc).__name__}"
                )

        return filled

    # ========================================================
    # Controls
    # ========================================================

    def _find_button_by_text(
        self,
        pattern: str,
    ) -> Any | None:

        selector = (
            "button, a[role='button'], "
            "input[type='submit']"
        )

        try:
            buttons = self.page.locator(
                selector
            )
            count = buttons.count()
        except Exception:
            return None

        regex = re.compile(
            pattern,
            re.I,
        )

        for index in range(count):

            button = buttons.nth(index)

            try:

                if not button.is_visible():
                    continue

                text = button.inner_text(
                    timeout=500
                )

                aria = (
                    button.get_attribute(
                        "aria-label",
                        timeout=500,
                    )
                    or ""
                )

                combined = (
                    f"{text} {aria}".strip()
                )

                if regex.search(combined):
                    return button

            except Exception:
                continue

        return None

    def _click_apply_control(self) -> bool:

        selectors = (
            "#indeedApplyButton",
            "div.jobsearch-IndeedApplyButton button",
            "div.jobsearch-IndeedApplyButton a",
        )

        for selector in selectors:

            try:

                control = self.page.locator(
                    selector
                )

                if control.count() > 0:

                    control.first.click(
                        timeout=8000
                    )

                    print(
                        f"{TAG} clicked apply "
                        f"control: {selector}"
                    )

                    return True

            except Exception:
                continue

        control = self._find_button_by_text(
            r"apply\s*now|\bapply\b"
        )

        if control is not None:

            try:

                control.click(timeout=8000)

                print(
                    f"{TAG} clicked apply "
                    "by text."
                )

                return True

            except Exception:
                pass

        return False

    def _success_detected(self) -> bool:

        markers = (
            "application submitted",
            "thanks for applying",
            "successfully applied",
        )

        try:
            text = self.page.locator(
                "body"
            ).inner_text().lower()
        except Exception:
            return False

        for marker in markers:

            if marker in text:
                return True

        return False

    def _final_submit_found(self) -> bool:

        button = self._find_button_by_text(
            r"^submit(\s+application)?$"
        )

        return button is not None

    # ========================================================
    # Main loop
    # ========================================================

    def run(
        self,
        job: JobCard,
    ) -> ApplyResult:

        # ----------------------------------------------------
        # Open the job page
        # ----------------------------------------------------

        try:

            self.page.goto(
                job.url,
                wait_until="commit",
                timeout=30_000,
            )

            self.page.wait_for_timeout(
                1500
            )

        except Exception as exc:

            return self._result(
                "failed",
                (
                    "Could not open job: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

        # ----------------------------------------------------
        # Click primary apply control
        # ----------------------------------------------------

        if not self._click_apply_control():

            return self._result(
                "skipped",
                "No apply control found.",
            )

        print(
            f"{TAG} apply dialog opening..."
        )

        try:
            self.page.wait_for_timeout(
                1500
            )
        except Exception:
            pass

        # ----------------------------------------------------
        # Walk the form steps
        # ----------------------------------------------------

        max_steps = max(
            1,
            self.ctx.max_agent_steps,
        )

        for step in range(
            1,
            max_steps + 1,
        ):

            print(
                f"{TAG} step {step}/"
                f"{max_steps}"
            )

            # --------------------------------------------
            # Success?
            # --------------------------------------------

            if self._success_detected():

                return self._result(
                    "applied",
                    "Application submitted.",
                )

            # --------------------------------------------
            # Fill what we can
            # --------------------------------------------

            self._fill_visible_fields()

            # --------------------------------------------
            # Final submit guard (dry run)
            # --------------------------------------------

            if self._final_submit_found():

                if not self.ctx.auto_submit:

                    print(
                        f"{TAG} final submit found; "
                        "auto_submit disabled."
                    )

                    return self._result(
                        "dry_run",
                        "would submit",
                    )

                submit = self._find_button_by_text(
                    r"^submit(\s+application)?$"
                )

                try:

                    submit.scroll_into_view_if_needed(
                        timeout=3000
                    )

                    submit.click(
                        timeout=8000
                    )

                    print(
                        f"{TAG} submit clicked."
                    )

                except Exception as exc:

                    print(
                        f"{TAG} submit click failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                try:
                    self.page.wait_for_timeout(
                        2000
                    )
                except Exception:
                    pass

                if self._success_detected():

                    return self._result(
                        "applied",
                        "Application submitted.",
                    )

                continue

            # --------------------------------------------
            # Continue / next / review
            # --------------------------------------------

            progress = (
                self._find_button_by_text(
                    r"next|continue|submit application|review"
                )
            )

            if progress is not None:

                try:

                    progress.scroll_into_view_if_needed(
                        timeout=3000
                    )

                    progress.click(
                        timeout=8000
                    )

                    print(
                        f"{TAG} progress button "
                        "clicked."
                    )

                except Exception as exc:

                    print(
                        f"{TAG} progress click failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                try:
                    self.page.wait_for_timeout(
                        1200
                    )
                except Exception:
                    pass

                continue

            # --------------------------------------------
            # Nothing actionable this step
            # --------------------------------------------

            try:
                self.page.wait_for_timeout(
                    1000
                )
            except Exception:
                pass

        return self._result(
            "failed",
            "max steps reached",
        )


# ============================================================
# Board
# ============================================================


@register_board
class IndeedBoard(JobBoard):
    """
    Indeed adapter.

    Search + apply through a single page opened from the
    shared browser context.
    """

    name = "indeed"

    # ========================================================
    # Page management
    # ========================================================

    def _ensure_page(self) -> Page:

        if self.page is None:

            self.page = (
                self.ctx.context.new_page()
            )

        return self.page

    # ========================================================
    # Login
    # ========================================================

    def _login_markers_present(
        self,
        page: Page,
    ) -> bool:

        try:

            url = page.url.lower()

        except Exception:
            return True

        if any(
            marker in url
            for marker in LOGIN_URL_MARKERS
        ):
            return True

        try:

            if (
                page.locator(
                    "form[action*='login']"
                ).count()
                > 0
            ):
                return True

        except Exception:
            pass

        return False

    def login(self) -> Page:

        page = self._ensure_page()

        print(f"{TAG} checking login state...")

        try:

            page.goto(
                HOME_URL,
                wait_until="commit",
                timeout=30_000,
            )

            page.wait_for_timeout(2000)

        except Exception as exc:

            print(
                f"{TAG} goto warning: "
                f"{type(exc).__name__}: {exc}"
            )

        if not self._login_markers_present(page):

            print(
                f"{TAG} already logged in."
            )

            return page

        print(f"{TAG} login required.")

        try:

            email, password = resolve_credentials(
                "indeed",
            )

        except Exception as exc:

            raise RuntimeError(
                f"Indeed credentials unavailable: {exc}"
            ) from exc

        # ----------------------------------------------------
        # Fill credentials
        # ----------------------------------------------------

        email_selectors = (
            "#ifl-InputFormField-emailOrPhone",
            "input[type='email']",
        )

        filled_email = False

        for selector in email_selectors:

            try:

                field = page.locator(
                    selector
                )

                if field.count() > 0:

                    field.first.fill(
                        email,
                        timeout=8000,
                    )

                    filled_email = True

                    break

            except Exception:
                continue

        if not filled_email:

            raise RuntimeError(
                "Indeed login failed"
            )

        try:

            password_selectors = (
                "#ifl-InputFormField-password",
                "input[type='password']",
            )

            filled_password = False

            for selector in password_selectors:

                field = page.locator(
                    selector
                )

                if field.count() > 0:

                    field.first.fill(
                        password,
                        timeout=8000,
                    )

                    filled_password = True

                    break

            if not filled_password:

                raise RuntimeError(
                    "password field not found"
                )

        except Exception as exc:

            print(
                f"{TAG} password fill failed: "
                f"{type(exc).__name__}: {exc}"
            )

            raise RuntimeError(
                "Indeed login failed"
            )

        # ----------------------------------------------------
        # Submit
        # ----------------------------------------------------

        clicked = False

        try:

            button = page.locator(
                "button[type='submit']"
            )

            if button.count() > 0:

                button.first.click(
                    timeout=8000
                )

                clicked = True

        except Exception:
            pass

        if not clicked:

            try:

                page.keyboard.press("Enter")

            except Exception:
                pass

        try:
            page.wait_for_timeout(3000)
        except Exception:
            pass

        # ----------------------------------------------------
        # Verify by revisiting the homepage
        # ----------------------------------------------------

        try:

            page.goto(
                HOME_URL,
                wait_until="commit",
                timeout=30_000,
            )

            page.wait_for_timeout(2000)

        except Exception as exc:

            print(
                f"{TAG} verify goto warning: "
                f"{type(exc).__name__}: {exc}"
            )

        if self._login_markers_present(page):

            print(
                f"{TAG} native flow failed; "
                "trying universal auth engine..."
            )

            fallback = universal_login_fallback(
                self.ctx.context,
                page,
                "indeed",
                headless=self.ctx.headless,
            )

            if (
                not fallback.ok
                or self._login_markers_present(page)
            ):

                raise RuntimeError(
                    "Indeed login failed"
                )

        print(f"{TAG} login ok.")

        return page

    # ========================================================
    # Extraction helpers
    # ========================================================

    def _job_id_from_href(
        self,
        href: str,
    ) -> str | None:

        if not href:
            return None

        match = re.search(
            r"[?&]jk=([A-Za-z0-9_-]+)",
            href,
        )

        if match:
            return match.group(1)

        return None

    def _extract_cards(
        self,
        page: Page,
    ) -> list[dict[str, str]]:

        result: list[
            dict[str, str]
        ] = []

        for card_selector in CARD_SELECTORS:

            try:

                cards = page.locator(
                    card_selector
                )

                count = cards.count()

            except Exception:
                continue

            for index in range(count):

                card = cards.nth(index)

                entry = self._parse_card(
                    card
                )

                if entry is not None:
                    result.append(entry)

            if result:
                break

        return result

    def _parse_card(
        self,
        card: Any,
    ) -> dict[str, str] | None:

        try:

            href = ""

            title = ""

            try:

                link = card.locator(
                    LINK_SELECTOR
                )

                if link.count() == 0:
                    return None

                anchor = link.first

                href = (
                    anchor.get_attribute(
                        "href",
                        timeout=500,
                    )
                    or ""
                )

                title = re.sub(
                    r"\s+",
                    " ",
                    anchor.inner_text(
                        timeout=500
                    ),
                ).strip()

            except Exception:
                return None

            job_id = self._job_id_from_href(
                href
            )

            if not job_id:
                return None

            # Strip Indeed's "new" badge prefix.

            title = re.sub(
                r"^new\s+",
                "",
                title,
                flags=re.I,
            )

            if not title:
                return None

            # ------------------------------------------------
            # Company
            # ------------------------------------------------

            company = ""

            for company_selector in (
                "span[data-testid='company-name']",
                ".companyName",
            ):

                try:

                    node = card.locator(
                        company_selector
                    )

                    if node.count() > 0:

                        company = re.sub(
                            r"\s+",
                            " ",
                            node.first.inner_text(
                                timeout=500
                            ),
                        ).strip()

                        break

                except Exception:
                    continue

            # ------------------------------------------------
            # Salary text
            # ------------------------------------------------

            salary_match = re.search(
                r"(?:₹|\$|INR)?\s*"
                r"\d+(?:[.,]\d+)?"
                r"(?:\s*(?:K|M|L|LPA))?"
                r"(?:\s*/?\s*"
                r"(?:yr|year|month|mo|hr|hour))?",
                card.inner_text(
                    timeout=500
                ),
                re.I,
            )

            salary_text = (
                salary_match.group(0)
                if salary_match
                else ""
            )

            # ------------------------------------------------
            # Location
            # ------------------------------------------------

            location = ""

            for location_selector in (
                "div[data-testid='text-location']",
                ".companyLocation",
            ):

                try:

                    node = card.locator(
                        location_selector
                    )

                    if node.count() > 0:

                        location = re.sub(
                            r"\s+",
                            " ",
                            node.first.inner_text(
                                timeout=500
                            ),
                        ).strip()

                        break

                except Exception:
                    continue

            return {
                "job_id": job_id,
                "title": title,
                "company": company,
                "salary": salary_text,
                "location": location,
            }

        except Exception:
            return None

    # ========================================================
    # Navigation
    # ========================================================

    def _build_search_url(
        self,
        keyword: str,
        location: str,
        page_number: int,
    ) -> str:

        params: dict[str, str] = {
            "q": keyword,
            "l": location,
        }

        if page_number > 1:

            params["start"] = str(
                10 * (page_number - 1)
            )

        query = urlencode(
            params,
            quote_via=quote,
        )

        return f"{SEARCH_BASE}?{query}"

    def _goto_search(
        self,
        page: Page,
        url: str,
    ) -> bool:

        print(f"{TAG} navigating...")

        try:

            page.goto(
                url,
                wait_until="commit",
                timeout=30_000,
            )

        except Exception as exc:

            print(
                f"{TAG} goto warning: "
                f"{type(exc).__name__}: {exc}"
            )

        try:
            page.wait_for_timeout(1500)
        except Exception:
            pass

        return True

    # ========================================================
    # stream_jobs
    # ========================================================

    def stream_jobs(
        self,
        keywords: list[str],
        location: str,
        job_types: list[str] | None = None,
        min_salary: float = 0,
        max_pages_per_keyword: int = 3,
    ) -> Iterator[JobCard]:

        page = self._ensure_page()

        seen: set[str] = set()

        for keyword in keywords:

            print(
                f"\n{TAG} keyword={keyword!r}"
            )

            for page_number in range(
                1,
                max_pages_per_keyword + 1,
            ):

                search_url = (
                    self._build_search_url(
                        keyword,
                        location,
                        page_number,
                    )
                )

                if not self._goto_search(
                    page,
                    search_url,
                ):
                    break

                entries = self._extract_cards(
                    page
                )

                new_jobs: list[
                    JobCard
                ] = []

                for entry in entries:

                    job_id = entry["job_id"]

                    if job_id in seen:
                        continue

                    seen.add(job_id)

                    salary_text = entry[
                        "salary"
                    ]

                    job = JobCard(
                        job_id=job_id,
                        title=entry["title"][
                            :200
                        ],
                        company=entry[
                            "company"
                        ][:160],
                        url=(
                            JOB_URL_BASE
                            + job_id
                        ),
                        salary_text=salary_text,
                        parsed_salary=parse_salary(
                            salary_text
                        ),
                        search_keyword=keyword,
                        location=entry.get(
                            "location",
                            "",
                        ),
                    )

                    # ----------------------------------------
                    # Remote-only gate
                    # ----------------------------------------

                    try:

                        check_job_remote(
                            title=job.title,
                            location=job.location,
                            source="indeed",
                        )

                    except Exception as rejection:

                        print(
                            f"[indeed] rejected: "
                            f"{rejection}"
                        )

                        continue

                    if (
                        min_salary
                        and job.parsed_salary
                        is not None
                        and job.parsed_salary
                        < min_salary
                    ):
                        continue

                    new_jobs.append(job)

                print(
                    f"{TAG} {keyword} page "
                    f"{page_number}: "
                    f"{len(new_jobs)} new job(s)"
                )

                for job in new_jobs:

                    print(
                        f"{TAG} job "
                        f"{job.title[:80]} "
                        f"| id={job.job_id}"
                    )

                    yield job

                if not entries:
                    break

    # ========================================================
    # apply_to_job
    # ========================================================

    def apply_to_job(
        self,
        job: JobCard,
    ) -> ApplyResult:

        page = self._ensure_page()

        print(
            f"{TAG} applying to "
            f"{job.title[:80]} "
            f"| id={job.job_id}"
        )

        flow = _GenericApplyFlow(
            page=page,
            ctx=self.ctx,
        )

        return flow.run(job)
