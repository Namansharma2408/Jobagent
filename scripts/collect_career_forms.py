#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)


# ============================================================
# Configuration
# ============================================================

OUTPUT_DIR = Path("data/career_collection")

OUTPUT_FILE = (
    OUTPUT_DIR / "career_forms.json"
)

LOG_DIR = (
    OUTPUT_DIR / "logs"
)

HIMALAYAS_API = (
    "https://himalayas.app/jobs/api"
)

REQUEST_TIMEOUT = 20

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 "
    "(KHTML, like Gecko) "
    "Chrome/130.0 Safari/537.36"
)

DEFAULT_LIMIT = 500

REQUEST_DELAY = 0.5

BROWSER_DELAY = 1.0


# ============================================================
# HTTP session
# ============================================================

session = requests.Session()

session.headers.update(
    {
        "User-Agent": USER_AGENT,
        "Accept": (
            "application/json,"
            "text/html,"
            "application/xhtml+xml"
        ),
    }
)


# ============================================================
# Generic utilities
# ============================================================

def now_iso() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def normalize_text(
    value,
) -> str:

    if value is None:
        return ""

    value = str(value)

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def canonical_url(
    url: str,
) -> str:

    parsed = urlparse(url)

    return (
        f"{parsed.scheme.lower()}://"
        f"{parsed.netloc.lower()}"
        f"{parsed.path.rstrip('/')}"
    )


def hostname(
    url: str,
) -> str:

    return (
        urlparse(url)
        .netloc
        .lower()
        .split(":")[0]
    )


def is_http_url(
    url: str,
) -> bool:

    try:

        return urlparse(
            url
        ).scheme in {
            "http",
            "https",
        }

    except Exception:

        return False


def safe_filename(
    value: str,
) -> str:

    value = normalize_text(
        value
    )

    value = re.sub(
        r"[^a-zA-Z0-9._-]+",
        "_",
        value,
    )

    return (
        value[:100]
        or "unknown"
    )


