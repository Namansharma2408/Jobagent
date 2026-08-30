from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlparse

import requests

from apps.jobboards.remote_filter import is_remote_job, remote_only_enabled
from apps.jobboards.search import JobCard


# ============================================================
# Constants
# ============================================================

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)

REQUEST_TIMEOUT = 20

REQUEST_DELAY = 0.5

DEFAULT_DATASET = Path(
    "data/career_sources/cleaned/"
    "top_companies.json"
)

DEFAULT_CONFIG = Path(
    "config/ats_config.json"
)


# ============================================================
# Board API clients
# ============================================================

def fetch_greenhouse_jobs(
    token: str,
) -> list[dict[str, Any]]:

    url = (
        "https://boards-api.greenhouse.io/v1/"
        f"boards/{token}/jobs?content=false"
    )

    response = requests.get(
        url,
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
    )

    response.raise_for_status()

    jobs = response.json().get("jobs", [])

    return [
        {
            "id": str(job.get("id", "")),
            "title": job.get("title", ""),
            "location": (
                job.get("location", {}) or {}
            ).get("name", ""),
            "url": (
                "https://job-boards.greenhouse.io/"
                f"{token}/jobs/{job.get('id', '')}"
            ),
            "updated_at": job.get(
                "updated_at", ""
            ),
        }
        for job in jobs
    ]


def fetch_lever_jobs(
    token: str,
) -> list[dict[str, Any]]:

    url = (
        "https://api.lever.co/v0/postings/"
        f"{token}?mode=json"
    )

    response = requests.get(
        url,
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
    )

    response.raise_for_status()

    return [
        {
            "id": job.get("id", ""),
            "title": job.get("text", ""),
            "location": ", ".join(
                job.get("categories", {})
                .get("location", "")
                .split(";")
            ),
            "url": job.get("hostedUrl", ""),
            "updated_at": "",
        }
        for job in response.json()
    ]


def fetch_ashby_jobs(
    token: str,
) -> list[dict[str, Any]]:

    url = (
        "https://api.ashbyhq.com/posting-api/"
        f"job-board/{token}"
        "?includeCompensation=false"
    )

    response = requests.get(
        url,
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
    )

    response.raise_for_status()

    return [
        {
            "id": job.get("id", ""),
            "title": job.get("title", ""),
            "location": job.get("location", ""),
            "url": job.get("jobUrl", ""),
            "updated_at": job.get(
                "publishedAt", ""
            ),
        }
        for job in response.json().get("jobs", [])
        if job.get("isListed", True)
    ]


def fetch_workable_jobs(
    token: str,
) -> list[dict[str, Any]]:

    url = (
        "https://apply.workable.com/api/v1/widget/"
        f"accounts/{token}?details=true"
    )

    response = requests.get(
        url,
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
    )

    response.raise_for_status()

    return [
        {
            "id": str(job.get("shortcode", "")),
            "title": job.get("title", ""),
            "location": (
                job.get("location", {}) or {}
            ).get("city", ""),
            "url": job.get("url", ""),
            "updated_at": "",
        }
        for job in response.json().get("jobs", [])
    ]


FETCHERS = {
    "greenhouse": fetch_greenhouse_jobs,
    "lever": fetch_lever_jobs,
    "ashby": fetch_ashby_jobs,
    "workable": fetch_workable_jobs,
}


# ============================================================
# Filtering
# ============================================================

@dataclass
class ATSFilter:

    include_keywords: list[str] = field(
        default_factory=list
    )
    exclude_keywords: list[str] = field(
        default_factory=list
    )
    allowed_locations: list[str] = field(
        default_factory=list
    )
    allow_global_remote: bool = True


def _contains_keyword(
    text: str,
    keywords: list[str],
) -> bool:

    lowered = text.lower()

    return any(
        re.search(
            r"(?<![a-z])"
            + re.escape(keyword.lower())
            + r"(?![a-z])",
            lowered,
        )
        for keyword in keywords
    )


def title_matches_software_role(
    title: str,
    ats_filter: ATSFilter,
) -> bool:

    if not title:
        return False

    if _contains_keyword(
        title,
        ats_filter.exclude_keywords,
    ):
        return False

    return _contains_keyword(
        title,
        ats_filter.include_keywords,
    )


