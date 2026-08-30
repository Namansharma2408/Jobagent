from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests


DEFAULT_INPUT = Path(
    "data/career_sources/cleaned/companies.json"
)

DEFAULT_OUTPUT = Path(
    "data/career_sources/greenhouse_questions.json"
)

DEFAULT_RAW_DIR = Path(
    "data/career_sources/greenhouse_raw"
)

API_BASE = "https://boards-api.greenhouse.io/v1/boards"

HEADERS = {
    "User-Agent": (
        "JobAgent/1.0 "
        "(Greenhouse public job-board collector)"
    ),
    "Accept": "application/json",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_url(url: str) -> str:
    return url.strip().rstrip("/")


def extract_board_token(url: str) -> str | None:
    """
    Extract the Greenhouse board token from URLs such as:

        https://boards.greenhouse.io/bungie
        https://job-boards.greenhouse.io/bungie
        https://boards.greenhouse.io/bungie/jobs/123
    """

    if not url:
        return None

    url = normalize_url(url)

    try:
        parsed = urlparse(url)
    except Exception:
        return None

    hostname = parsed.hostname

    if not hostname:
        return None

    hostname = hostname.lower()

    if hostname not in {
        "boards.greenhouse.io",
        "job-boards.greenhouse.io",
    }:
        return None

    parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    if not parts:
        return None

    token = parts[0].strip()

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        token,
    ):
        return None

    return token


def greenhouse_urls(company: dict[str, Any]) -> list[str]:
    """
    Collect possible Greenhouse URLs from the normalized
    company record.
    """

    urls: list[str] = []

    for field in (
        "ats_links",
        "list_urls",
    ):
        value = company.get(field)

        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    urls.append(item)

    ats = company.get("ats")

    if isinstance(ats, list):
        for item in ats:
            if not isinstance(item, dict):
                continue

            if (
                str(item.get("provider", ""))
                .strip()
                .lower()
                == "greenhouse"
            ):
                url = item.get("url")

                if isinstance(url, str):
                    urls.append(url)

    return urls


def find_board_token(
    company: dict[str, Any],
) -> str | None:

    seen: set[str] = set()

    for url in greenhouse_urls(company):

        url = normalize_url(url)

        if url in seen:
            continue

        seen.add(url)

        token = extract_board_token(url)

        if token:
            return token

    return None


def get_json(
    session: requests.Session,
    url: str,
    *,
    timeout: int = 20,
    retries: int = 3,
) -> Any:

    last_error: Exception | None = None

    for attempt in range(1, retries + 1):

        try:

            response = session.get(
                url,
                headers=HEADERS,
                timeout=timeout,
            )

            if response.status_code == 429:

                retry_after = (
                    response.headers.get(
                        "Retry-After"
                    )
                )

                try:
                    delay = float(
                        retry_after
                    )
                except (
                    TypeError,
                    ValueError,
                ):
                    delay = min(
                        2 ** attempt,
                        30,
                    )

                print(
                    f"[rate-limit] {url} "
                    f"waiting {delay:.1f}s"
                )

                time.sleep(delay)
                continue

            response.raise_for_status()

            return response.json()

        except Exception as exc:

            last_error = exc

            if attempt >= retries:
                break

            delay = min(
                2 ** attempt,
                15,
            )

            print(
                f"[retry] {attempt}/{retries} "
                f"{type(exc).__name__}: {exc}"
            )

            time.sleep(delay)

    raise RuntimeError(
        f"Request failed: {url}"
    ) from last_error


def get_board(
    session: requests.Session,
    token: str,
) -> dict[str, Any]:

    url = (
        f"{API_BASE}/{token}"
    )

    return get_json(
        session,
        url,
    )


def get_jobs(
    session: requests.Session,
    token: str,
) -> list[dict[str, Any]]:

    url = (
        f"{API_BASE}/{token}/jobs"
    )

    data = get_json(
        session,
        url,
    )

    jobs = data.get("jobs", [])

    if not isinstance(jobs, list):
        return []

    return [
        job
        for job in jobs
        if isinstance(job, dict)
    ]