def question_key(
    question: str,
) -> str:

    value = normalize_text(
        question
    ).lower()

    value = re.sub(
        r"[^a-z0-9\s]",
        "",
        value,
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


# ============================================================
# ATS detection
# ============================================================

ATS_HOSTS = {
    "greenhouse": (
        "greenhouse.io",
        "greenhouse.com",
    ),
    "lever": (
        "lever.co",
    ),
    "ashby": (
        "ashbyhq.com",
    ),
    "workday": (
        "myworkdayjobs.com",
        "workday.com",
    ),
    "smartrecruiters": (
        "smartrecruiters.com",
    ),
    "recruitee": (
        "recruitee.com",
    ),
    "breezy": (
        "breezy.hr",
    ),
    "bamboohr": (
        "bamboohr.com",
    ),
    "personio": (
        "personio.com",
    ),
}


def detect_ats(
    url: str,
) -> str | None:

    host = hostname(url)

    for ats, domains in ATS_HOSTS.items():

        for domain in domains:

            if (
                host == domain
                or host.endswith(
                    "." + domain
                )
            ):

                return ats

    return None


# ============================================================
# URL validation
# ============================================================

def is_allowed_application_url(
    url: str,
) -> bool:

    """
    Only accept URLs which appear to belong
    to a recognized career/application platform.

    This intentionally rejects arbitrary external
    websites returned by a job aggregator.
    """

    if not is_http_url(url):
        return False

    ats = detect_ats(url)

    if ats:
        return True

    host = hostname(url)

    # Common legitimate career URL patterns.

    allowed_patterns = (
        "careers.",
        "career.",
        "jobs.",
        "job.",
        "/careers",
        "/career",
        "/jobs",
        "/job/",
        "/apply",
        "/application",
    )

    url_lower = url.lower()

    return any(
        pattern in url_lower
        for pattern in allowed_patterns
    )


# ============================================================
# Persistent storage
# ============================================================

def default_data() -> dict:

    return {
        "version": "2.0",
        "created_at": now_iso(),
        "updated_at": now_iso(),

        "jobs": [],

        "forms": [],

        "questions": {},

        "statistics": {
            "jobs_discovered": 0,
            "jobs_processed": 0,
            "forms_collected": 0,
            "unique_questions": 0,
            "question_occurrences": 0,
        },
    }


def load_data() -> dict:

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not OUTPUT_FILE.exists():

        return default_data()

    try:

        return json.loads(
            OUTPUT_FILE.read_text(
                encoding="utf-8"
            )
        )

    except Exception as exc:

        print(
            "[storage] Could not read "
            f"{OUTPUT_FILE}: {exc}"
        )

        backup = (
            OUTPUT_FILE.with_suffix(
                ".broken.json"
            )
        )

        try:

            OUTPUT_FILE.rename(
                backup
            )

            print(
                f"[storage] Broken file moved "
                f"to {backup}"
            )

        except Exception:
            pass

        return default_data()


def save_data(
    data: dict,
) -> None:

    data["updated_at"] = now_iso()

    data["statistics"] = {
        "jobs_discovered": len(
            data.get(
                "jobs",
                [],
            )
        ),
        "jobs_processed": (
            len(
                data.get(
                    "jobs",
                    [],
                )
            )
        ),
        "forms_collected": len(
            data.get(
                "forms",
                [],
            )
        ),
        "unique_questions": len(
            data.get(
                "questions",
                {},
            )
        ),
        "question_occurrences": sum(
            item.get(
                "occurrences",
                0,
            )
            for item in data.get(
                "questions",
                {},
            ).values()
        ),
    }

    temp_file = OUTPUT_FILE.with_suffix(
        ".tmp"
    )

    temp_file.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    temp_file.replace(
        OUTPUT_FILE
    )


# ============================================================
# Himalayas discovery
# ============================================================

def discover_himalayas_jobs(
    max_jobs: int,
) -> list[dict]:

    """
    Discover legitimate public jobs through
    Himalayas' public API.

    We do NOT crawl Himalayas HTML.

    We use the API's application link as the
    next-stage URL.
    """

    print()
    print(
        "[discovery] Himalayas API"
    )

    jobs = []

    offset = 0

    while len(jobs) < max_jobs:

        remaining = (
            max_jobs
            - len(jobs)
        )

        limit = min(
            20,
            remaining,
        )

        try:

            response = session.get(
                HIMALAYAS_API,
                params={
                    "offset": offset,
                    "limit": limit,
                },
                timeout=REQUEST_TIMEOUT,
            )

            response.raise_for_status()

            payload = response.json()

        except Exception as exc:

            print(
                "[discovery] Himalayas "
                f"request failed: {exc}"
            )

            break

        batch = (
            payload.get(
                "jobs",
                []
            )
            if isinstance(
                payload,
                dict,
            )
            else []
        )

        if not batch:

            break

        for raw_job in batch:

            application_url = (
                raw_job.get(
                    "applicationLink"
                )
                or raw_job.get(
                    "application_url"
                )
                or raw_job.get(
                    "applyUrl"
                )
                or raw_job.get(
                    "apply_url"
                )
            )

            if not application_url:

                continue

            if not is_allowed_application_url(
                application_url
            ):

                continue

            jobs.append(
                {
                    "discovery_source": (
                        "himalayas"
                    ),
                    "discovered_at": now_iso(),

                    "external_id": (
                        raw_job.get("id")
                    ),

                    "title": normalize_text(
                        raw_job.get(
                            "title"
                        )
                    ),

                    "company": normalize_text(
                        raw_job.get(
                            "companyName"
                        )
                        or raw_job.get(
                            "company"
                        )
                        or ""
                    ),

                    "location": (
                        raw_job.get(
                            "location"
                        )
                    ),

                    "employment_type": (
                        raw_job.get(
                            "employmentType"
                        )
                    ),

                    "application_url": (
                        canonical_url(
                            application_url
                        )
                    ),

                    "job_url": (
                        raw_job.get(
                            "url"
                        )
                        or raw_job.get(
                            "jobUrl"
                        )
                    ),
                }
            )

        print(
            "[discovery] "
            f"offset={offset} "
            f"accepted={len(jobs)}"
        )

        if len(batch) < limit:

            break

        offset += limit

        time.sleep(
            REQUEST_DELAY
        )

    # Deduplicate by application URL.

    unique = {}

    for job in jobs:

        unique[
            job["application_url"]
        ] = job

    return list(
        unique.values()
    )[:max_jobs]


# ============================================================
# Greenhouse
# ============================================================

def parse_greenhouse_job_url(
    url: str,
) -> tuple[str | None, str | None]:

    """
    Supports URLs such as:

        https://job-boards.greenhouse.io/company/jobs/123
        https://boards.greenhouse.io/company/jobs/123

    Returns:

        board_token, job_id
    """

    parsed = urlparse(url)

    host = parsed.netloc.lower()

    if (
        "greenhouse.io"
        not in host
    ):

        return None, None

    parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    if not parts:
        return None, None

    if (
        "jobs"
        not in parts
    ):

        return None, None

    jobs_index = parts.index(
        "jobs"
    )

    if jobs_index == 0:
        return None, None

    board_token = parts[
        jobs_index - 1
    ]

    if (
        jobs_index + 1
        >= len(parts)
    ):

        return None, None

    job_id = parts[
        jobs_index + 1
    ]

    if not job_id.isdigit():
        return None, None

    return (
        board_token,
        job_id,
    )


def collect_greenhouse(
    job: dict,
) -> dict | None:

    board_token, job_id = (
        parse_greenhouse_job_url(
            job["application_url"]
        )
    )

    if not board_token:
        return None

    api_url = (
        "https://boards-api.greenhouse.io/"
        f"v1/boards/{board_token}/"
        f"jobs/{job_id}"
    )

    try:

        response = session.get(
            api_url,
            params={
                "questions": "true",
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        payload = response.json()

    except Exception as exc:

        print(
            "[greenhouse] "
            f"{job['title']} failed: {exc}"
        )

        return None

    fields = []

    # --------------------------------------------------------
    # Standard/custom questions
    # --------------------------------------------------------

    question_groups = [
        (
            "questions",
            "custom",
        ),
        (
            "location_questions",
            "location",
        ),
        (
            "compliance",
            "compliance",
        ),
    ]

    for group_name, group_type in (
        question_groups
    ):

        questions = (
            payload.get(
                group_name,
                []
            )
            or []
        )

        for question in questions:

            if not isinstance(
                question,
                dict,
            ):
                continue

            label = normalize_text(
                question.get(
                    "label"
                )
                or question.get(
                    "name"
                )
                or question.get(
                    "question"
                )
            )

            if not label:
                continue

            options = []

            for option in (
                question.get(
                    "values",
                    []
                )
                or question.get(
                    "options",
                    []
                )
                or []
            ):

                if isinstance(
                    option,
                    dict,
                ):

                    option_text = (
                        option.get(
                            "label"
                        )
                        or option.get(
                            "name"
                        )
                        or option.get(
                            "text"
                        )
                    )

                else:

                    option_text = option

                option_text = normalize_text(
                    option_text
                )

                if option_text:

                    options.append(
                        option_text
                    )

            fields.append(
                {
                    "question": label,

                    "field_type": (
                        question.get(
                            "type"
                        )
                        or "unknown"
                    ),

                    "required": bool(
                        question.get(
                            "required",
                            False,
                        )
                    ),

                    "options": options,

                    "source_group": (
                        group_type
                    ),

                    "question_id": (
                        question.get(
                            "id"
                        )
                    ),
                }
            )

    # --------------------------------------------------------
    # Demographic questions
    # --------------------------------------------------------

    demographic = (
        payload.get(
            "demographic_questions"
        )
    )

    if isinstance(
        demographic,
        dict,
    ):

        for key, value in (
            demographic.items()
        ):

            if not isinstance(
                value,
                dict,
            ):
                continue

            label = normalize_text(
                value.get(
                    "label"
                )
                or value.get(
                    "question"
                )
                or key
            )

            if not label:
                continue

            fields.append(
                {
                    "question": label,
                    "field_type": (
                        value.get(
                            "type"
                        )
                        or "unknown"
                    ),
                    "required": bool(
                        value.get(
                            "required",
                            False,
                        )
                    ),
                    "options": [],
                    "source_group": (
                        "demographic"
                    ),
                    "question_id": (
                        value.get(
                            "id"
                        )
                    ),
                }
            )

    return {
        "source_url": job[
            "application_url"
        ],

        "job_url": job.get(
            "job_url"
        ),

        "company": job.get(
            "company"
        ),

        "job_title": job.get(
            "title"
        ),

        "ats": "greenhouse",

        "collection_method": (
            "greenhouse_job_board_api"
        ),

        "collected_at": now_iso(),

        "fields": fields,
    }


# ============================================================
# Ashby
# ============================================================

def parse_ashby_job(
    url: str,
) -> tuple[
    str | None,
    str | None,
]:

    parsed = urlparse(url)

    host = parsed.netloc.lower()

    if (
        "ashbyhq.com"
        not in host
    ):

        return None, None

    parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    if len(parts) < 2:
        return None, None

    board = parts[0]

    return (
        board,
        parts[-1],
    )


def collect_ashby(
    job: dict,
) -> dict:

    return {
        "source_url": job[
            "application_url"
        ],

        "job_url": job.get(
            "job_url"
        ),

        "company": job.get(
            "company"
        ),

        "job_title": job.get(
            "title"
        ),

        "ats": "ashby",

        "collection_method": (
            "browser_application_form"
        ),

        "collected_at": now_iso(),

        "fields": [],
    }


# ============================================================
# Lever
# ============================================================

def parse_lever_job(
    url: str,
) -> tuple[
    str | None,
    str | None,
]:

    parsed = urlparse(url)

    host = parsed.netloc.lower()

    if (
        "lever.co"
        not in host
    ):

        return None, None

    parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    if len(parts) < 2:
        return None, None

    site = parts[0]

    posting_id = parts[-1]

    return (
        site,
        posting_id,
    )


def collect_lever(
    job: dict,
) -> dict:

    return {
        "source_url": job[
            "application_url"
        ],

        "job_url": job.get(
            "job_url"
        ),

        "company": job.get(
            "company"
        ),

        "job_title": job.get(
            "title"
        ),

        "ats": "lever",

        "collection_method": (
            "browser_application_form"
        ),

        "collected_at": now_iso(),

        "fields": [],
    }


# ============================================================
# Browser form extraction
# ============================================================

def get_element_label(
    page,
    element,
) -> str:

    # --------------------------------------------------------
    # aria-label
    # --------------------------------------------------------

    try:

        value = (
            element.get_attribute(
                "aria-label"
            )
        )

        if value:

            return normalize_text(
                value
            )

    except Exception:
        pass

    # --------------------------------------------------------
    # associated label
    # --------------------------------------------------------

    try:

        element_id = (
            element.get_attribute(
                "id"
            )
        )

        if element_id:

            labels = page.locator(
                f"label[for='{element_id}']"
            )

            if labels.count():

                text = normalize_text(
                    labels.first.inner_text()
                )

                if text:

                    return text

    except Exception:
        pass

    # --------------------------------------------------------
    # ancestor label
    # --------------------------------------------------------

    try:

        label = element.locator(
            "xpath=ancestor::label[1]"
        )

        if label.count():

            text = normalize_text(
                label.inner_text()
            )

            if text:

                return text

    except Exception:
        pass

    # --------------------------------------------------------
    # preceding text / parent
    # --------------------------------------------------------

    try:

        parent = element.locator(
            "xpath=.."
        )

        if parent.count():

            text = normalize_text(
                parent.inner_text()
            )

            if text:

                # Avoid saving enormous parent
                # containers as questions.

                if len(text) <= 500:

                    return text

    except Exception:
        pass

    # --------------------------------------------------------
    # placeholder
    # --------------------------------------------------------

    try:

        value = (
            element.get_attribute(
                "placeholder"
            )
        )

        if value:

            return normalize_text(
                value
            )

    except Exception:
        pass

    # --------------------------------------------------------
    # name
    # --------------------------------------------------------

    try:

        value = (
            element.get_attribute(
                "name"
            )
        )

        if value:

            return normalize_text(
                value
            )

    except Exception:
        pass

    return ""


def extract_browser_form(
    page,
    job: dict,
) -> dict:

    fields = []

    locator = page.locator(
        "input, textarea, select"
    )

    try:

        count = locator.count()

    except Exception:

        count = 0

    for index in range(count):

        element = locator.nth(
            index
        )

        try:

            if not element.is_visible():

                continue

        except Exception:

            continue

        try:

            tag = element.evaluate(
                "el => el.tagName.toLowerCase()"
            )

        except Exception:

            continue

        try:

            field_type = (
                element.get_attribute(
                    "type"
                )
                or tag
            )

            name = (
                element.get_attribute(
                    "name"
                )
                or ""
            )

            element_id = (
                element.get_attribute(
                    "id"
                )
                or ""
            )

            required = (
                element.get_attribute(
                    "required"
                )
                is not None
            )

        except Exception:

            continue

        if field_type in {
            "hidden",
            "submit",
            "button",
            "reset",
        }:

            continue

        label = get_element_label(
            page,
            element,
        )

        if not label:

            continue

        options = []

        if tag == "select":

            try:

                option_locator = (
                    element.locator(
                        "option"
                    )
                )

                option_count = (
                    option_locator.count()
                )

                for option_index in range(
                    option_count
                ):

                    option = (
                        option_locator.nth(
                            option_index
                        )
                    )

                    text = normalize_text(
                        option.inner_text()
                    )

                    if text:

                        options.append(
                            text
                        )

            except Exception:
                pass

        fields.append(
            {
                "question": label,

                "field_type": (
                    field_type
                ),

                "required": required,

                "options": options,

                "name": name,

                "id": element_id,
            }
        )

    return {
        "source_url": job[
            "application_url"
        ],

        "job_url": job.get(
            "job_url"
        ),

        "company": job.get(
            "company"
        ),

        "job_title": job.get(
            "title"
        ),

        "ats": detect_ats(
            job[
                "application_url"
            ]
        ),

        "collection_method": (
            "playwright"
        ),

        "collected_at": now_iso(),

        "fields": fields,
    }


# ============================================================
# Browser navigation
# ============================================================

def browser_collect(
    browser,
    job: dict,
) -> dict | None:

    url = job[
        "application_url"
    ]

    print(
        "[browser] "
        f"{job.get('title', '')} | "
        f"{job.get('company', '')}"
    )

    print(
        f"[browser] {url}"
    )

    page = browser.new_page()

    try:

        page.goto(
            url,
            wait_until=(
                "domcontentloaded"
            ),
            timeout=30_000,
        )

        try:

            page.wait_for_load_state(
                "networkidle",
                timeout=8_000,
            )

        except PlaywrightTimeoutError:

            pass

        time.sleep(
            BROWSER_DELAY
        )

        final_url = (
            page.url
        )

        # Important:
        #
        # If the URL redirected somewhere
        # unrelated, don't inspect it.

        if not is_allowed_application_url(
            final_url
        ):

            print(
                "[browser] "
                "Rejected redirect:"
                f" {final_url}"
            )

            return None

        form = extract_browser_form(
            page,
            job,
        )

        form[
            "final_url"
        ] = canonical_url(
            final_url
        )

        return form

    except Exception as exc:

        print(
            "[browser] "
            f"ERROR {type(exc).__name__}: "
            f"{exc}"
        )

        return None

    finally:

        try:

            page.close()

        except Exception:

            pass


# ============================================================
# Question aggregation
# ============================================================

def merge_question(
    data: dict,
    form: dict,
) -> None:

    for field in form.get(
        "fields",
        [],
    ):

        question = normalize_text(
            field.get(
                "question"
            )
        )

        if not question:
            continue

        key = question_key(
            question
        )

        if not key:
            continue

        questions = data[
            "questions"
        ]

        if key not in questions:

            questions[key] = {
                "canonical_question": (
                    question
                ),

                "occurrences": 0,

                "required_count": 0,

                "optional_count": 0,

                "field_types": {},

                "options": [],

                "sources": [],

                "examples": [],
            }

        item = questions[
            key
        ]

        item[
            "occurrences"
        ] += 1

        if field.get(
            "required",
            False,
        ):

            item[
                "required_count"
            ] += 1

        else:

            item[
                "optional_count"
            ] += 1

        field_type = (
            field.get(
                "field_type"
            )
            or "unknown"
        )

        item[
            "field_types"
        ][field_type] = (
            item[
                "field_types"
            ].get(
                field_type,
                0,
            )
            + 1
        )

        for option in field.get(
            "options",
            [],
        ):

            option = normalize_text(
                option
            )

            if (
                option
                and option
                not in item[
                    "options"
                ]
            ):

                item[
                    "options"
                ].append(
                    option
                )

        source_url = (
            form.get(
                "source_url"
            )
        )

        if (
            source_url
            and source_url
            not in item[
                "sources"
            ]
        ):

            item[
                "sources"
            ].append(
                source_url
            )

        if len(
            item[
                "examples"
            ]
        ) < 10:

            example = {
                "company": (
                    form.get(
                        "company"
                    )
                ),

                "job_title": (
                    form.get(
                        "job_title"
                    )
                ),

                "ats": (
                    form.get(
                        "ats"
                    )
                ),

                "source_url": (
                    source_url
                ),
            }

            if example not in item[
                "examples"
            ]:

                item[
                    "examples"
                ].append(
                    example
                )


# ============================================================
# Process one job
# ============================================================

def process_job(
    browser,
    data: dict,
    job: dict,
) -> bool:

    url = canonical_url(
        job[
            "application_url"
        ]
    )

    already_seen = {
        canonical_url(
            form.get(
                "source_url",
                "",
            )
        )
        for form in data.get(
            "forms",
            [],
        )
        if form.get(
            "source_url"
        )
    }

    if url in already_seen:

        print(
            "[skip] Already collected:"
            f" {url}"
        )

        return False

    ats = detect_ats(
        url
    )

    job[
        "ats"
    ] = ats

    print()
    print(
        "-" * 72
    )

    print(
        "[job]"
        f" {job.get('title', '')}"
    )

    print(
        "[company]"
        f" {job.get('company', '')}"
    )

    print(
        "[ats]"
        f" {ats or 'unknown'}"
    )

    print(
        "[url]"
        f" {url}"
    )

    form = None

    # --------------------------------------------------------
    # Greenhouse: direct API extraction
    # --------------------------------------------------------

    if ats == "greenhouse":

        form = collect_greenhouse(
            job
        )

    # --------------------------------------------------------
    # Ashby
    # --------------------------------------------------------

    elif ats == "ashby":

        form = collect_ashby(
            job
        )

        # Ashby exposes application URL,
        # but we inspect the actual application
        # page for fields.

        form = browser_collect(
            browser,
            job,
        )

    # --------------------------------------------------------
    # Lever
    # --------------------------------------------------------

    elif ats == "lever":

        form = collect_lever(
            job
        )

        form = browser_collect(
            browser,
            job,
        )

    # --------------------------------------------------------
    # Other recognized ATS
    # --------------------------------------------------------

    elif ats in {
        "workday",
        "smartrecruiters",
        "recruitee",
        "breezy",
        "bamboohr",
        "personio",
    }:

        form = browser_collect(
            browser,
            job,
        )

    # --------------------------------------------------------
    # Unknown career page
    # --------------------------------------------------------

    else:

        # We still allow browser inspection only
        # when the URL itself looks like an actual
        # career/application page.

        if not is_allowed_application_url(
            url
        ):

            print(
                "[skip] URL does not look "
                "like a legitimate career/"
                "application page."
            )

            return False

        form = browser_collect(
            browser,
            job,
        )

    if not form:

        print(
            "[job] No form collected."
        )

        return False

    fields = form.get(
        "fields",
        [],
    )

    # Don't store pages which merely happened
    # to contain unrelated input elements.

    if not fields:

        print(
            "[job] No application fields "
            "detected."
        )

        return False

    data[
        "jobs"
    ].append(
        job
    )

    data[
        "forms"
    ].append(
        form
    )

    for field in fields:

        merge_question(
            data,
            {
                **form,
                "fields": [
                    field
                ],
            },
        )

    print(
        "[job] Collected fields:"
        f" {len(fields)}"
    )

    save_data(
        data
    )

    return True


# ============================================================
# Main
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Automatically discover public "
            "job applications and collect "
            "application-form questions."
        )
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help=(
            "Maximum number of application "
            "forms to collect."
        ),
    )

    parser.add_argument(
        "--headed",
        action="store_true",
        help=(
            "Show the browser during "
            "collection."
        ),
    )

    parser.add_argument(
        "--no-himalayas",
        action="store_true",
        help=(
            "Disable Himalayas discovery."
        ),
    )

    args = parser.parse_args()

    data = load_data()

    print()
    print(
        "=" * 72
    )
    print(
        "AUTOMATIC CAREER FORM COLLECTOR"
    )
    print(
        "=" * 72
    )

    print(
        f"Target forms: "
        f"{args.limit}"
    )

    print(
        f"Existing forms: "
        f"{len(data.get('forms', []))}"
    )

    print(
        f"Output: "
        f"{OUTPUT_FILE}"
    )

    print(
        "Submission: DISABLED"
    )

    print(
        "=" * 72
    )

    # --------------------------------------------------------
    # Discover jobs
    # --------------------------------------------------------

    jobs = []

    if not args.no_himalayas:

        jobs.extend(
            discover_himalayas_jobs(
                max_jobs=max(
                    args.limit * 3,
                    100,
                )
            )
        )

    # Deduplicate.

    unique_jobs = {}

    for job in jobs:

        url = canonical_url(
            job.get(
                "application_url",
                ""
            )
        )

        if not url:
            continue

        if not is_allowed_application_url(
            url
        ):
            continue

        unique_jobs[
            url
        ] = job

    jobs = list(
        unique_jobs.values()
    )

    print()
    print(
        "[discovery] Unique valid "
        f"application URLs: {len(jobs)}"
    )

    if not jobs:

        print(
            "[discovery] No usable "
            "application URLs found."
        )

        return 1

    # --------------------------------------------------------
    # Browser
    # --------------------------------------------------------

    processed = 0

    collected = 0

    try:

        with sync_playwright() as playwright:

            browser = (
                playwright.chromium.launch(
                    headless=(
                        not args.headed
                    )
                )
            )

            try:

                for job in jobs:

                    if (
                        collected
                        >= args.limit
                    ):

                        break

                    try:

                        success = process_job(
                            browser,
                            data,
                            job,
                        )

                        processed += 1

                        if success:

                            collected += 1

                        print()
                        print(
                            "[progress]"
                            f" processed={processed}"
                            f" collected={collected}"
                            f" target={args.limit}"
                        )

                    except KeyboardInterrupt:

                        print(
                            "[main] Interrupted."
                        )

                        raise

                    except Exception as exc:

                        print(
                            "[main] Job failed:"
                            f" {type(exc).__name__}: "
                            f"{exc}"
                        )

                    time.sleep(
                        REQUEST_DELAY
                    )

            finally:

                try:

                    browser.close()

                except Exception:

                    pass

    except KeyboardInterrupt:

        print(
            "[main] Collection interrupted. "
            "Progress has been saved."
        )

        # --------------------------------------------------------
        # Final statistics
        # --------------------------------------------------------

        save_data(data)

        question_occurrences = sum(
            item.get("occurrences", 0)
            for item in data.get(
                "questions",
                {},
            ).values()
        )

        print()
        print("=" * 72)
        print("COLLECTION FINISHED")
        print("=" * 72)

        print(
            f"Jobs discovered: "
            f"{len(data.get('jobs', []))}"
        )

        print(
            f"Forms collected: "
            f"{len(data.get('forms', []))}"
        )

        print(
            f"Unique questions: "
            f"{len(data.get('questions', {}))}"
        )

        print(
            f"Question occurrences: "
            f"{question_occurrences}"
        )

        print()
        print(
            f"Output: {OUTPUT_FILE}"
        )

        print("=" * 72)

        return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )