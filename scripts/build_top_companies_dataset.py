from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import requests


# ============================================================
# Configuration
# ============================================================

SEED_PATH = Path("config/top_companies_seed.json")

RAW_OUTPUT = Path(
    "data/career_sources/raw/top_companies.json"
)

CLEAN_OUTPUT = Path(
    "data/career_sources/cleaned/"
    "top_companies.json"
)

CAREER_PAGES_TXT = Path("config/career_pages.txt")

REPORT_OUTPUT = Path(
    "data/career_sources/cleaned/"
    "top_companies_report.json"
)

REQUEST_TIMEOUT = 15

MAX_WORKERS = 12

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)


# ============================================================
# ATS verification endpoints
# ============================================================

def check_greenhouse(token: str) -> bool:

    url = (
        "https://boards-api.greenhouse.io/v1/"
        f"boards/{token}/jobs"
    )

    try:

        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

        if response.status_code != 200:
            return False

        data = response.json()

        return isinstance(data, dict) and "jobs" in data

    except Exception:
        return False


def check_lever(token: str) -> bool:

    url = (
        "https://api.lever.co/v0/postings/"
        f"{token}?mode=json"
    )

    try:

        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

        if response.status_code != 200:
            return False

        return isinstance(response.json(), list)

    except Exception:
        return False


def check_ashby(token: str) -> bool:

    url = (
        "https://api.ashbyhq.com/posting-api/"
        f"job-board/{token}"
        "?includeCompensation=false"
    )

    try:

        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

        if response.status_code != 200:
            return False

        data = response.json()

        return isinstance(data, dict) and "jobs" in data

    except Exception:
        return False


def check_workable(token: str) -> bool:

    url = (
        "https://apply.workable.com/api/v1/widget/"
        f"accounts/{token}?details=true"
    )

    try:

        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

        if response.status_code != 200:
            return False

        return bool(response.json())

    except Exception:
        return False


ATS_CHECKERS = {
    "greenhouse": check_greenhouse,
    "lever": check_lever,
    "ashby": check_ashby,
    "workable": check_workable,
}

ATS_BOARD_URLS = {
    "greenhouse": (
        "https://boards.greenhouse.io/{token}"
    ),
    "lever": "https://jobs.lever.co/{token}",
    "ashby": (
        "https://jobs.ashbyhq.com/{token}"
    ),
    "workable": (
        "https://apply.workable.com/{token}"
    ),
}


# ============================================================
# Data model
# ============================================================

@dataclass
class VerifiedBoard:

    provider: str
    token: str
    board_url: str
    job_count: int = 0


@dataclass
class CompanyResult:

    name: str
    website: str
    careers_url: str
    regions: list[str] = field(
        default_factory=list
    )
    remote: bool = False
    boards: list[VerifiedBoard] = field(
        default_factory=list
    )
    extra_board_urls: list[str] = field(
        default_factory=list
    )
    careers_reachable: bool | None = None
    errors: list[str] = field(
        default_factory=list
    )


# ============================================================
# Verification
# ============================================================

def verify_board(
    provider: str,
    token: str,
) -> VerifiedBoard | None:

    checker = ATS_CHECKERS.get(provider)

    if checker is None:
        return None

    if not checker(token):
        return None

    job_count = 0

    try:

        if provider == "greenhouse":

            response = requests.get(
                "https://boards-api.greenhouse.io"
                "/v1/boards/"
                f"{token}/jobs",
                timeout=REQUEST_TIMEOUT,
            )

            job_count = len(
                response.json().get("jobs", [])
            )

        elif provider == "lever":

            response = requests.get(
                "https://api.lever.co/v0/postings/"
                f"{token}?mode=json",
                timeout=REQUEST_TIMEOUT,
            )

            job_count = len(response.json())

        elif provider == "ashby":

            response = requests.get(
                "https://api.ashbyhq.com"
                "/posting-api/job-board/"
                f"{token}"
                "?includeCompensation=false",
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": USER_AGENT},
            )

            job_count = len(
                response.json().get("jobs", [])
            )

        elif provider == "workable":

            response = requests.get(
                "https://apply.workable.com/api/v1"
                "/widget/accounts/"
                f"{token}?details=true",
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": USER_AGENT},
            )

            job_count = len(
                response.json().get("jobs", [])
            )

    except Exception:
        pass

    return VerifiedBoard(
        provider=provider,
        token=token,
        board_url=(
            ATS_BOARD_URLS[provider].format(
                token=token
            )
        ),
        job_count=job_count,
    )


def check_careers_url(url: str) -> bool | None:

    try:

        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html",
            },
        )

        return response.status_code < 500

    except Exception:
        return None


def process_company(
    raw: dict,
) -> CompanyResult:

    result = CompanyResult(
        name=str(raw.get("name", "")).strip(),
        website=str(raw.get("website", "")).strip(),
        careers_url=str(
            raw.get("careers_url", "")
        ).strip(),
        regions=list(raw.get("regions", [])),
        remote=bool(raw.get("remote", False)),
        extra_board_urls=list(
            raw.get("extra_board_urls", [])
        ),
    )

    if not result.name:
        result.errors.append("missing name")
        return result

    # ----------------------------------------------------
    # Verify candidate ATS boards (parallel per company)
    # ----------------------------------------------------

    candidates = raw.get("ats_candidates", [])

    with ThreadPoolExecutor(
        max_workers=max(1, len(candidates) or 1)
    ) as pool:

        futures = [
            pool.submit(
                verify_board,
                candidate.get("provider", ""),
                str(candidate.get("token", "")).strip(),
            )
            for candidate in candidates
            if candidate.get("provider") in ATS_CHECKERS
            and str(candidate.get("token", "")).strip()
        ]

        for future in futures:

            board = future.result()

            if board is not None:
                result.boards.append(board)
            else:
                result.errors.append(
                    "board verification failed"
                )

    # Deduplicate by provider+url, keep highest job count.
    unique: dict[str, VerifiedBoard] = {}

    for board in result.boards:

        key = f"{board.provider}:{board.board_url.lower()}"

        existing = unique.get(key)

        if (
            existing is None
            or board.job_count > existing.job_count
        ):
            unique[key] = board

    result.boards = sorted(
        unique.values(),
        key=lambda b: -b.job_count,
    )

    # ----------------------------------------------------
    # Careers page reachability
    # ----------------------------------------------------

    if result.careers_url:
        result.careers_reachable = (
            check_careers_url(result.careers_url)
        )

    return result


# ============================================================
# Output
# ============================================================