def location_matches(
    location: str,
    ats_filter: ATSFilter,
) -> bool:

    lowered = (location or "").lower()

    # Remote-only mode: only jobs that are explicitly
    # remote are allowed through. Onsite/hybrid signals
    # always reject.
    if remote_only_enabled():
        return is_remote_job(
            title="",
            location=location,
        )

    if not lowered:
        # Boards without location data: keep the job
        # and let the agent decide on the page.
        return True

    if "remote" in lowered:
        return ats_filter.allow_global_remote or any(
            place in lowered
            for place in ("india",)
        )

    return _contains_keyword(
        lowered,
        ats_filter.allowed_locations,
    )


# ============================================================
# Dataset loading
# ============================================================

def load_verified_boards(
    dataset_path: Path,
    enabled_providers: list[str],
    min_board_jobs: int,
) -> list[dict[str, Any]]:

    data = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    boards: list[dict[str, Any]] = []

    for company in data:

        for board in company.get(
            "verified_boards",
            [],
        ):

            if (
                board["provider"]
                not in enabled_providers
            ):
                continue

            if (
                board.get("job_count", 0)
                < min_board_jobs
            ):
                continue

            boards.append(
                {
                    "company": company["name"],
                    "provider": board["provider"],
                    "token": board["token"],
                    "job_count": board.get(
                        "job_count", 0
                    ),
                }
            )

    boards.sort(key=lambda b: -b["job_count"])

    return boards


# ============================================================
# Streaming
# ============================================================

def stream_ats_jobs(
    config_path: Path = DEFAULT_CONFIG,
    dataset_path: Path | None = None,
) -> Iterator[JobCard]:

    config = json.loads(
        config_path.read_text(encoding="utf-8")
    )

    resolved_dataset = (
        dataset_path
        or Path(config.get("dataset_path", DEFAULT_DATASET))
    )

    ats_filter = ATSFilter(
        include_keywords=config.get(
            "title_include_keywords",
            [],
        ),
        exclude_keywords=config.get(
            "title_exclude_keywords",
            [],
        ),
        allowed_locations=[
            location.lower()
            for location in config.get(
                "location_filter", {}
            ).get("allowed", [])
        ],
        allow_global_remote=config.get(
            "location_filter", {}
        ).get("allow_global_remote", True),
    )

    boards = load_verified_boards(
        dataset_path=resolved_dataset,
        enabled_providers=config.get(
            "enabled_providers",
            list(FETCHERS),
        ),
        min_board_jobs=config.get(
            "min_board_jobs",
            5,
        ),
    )

    max_per_board = config.get(
        "max_jobs_per_board",
        40,
    )

    print(
        f"[ats] Streaming from "
        f"{len(boards)} verified board(s)"
    )

    for board in boards:

        provider = board["provider"]
        token = board["token"]

        fetcher = FETCHERS.get(provider)

        if fetcher is None:
            continue

        try:

            jobs = fetcher(token)

        except Exception as exc:

            print(
                f"[ats] {board['company']} "
                f"({provider}:{token}) failed: "
                f"{type(exc).__name__}: {exc}"
            )

            continue

        matched = 0

        for job in jobs:

            if matched >= max_per_board:
                break

            title = (job.get("title") or "").strip()
            location = (
                job.get("location") or ""
            ).strip()
            url = (job.get("url") or "").strip()

            if not title or not url:
                continue

            if not title_matches_software_role(
                title,
                ats_filter,
            ):
                continue

            if not location_matches(
                location,
                ats_filter,
            ):
                continue

            matched += 1

            yield JobCard(
                job_id=(
                    f"{provider}-{token}-"
                    f"{job.get('id', '')}"
                ),
                title=title,
                company=board["company"],
                url=url,
                salary_text="",
                parsed_salary=None,
                search_keyword=(
                    f"{provider}:{token}"
                ),
                location=location,
            )

        time.sleep(REQUEST_DELAY)


if __name__ == "__main__":

    for card in stream_ats_jobs():
        print(
            f"{card.company:<24} "
            f"{card.title[:60]:<62} "
            f"{card.url}"
        )