def get_job_questions(
    session: requests.Session,
    token: str,
    job_id: int | str,
) -> dict[str, Any]:

    url = (
        f"{API_BASE}/{token}/jobs/"
        f"{job_id}?questions=true"
    )

    data = get_json(
        session,
        url,
    )

    if not isinstance(data, dict):
        raise ValueError(
            "Greenhouse returned "
            "non-object job response"
        )

    return data


def extract_questions(
    job: dict[str, Any],
) -> list[dict[str, Any]]:

    questions = job.get(
        "questions",
        [],
    )

    if not isinstance(
        questions,
        list,
    ):
        return []

    result: list[dict[str, Any]] = []

    for question in questions:

        if not isinstance(
            question,
            dict,
        ):
            continue

        fields = question.get(
            "fields",
            [],
        )

        normalized_fields = []

        if isinstance(
            fields,
            list,
        ):

            for field in fields:

                if not isinstance(
                    field,
                    dict,
                ):
                    continue

                normalized_fields.append(
                    {
                        "name": field.get(
                            "name"
                        ),
                        "type": field.get(
                            "type"
                        ),
                        "values": field.get(
                            "values",
                            [],
                        ),
                    }
                )

        result.append(
            {
                "required": bool(
                    question.get(
                        "required",
                        False,
                    )
                ),
                "label": question.get(
                    "label"
                ),
                "fields": (
                    normalized_fields
                ),
            }
        )

    return result


def normalize_job(
    company: dict[str, Any],
    token: str,
    job: dict[str, Any],
    detailed_job: dict[str, Any],
) -> dict[str, Any]:

    return {
        "company": company.get(
            "name"
        ),
        "website": company.get(
            "website"
        ),
        "ats": "greenhouse",
        "board_token": token,

        "job": {
            "id": job.get("id"),
            "title": job.get("title"),
            "location": (
                job.get("location")
                or {}
            ),
            "absolute_url": job.get(
                "absolute_url"
            ),
            "updated_at": job.get(
                "updated_at"
            ),
        },

        "questions": extract_questions(
            detailed_job
        ),

        "question_count": len(
            extract_questions(
                detailed_job
            )
        ),

        "collected_at": now_iso(),
    }


def load_companies(
    path: Path,
) -> list[dict[str, Any]]:

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        data = json.load(file)

    if isinstance(
        data,
        list,
    ):
        companies = data

    elif isinstance(
        data,
        dict,
    ):
        companies = data.get(
            "companies",
            [],
        )

    else:
        raise ValueError(
            "Expected JSON array "
            "or object containing "
            "'companies'."
        )

    return [
        company
        for company in companies
        if isinstance(
            company,
            dict,
        )
    ]


def load_existing(
    path: Path,
) -> list[dict[str, Any]]:

    if not path.exists():
        return []

    try:

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:

            data = json.load(file)

        if isinstance(
            data,
            list,
        ):
            return data

        if isinstance(
            data,
            dict,
        ):
            return data.get(
                "jobs",
                [],
            )

    except Exception as exc:

        print(
            f"[warning] Could not load "
            f"existing output: {exc}"
        )

    return []


def save_results(
    path: Path,
    results: list[dict[str, Any]],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temp_path = path.with_suffix(
        ".tmp"
    )

    with temp_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False,
        )

    temp_path.replace(path)