def write_json(
    path: Path,
    data,
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def to_raw_record(result: CompanyResult) -> dict:

    return {
        "name": result.name,
        "website": result.website,
        "careers_url": result.careers_url,
        "regions": result.regions,
        "remote": result.remote,
        "careers_reachable": (
            result.careers_reachable
        ),
        "ats_links": [
            board.board_url
            for board in result.boards
        ],
        "list_urls": (
            [result.careers_url]
            if result.careers_url
            else []
        )
        + result.extra_board_urls,
        "boards": [
            {
                "provider": board.provider,
                "token": board.token,
                "url": board.board_url,
                "job_count": board.job_count,
            }
            for board in result.boards
        ],
        "errors": result.errors,
    }


def to_clean_record(result: CompanyResult) -> dict | None:

    if not result.boards and not result.careers_url:
        return None

    return {
        "name": result.name,
        "website": result.website,
        "industry_category": "software",
        "type": "product_company",
        "countries": [
            region.capitalize()
            for region in result.regions
        ],
        "ats_links": [
            board.board_url
            for board in result.boards
        ],
        "list_urls": (
            [result.careers_url]
            if result.careers_url
            else []
        )
        + result.extra_board_urls,
        "remote_friendly": result.remote,
        "verified_boards": [
            {
                "provider": board.provider,
                "token": board.token,
                "url": board.board_url,
                "job_count": board.job_count,
            }
            for board in result.boards
        ],
    }


def write_career_pages_txt(
    results: list[CompanyResult],
) -> None:

    lines = [
        "# Top software companies - verified career sources",
        "# One URL per line. ATS board URLs are consumed by",
        "# core/career_pages.py (CareerPageAgent) which supports",
        "# greenhouse, lever, ashby and workday platforms.",
        "",
    ]

    with_boards = [
        result
        for result in results
        if result.boards
    ]

    without_boards = [
        result
        for result in results
        if not result.boards
    ]

    lines.append("# --- Verified ATS boards ---")
    lines.append("")

    for result in sorted(
        with_boards,
        key=lambda r: r.name.lower(),
    ):

        for board in result.boards:
            lines.append(
                f"# {result.name} "
                f"({board.provider})\n"
                f"{board.board_url}"
            )

    lines.append("")
    lines.append(
        "# --- Career pages without public ATS ---"
    )
    lines.append("")

    for result in sorted(
        without_boards,
        key=lambda r: r.name.lower(),
    ):

        urls = list(result.extra_board_urls)

        if result.careers_url:
            urls.append(result.careers_url)

        if not urls:
            continue

        lines.append(f"# {result.name}")

        lines.extend(urls)

    CAREER_PAGES_TXT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    CAREER_PAGES_TXT.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


# ============================================================
# Main
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Verify top-company career pages and "
            "ATS boards against public APIs."
        )
    )

    parser.add_argument(
        "--seed",
        type=Path,
        default=SEED_PATH,
    )

    args = parser.parse_args()

    seed = json.loads(
        args.seed.read_text(encoding="utf-8")
    )

    companies = seed["companies"]

    print()
    print("=" * 72)
    print("TOP COMPANIES DATASET BUILDER")
    print("=" * 72)
    print(f"Seed companies: {len(companies)}")
    print()

    results: list[CompanyResult] = []

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as pool:

        for index, company_result in enumerate(
            pool.map(process_company, companies),
            start=1,
        ):

            results.append(company_result)

            status = (
                f"{len(company_result.boards)} board(s)"
                if company_result.boards
                else "no verified board"
            )

            print(
                f"[{index:>3}/{len(companies)}] "
                f"{company_result.name:<32} {status}"
            )

    # ----------------------------------------------------
    # Write outputs
    # ----------------------------------------------------

    raw_records = [
        to_raw_record(result) for result in results
    ]

    clean_records = [
        record
        for record in (
            to_clean_record(result)
            for result in results
        )
        if record is not None
    ]

    write_json(RAW_OUTPUT, raw_records)
    write_json(CLEAN_OUTPUT, clean_records)
    write_career_pages_txt(results)

    verified_count = sum(
        1 for r in results if r.boards
    )

    total_jobs = sum(
        board.job_count
        for result in results
        for board in result.boards
    )

    report = {
        "input_companies": len(companies),
        "companies_with_verified_ats": verified_count,
        "companies_careers_only": (
            len(results) - verified_count
        ),
        "total_open_jobs_on_boards": total_jobs,
        "outputs": {
            "raw": str(RAW_OUTPUT),
            "cleaned": str(CLEAN_OUTPUT),
            "career_pages_txt": str(CAREER_PAGES_TXT),
        },
    }

    write_json(REPORT_OUTPUT, report)

    print()
    print("=" * 72)
    print("DONE")
    print("=" * 72)
    print(f"Companies processed:      {len(results)}")
    print(f"With verified ATS boards: {verified_count}")
    print(f"Open jobs on boards:      {total_jobs}")
    print(f"Cleaned dataset:          {CLEAN_OUTPUT}")
    print(f"Career pages list:        {CAREER_PAGES_TXT}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