def save_raw(
    raw_dir: Path,
    company: str,
    job_id: int | str,
    data: dict[str, Any],
) -> None:

    raw_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    safe_company = re.sub(
        r"[^A-Za-z0-9_.-]+",
        "_",
        company or "unknown",
    )

    path = (
        raw_dir
        / f"{safe_company}_{job_id}.json"
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Collect Greenhouse job "
            "application questions."
        )
    )

    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )

    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DIR,
    )

    parser.add_argument(
        "--limit-companies",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--limit-jobs",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0.25,
    )

    parser.add_argument(
        "--no-raw",
        action="store_true",
    )

    args = parser.parse_args()

    print("=" * 72)
    print("GREENHOUSE QUESTION COLLECTOR")
    print("=" * 72)
    print(
        f"Input:  {args.input}"
    )
    print(
        f"Output: {args.output}"
    )
    print("=" * 72)

    companies = load_companies(
        args.input
    )

    print(
        f"[load] Companies: "
        f"{len(companies)}"
    )

    greenhouse_companies = []

    for company in companies:

        token = find_board_token(
            company
        )

        if token:

            greenhouse_companies.append(
                (
                    company,
                    token,
                )
            )

    if args.limit_companies:
        greenhouse_companies = (
            greenhouse_companies[
                : args.limit_companies
            ]
        )

    print(
        f"[greenhouse] Companies: "
        f"{len(greenhouse_companies)}"
    )

    results = load_existing(
        args.output
    )

    processed_job_ids = {
        (
            item.get("board_token"),
            item.get("job", {}).get(
                "id"
            ),
        )
        for item in results
        if isinstance(item, dict)
    }

    session = requests.Session()

    total_jobs = 0
    collected = 0
    failed = 0

    for company, token in greenhouse_companies:

        name = company.get(
            "name",
            "Unknown",
        )

        print()
        print(
            f"[company] {name} "
            f"(board={token})"
        )

        # --------------------------------------------------
        # Verify board
        # --------------------------------------------------

        try:

            board = get_board(
                session,
                token,
            )

            board_name = board.get(
                "name",
                name,
            )

            print(
                f"[board] verified: "
                f"{board_name}"
            )

        except Exception as exc:

            print(
                f"[board] FAILED: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )

            continue

        # --------------------------------------------------
        # Get jobs
        # --------------------------------------------------

        try:

            jobs = get_jobs(
                session,
                token,
            )

        except Exception as exc:

            print(
                f"[jobs] FAILED: "
                f"{type(exc).__name__}: "
                f"{exc}"
            )

            continue

        print(
            f"[jobs] Found: {len(jobs)}"
        )

        for job in jobs:

            if args.limit_jobs is not None:
                if total_jobs >= args.limit_jobs:
                    break

            job_id = job.get("id")

            if job_id is None:
                continue

            total_jobs += 1

            key = (
                token,
                job_id,
            )

            if key in processed_job_ids:

                print(
                    f"[skip] {job_id} "
                    f"already collected"
                )

                continue

            title = job.get(
                "title",
                "Unknown",
            )

            print(
                f"[job] {title} "
                f"| id={job_id}"
            )

            try:

                detailed_job = (
                    get_job_questions(
                        session,
                        token,
                        job_id,
                    )
                )

                normalized = normalize_job(
                    company,
                    token,
                    job,
                    detailed_job,
                )

                results.append(
                    normalized
                )

                processed_job_ids.add(
                    key
                )

                collected += 1

                question_count = (
                    normalized[
                        "question_count"
                    ]
                )

                print(
                    f"[questions] "
                    f"{question_count}"
                )

                if not args.no_raw:

                    save_raw(
                        args.raw_dir,
                        str(name),
                        job_id,
                        detailed_job,
                    )

                # Save incrementally.
                save_results(
                    args.output,
                    results,
                )

            except Exception as exc:

                failed += 1

                print(
                    f"[job] FAILED: "
                    f"{type(exc).__name__}: "
                    f"{exc}"
                )

            time.sleep(
                max(args.delay, 0)
            )

        if (
            args.limit_jobs is not None
            and total_jobs >= args.limit_jobs
        ):
            break

    save_results(
        args.output,
        results,
    )

    print()
    print("=" * 72)
    print("COLLECTION COMPLETE")
    print("=" * 72)
    print(
        f"Greenhouse companies: "
        f"{len(greenhouse_companies)}"
    )
    print(
        f"Jobs encountered:     "
        f"{total_jobs}"
    )
    print(
        f"Jobs collected:       "
        f"{collected}"
    )
    print(
        f"Jobs failed:          "
        f"{failed}"
    )
    print(
        f"Total records:        "
        f"{len(results)}"
    )
    print(
        f"Output:               "
        f"{args.output}"
    )
    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )