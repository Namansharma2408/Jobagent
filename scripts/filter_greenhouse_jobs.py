#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Iterator

import requests


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_INPUT = Path(
    "data/career_sources/greenhouse_questions.json"
)

DEFAULT_OUTPUT = Path(
    "data/career_sources/filtered/software_jobs.jsonl"
)

DEFAULT_REJECTED = Path(
    "data/career_sources/filtered/rejected_jobs.jsonl"
)

DEFAULT_CACHE = Path(
    "data/career_sources/filtered/mistral_filter_cache.sqlite3"
)

DEFAULT_REPORT = Path(
    "data/career_sources/filtered/filter_report.json"
)

MISTRAL_API_URL = (
    "https://api.mistral.ai/v1/chat/completions"
)

MISTRAL_MODEL = "mistral-large-latest"


# ============================================================
# ROLE CATEGORIES
# ============================================================

SOFTWARE_CATEGORIES = {
    "software_engineering",
    "frontend",
    "backend",
    "full_stack",
    "mobile",
    "devops",
    "cloud",
    "sre",
    "platform",
    "data_engineering",
    "machine_learning",
    "artificial_intelligence",
    "cybersecurity",
    "database",
    "qa_automation",
    "embedded",
    "systems",
    "networking",
    "site_reliability",
    "solutions_engineering",
    "infrastructure",
    "software_testing",
    "research_engineering",
    "developer_tools",
    "technical_support",
}


NON_SOFTWARE_CATEGORIES = {
    "design",
    "ui_ux",
    "vfx",
    "animation",
    "game_art",
    "creative",
    "marketing",
    "sales",
    "recruiting",
    "human_resources",
    "finance",
    "legal",
    "operations",
    "customer_success",
    "customer_support",
    "product_management",
    "project_management",
    "business",
    "content",
    "communications",
    "video",
    "audio",
    "producer",
    "administrative",
    "other_non_technical",
}


# ============================================================
# STRONG LOCAL RULES
# ============================================================

# These are intentionally conservative.
#
# If a title contains one of these and doesn't also contain
# strong software terminology, it can be rejected without
# calling Mistral.

STRONG_NON_SOFTWARE_PATTERNS = [
    # Design
    r"\bui\s*/?\s*ux\b",
    r"\bux\s*/?\s*ui\b",
    r"\bux designer\b",
    r"\bui designer\b",
    r"\bproduct designer\b",
    r"\bvisual designer\b",
    r"\bgraphic designer\b",
    r"\binteraction designer\b",
    r"\bexperience designer\b",

    # VFX / art
    r"\bvfx\b",
    r"\bvisual effects\b",
    r"\b3d artist\b",
    r"\b3d animator\b",
    r"\bcharacter artist\b",
    r"\benvironment artist\b",
    r"\bconcept artist\b",
    r"\btechnical artist\b",
    r"\btexture artist\b",
    r"\blighting artist\b",
    r"\bgame artist\b",
    r"\bartist\b",

    # Animation
    r"\banimator\b",
    r"\banimation artist\b",
    r"\bmotion designer\b",
    r"\bmotion graphics\b",

    # Video / audio
    r"\bvideo editor\b",
    r"\bvideo producer\b",
    r"\bvideo director\b",
    r"\bfilm\b",
    r"\bfilmmaker\b",
    r"\baudio engineer\b",
    r"\bsound designer\b",

    # Marketing
    r"\bmarketing\b",
    r"\bdigital marketing\b",
    r"\bcontent marketing\b",
    r"\bgrowth marketing\b",
    r"\bseo\b",
    r"\bsocial media\b",

    # Sales
    r"\bsales\b",
    r"\baccount executive\b",
    r"\bbusiness development\b",

    # HR
    r"\brecruiter\b",
    r"\brecruiting\b",
    r"\btalent acquisition\b",
    r"\bhuman resources\b",
    r"\bhr manager\b",

    # Finance / legal
    r"\baccountant\b",
    r"\baccounting\b",
    r"\bfinance\b",
    r"\bfinancial analyst\b",
    r"\blegal counsel\b",
    r"\battorney\b",
    r"\bparalegal\b",

    # Product / operations
    r"\bproduct manager\b",
    r"\bproduct management\b",
    r"\bprogram manager\b",
    r"\bproject manager\b",
    r"\boperations manager\b",

    # Generic production roles.
    #
    # Important:
    # "Production Engineer" should NOT match.
    #
    r"(?<!production )\bproducer\b",
    r"\bexecutive producer\b",
    r"\bsenior producer\b",
    r"\bassociate producer\b",

    # Support
    r"\bcustomer support\b",
    r"\bcustomer success\b",
    r"\btechnical writer\b",
    r"\bcopywriter\b",
]


# Strong positive signals.
STRONG_SOFTWARE_PATTERNS = [
    r"\bsoftware engineer\b",
    r"\bsoftware developer\b",
    r"\bapplication developer\b",
    r"\bbackend engineer\b",
    r"\bback[- ]end developer\b",
    r"\bfrontend engineer\b",
    r"\bfront[- ]end developer\b",
    r"\bfull[- ]stack engineer\b",
    r"\bfull[- ]stack developer\b",
    r"\bweb developer\b",
    r"\bmobile developer\b",
    r"\bmobile engineer\b",

    r"\bdevops engineer\b",
    r"\bdevops developer\b",
    r"\bsite reliability engineer\b",
    r"\bsre\b",
    r"\bplatform engineer\b",
    r"\bcloud engineer\b",
    r"\binfrastructure engineer\b",

    r"\bdata engineer\b",
    r"\bdata scientist\b",
    r"\bmachine learning engineer\b",
    r"\bml engineer\b",
    r"\bai engineer\b",
    r"\bartificial intelligence engineer\b",

    r"\bsecurity engineer\b",
    r"\bcybersecurity engineer\b",
    r"\bapplication security\b",

    r"\bqa engineer\b",
    r"\bquality assurance engineer\b",
    r"\btest automation\b",
    r"\bautomation engineer\b",

    r"\bembedded engineer\b",
    r"\bembedded software\b",
    r"\bsystems engineer\b",
    r"\bsystems software\b",

    r"\bnetwork engineer\b",
    r"\bdatabase engineer\b",

    r"\bpython developer\b",
    r"\bjava developer\b",
    r"\bc\+\+ developer\b",
    r"\bc\+\+ engineer\b",
    r"\brust developer\b",
    r"\bgo developer\b",
    r"\btypescript developer\b",
    r"\bjavascript developer\b",

    r"\bsoftware architect\b",
    r"\bsolutions architect\b",
    r"\btechnical architect\b",

    r"\bdeveloper tools\b",
    r"\bdeveloper experience\b",
]


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value: Any) -> str:

    if value is None:
        return ""

    text = str(value)

    text = text.replace(
        "\u2013",
        "-"
    )

    text = text.replace(
        "\u2014",
        "-"
    )

    text = text.replace(
        "\u2011",
        "-"
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip().lower()


def title_of(record: dict[str, Any]) -> str:

    job = record.get("job")

    if isinstance(job, dict):

        title = job.get("title")

        if isinstance(title, str):
            return title.strip()

    # Fallback for other possible schemas.
    title = record.get("title")

    if isinstance(title, str):
        return title.strip()

    return ""


def company_of(record: dict[str, Any]) -> str:

    value = record.get("company")

    if isinstance(value, str):
        return value.strip()

    return ""


# ============================================================
# REGEX COMPILATION
# ============================================================

NON_SOFTWARE_REGEXES = [
    re.compile(
        pattern,
        re.IGNORECASE,
    )
    for pattern in STRONG_NON_SOFTWARE_PATTERNS
]

SOFTWARE_REGEXES = [
    re.compile(
        pattern,
        re.IGNORECASE,
    )
    for pattern in STRONG_SOFTWARE_PATTERNS
]


def matches_any(
    text: str,
    patterns: list[re.Pattern],
) -> bool:

    return any(
        pattern.search(text)
        for pattern in patterns
    )


# ============================================================
# LOCAL CLASSIFICATION
# ============================================================

def local_classify(
    title: str,
) -> dict[str, Any]:

    normalized = normalize_text(
        title
    )

    if not normalized:

        return {
            "decision": "review",
            "category": "unknown",
            "confidence": 0.0,
            "reason": "missing job title",
            "classifier": "rules",
        }

    strong_positive = matches_any(
        normalized,
        SOFTWARE_REGEXES,
    )

    strong_negative = matches_any(
        normalized,
        NON_SOFTWARE_REGEXES,
    )

    # Software terminology wins when a known
    # software title is explicitly present.
    #
    # Example:
    #
    # Production Engineer
    #
    # contains "producer"? No.
    #
    # Technical Artist
    #
    # matches artist and is not a standard
    # software role.
    if strong_positive:

        return {
            "decision": "keep",
            "category": "software_engineering",
            "confidence": 0.99,
            "reason": (
                "Strong software/IT title "
                "pattern matched."
            ),
            "classifier": "rules",
        }

    if strong_negative:

        return {
            "decision": "reject",
            "category": "non_software",
            "confidence": 0.99,
            "reason": (
                "Strong non-software title "
                "pattern matched."
            ),
            "classifier": "rules",
        }

    return {
        "decision": "review",
        "category": "unknown",
        "confidence": 0.0,
        "reason": (
            "No deterministic rule matched."
        ),
        "classifier": "rules",
    }


# ============================================================
# MISTRAL PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are a strict job-role classifier.

The candidate wants software and IT related roles.

KEEP roles that are primarily technical/software/IT,
including:

- software engineering
- backend
- frontend
- full stack
- mobile development
- DevOps
- cloud
- infrastructure
- SRE
- platform engineering
- data engineering
- data science
- machine learning
- AI
- cybersecurity
- QA automation
- test automation
- embedded software
- systems engineering
- networking
- database engineering
- developer tools
- technical/research engineering

REJECT roles that are primarily:

- UI/UX
- product design
- graphic design
- visual design
- VFX
- animation
- game art
- 3D art
- creative
- video/audio production
- marketing
- sales
- recruiting
- HR
- finance
- legal
- operations
- customer support
- product management
- project management
- general business

Important:

"technical artist" is normally NOT a software engineering role.
"technical writer" is NOT a software engineering role.
"producer" is NOT a software engineering role.
"production engineer" IS potentially a software/IT role.
"solutions architect" IS a technical role.
"technical program manager" is NOT normally a software engineering role.

Return ONLY valid JSON.

Required schema:

{
  "is_software_it": true,
  "category": "software_engineering",
  "confidence": 0.95,
  "reason": "short explanation"
}

confidence must be between 0 and 1.
"""


def mistral_classify(
    session: requests.Session,
    api_key: str,
    title: str,
    company: str,
) -> dict[str, Any]:

    user_prompt = f"""
Classify this job.

Company:
{company}

Job title:
{title}

Return JSON only.
"""

    payload = {
        "model": MISTRAL_MODEL,
        "temperature": 0,
        "max_tokens": 200,
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
    }

    response = session.post(
        MISTRAL_API_URL,
        headers={
            "Authorization": (
                f"Bearer {api_key}"
            ),
            "Content-Type": (
                "application/json"
            ),
        },
        json=payload,
        timeout=45,
    )

    response.raise_for_status()

    data = response.json()

    content = (
        data["choices"][0]["message"]["content"]
    )

    # Remove accidental markdown fences.
    content = content.strip()

    if content.startswith("```"):

        content = re.sub(
            r"^```(?:json)?",
            "",
            content,
            flags=re.IGNORECASE,
        )

        content = re.sub(
            r"```$",
            "",
            content,
        )

        content = content.strip()

    result = json.loads(
        content
    )

    is_software = bool(
        result.get(
            "is_software_it",
            False,
        )
    )

    confidence = float(
        result.get(
            "confidence",
            0.0,
        )
    )

    confidence = max(
        0.0,
        min(1.0, confidence),
    )

    category = str(
        result.get(
            "category",
            "unknown",
        )
    ).strip()

    reason = str(
        result.get(
            "reason",
            "",
        )
    ).strip()

    return {
        "decision": (
            "keep"
            if is_software
            else "reject"
        ),
        "category": category,
        "confidence": confidence,
        "reason": reason,
        "classifier": "mistral",
    }


# ============================================================
# SQLITE CACHE
# ============================================================

def init_cache(
    path: Path,
) -> sqlite3.Connection:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        path
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS decisions (
            cache_key TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT,
            decision TEXT NOT NULL,
            category TEXT,
            confidence REAL,
            reason TEXT,
            classifier TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    connection.commit()

    return connection


def cache_key(
    title: str,
    company: str,
) -> str:

    value = (
        normalize_text(company)
        + "\n"
        + normalize_text(title)
    )

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


def get_cached(
    connection: sqlite3.Connection,
    key: str,
) -> dict[str, Any] | None:

    row = connection.execute(
        """
        SELECT
            decision,
            category,
            confidence,
            reason,
            classifier
        FROM decisions
        WHERE cache_key = ?
        """,
        (key,),
    ).fetchone()

    if row is None:
        return None

    return {
        "decision": row[0],
        "category": row[1],
        "confidence": row[2],
        "reason": row[3],
        "classifier": row[4],
    }


def put_cached(
    connection: sqlite3.Connection,
    key: str,
    title: str,
    company: str,
    result: dict[str, Any],
) -> None:

    connection.execute(
        """
        INSERT OR REPLACE INTO decisions (
            cache_key,
            title,
            company,
            decision,
            category,
            confidence,
            reason,
            classifier
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            key,
            title,
            company,
            result["decision"],
            result["category"],
            result["confidence"],
            result["reason"],
            result["classifier"],
        ),
    )

    connection.commit()


# ============================================================
# INPUT READER
# ============================================================

def iter_records(
    path: Path,
) -> Iterator[dict[str, Any]]:

    """
    Supports:

        1. JSON array
        2. JSONL / NDJSON

    For a huge JSON array, ijson is used so we don't
    load the entire dataset into RAM.
    """

    # --------------------------------------------------------
    # JSONL detection
    # --------------------------------------------------------

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        first_char = ""

        while True:

            char = file.read(1)

            if not char:
                break

            if not char.isspace():
                first_char = char
                break

        if first_char != "[":

            # Assume JSONL.
            file.seek(0)

            for line in file:

                line = line.strip()

                if not line:
                    continue

                try:
                    value = json.loads(
                        line
                    )
                except json.JSONDecodeError:
                    continue

                if isinstance(
                    value,
                    dict,
                ):
                    yield value

            return

    # --------------------------------------------------------
    # JSON array
    # --------------------------------------------------------

    try:

        import ijson

    except ImportError:

        raise RuntimeError(
            "The input is a JSON array and "
            "requires ijson for streaming.\n\n"
            "Install it with:\n"
            "    pip install ijson"
        )

    with path.open(
        "rb"
    ) as file:

        for record in ijson.items(
            file,
            "item",
        ):

            if isinstance(
                record,
                dict,
            ):
                yield record


# ============================================================
# OUTPUT
# ============================================================

def append_jsonl(
    path: Path,
    record: dict[str, Any],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "a",
        encoding="utf-8",
    ) as file:

        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
            )
        )

        file.write("\n")


# ============================================================
# REPORT
# ============================================================

def save_report(
    path: Path,
    stats: dict[str, Any],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            stats,
            file,
            indent=2,
            ensure_ascii=False,
        )


# ============================================================
# MAIN
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Filter a large Greenhouse "
            "job dataset for software/IT roles."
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
        "--rejected",
        type=Path,
        default=DEFAULT_REJECTED,
    )

    parser.add_argument(
        "--cache",
        type=Path,
        default=DEFAULT_CACHE,
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT,
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only N records.",
    )

    parser.add_argument(
        "--no-mistral",
        action="store_true",
        help=(
            "Only use deterministic "
            "classification."
        ),
    )

    parser.add_argument(
        "--mistral-delay",
        type=float,
        default=0.1,
        help=(
            "Delay between Mistral requests."
        ),
    )

    parser.add_argument(
        "--review-threshold",
        type=float,
        default=0.80,
        help=(
            "Mistral confidence below this "
            "is written to review output."
        ),
    )

    args = parser.parse_args()

    print("=" * 72)
    print("GREENHOUSE SOFTWARE/IT JOB FILTER")
    print("=" * 72)
    print(
        f"Input:     {args.input}"
    )
    print(
        f"Keep:      {args.output}"
    )
    print(
        f"Rejected:  {args.rejected}"
    )
    print(
        f"Cache:     {args.cache}"
    )
    print(
        f"Report:    {args.report}"
    )
    print("=" * 72)

    if not args.input.exists():

        print(
            f"[error] Input does not exist: "
            f"{args.input}"
        )

        return 1

    api_key = os.getenv(
        "MISTRAL_API_KEY"
    )

    if (
        not args.no_mistral
        and not api_key
    ):

        print(
            "[error] MISTRAL_API_KEY "
            "is not set."
        )

        print(
            "Use --no-mistral to run "
            "rules-only mode."
        )

        return 1

    # --------------------------------------------------------
    # Initialize
    # --------------------------------------------------------

    connection = init_cache(
        args.cache
    )

    session = requests.Session()

    stats = {
        "started_at": time.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
            time.gmtime(),
        ),
        "input": str(
            args.input
        ),
        "output": str(
            args.output
        ),
        "rejected_output": str(
            args.rejected
        ),
        "total": 0,
        "kept": 0,
        "rejected": 0,
        "review": 0,
        "rules_keep": 0,
        "rules_reject": 0,
        "mistral_keep": 0,
        "mistral_reject": 0,
        "cache_hits": 0,
        "mistral_calls": 0,
        "mistral_failures": 0,
        "categories": Counter(),
        "reject_reasons": Counter(),
    }

    # --------------------------------------------------------
    # Start fresh output files
    # --------------------------------------------------------

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    args.rejected.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Don't accidentally append to an old
    # filtering run.
    args.output.unlink(
        missing_ok=True
    )

    args.rejected.unlink(
        missing_ok=True
    )

    # --------------------------------------------------------
    # Process
    # --------------------------------------------------------

    try:

        for index, record in enumerate(
            iter_records(
                args.input
            ),
            start=1,
        ):

            if (
                args.limit is not None
                and index > args.limit
            ):
                break

            stats["total"] += 1

            title = title_of(
                record
            )

            company = company_of(
                record
            )

            # ----------------------------------------------
            # Local classification
            # ----------------------------------------------

            result = local_classify(
                title
            )

            # ----------------------------------------------
            # Ambiguous → cache → Mistral
            # ----------------------------------------------

            if (
                result["decision"]
                == "review"
                and not args.no_mistral
            ):

                key = cache_key(
                    title,
                    company,
                )

                cached = get_cached(
                    connection,
                    key,
                )

                if cached is not None:

                    result = cached

                    stats[
                        "cache_hits"
                    ] += 1

                else:

                    try:

                        result = (
                            mistral_classify(
                                session,
                                api_key,
                                title,
                                company,
                            )
                        )

                        stats[
                            "mistral_calls"
                        ] += 1

                        put_cached(
                            connection,
                            key,
                            title,
                            company,
                            result,
                        )

                        time.sleep(
                            max(
                                0,
                                args.mistral_delay,
                            )
                        )

                    except Exception as exc:

                        stats[
                            "mistral_failures"
                        ] += 1

                        # Never silently keep an
                        # uncertain role.
                        result = {
                            "decision": "review",
                            "category": "unknown",
                            "confidence": 0.0,
                            "reason": (
                                "Mistral classification "
                                f"failed: {exc}"
                            ),
                            "classifier": "mistral_error",
                        }

            # ----------------------------------------------
            # Low-confidence Mistral result
            # ----------------------------------------------

            if (
                result["classifier"]
                == "mistral"
                and result["confidence"]
                < args.review_threshold
            ):

                result["decision"] = (
                    "review"
                )

            # ----------------------------------------------
            # Attach classification metadata
            # ----------------------------------------------

            output_record = dict(
                record
            )

            output_record[
                "_filter"
            ] = result

            # ----------------------------------------------
            # KEEP
            # ----------------------------------------------

            if (
                result["decision"]
                == "keep"
            ):

                stats["kept"] += 1

                stats[
                    "categories"
                ][
                    result["category"]
                ] += 1

                if result[
                    "classifier"
                ] == "rules":

                    stats[
                        "rules_keep"
                    ] += 1

                elif result[
                    "classifier"
                ] == "mistral":

                    stats[
                        "mistral_keep"
                    ] += 1

                append_jsonl(
                    args.output,
                    output_record,
                )

            # ----------------------------------------------
            # REJECT
            # ----------------------------------------------

            elif (
                result["decision"]
                == "reject"
            ):

                stats["rejected"] += 1

                stats[
                    "reject_reasons"
                ][
                    result["category"]
                ] += 1

                if result[
                    "classifier"
                ] == "rules":

                    stats[
                        "rules_reject"
                    ] += 1

                elif result[
                    "classifier"
                ] == "mistral":

                    stats[
                        "mistral_reject"
                    ] += 1

                append_jsonl(
                    args.rejected,
                    output_record,
                )

            # ----------------------------------------------
            # REVIEW
            # ----------------------------------------------

            else:

                stats["review"] += 1

                # Review jobs go to rejected/review
                # rather than contaminating the
                # software dataset.
                append_jsonl(
                    args.rejected,
                    output_record,
                )

            # ----------------------------------------------
            # Progress
            # ----------------------------------------------

            if (
                index % 1000 == 0
            ):

                print(
                    f"[progress] "
                    f"{index:,} records | "
                    f"keep={stats['kept']:,} | "
                    f"reject={stats['rejected']:,} | "
                    f"review={stats['review']:,} | "
                    f"mistral={stats['mistral_calls']:,}"
                )

    finally:

        connection.close()

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    stats["finished_at"] = time.strftime(
        "%Y-%m-%dT%H:%M:%SZ",
        time.gmtime(),
    )

    stats[
        "categories"
    ] = dict(
        stats["categories"]
    )

    stats[
        "reject_reasons"
    ] = dict(
        stats["reject_reasons"]
    )

    save_report(
        args.report,
        stats,
    )

    print()
    print("=" * 72)
    print("FILTERING COMPLETE")
    print("=" * 72)

    print(
        f"Input records:       "
        f"{stats['total']:,}"
    )

    print(
        f"Software/IT kept:    "
        f"{stats['kept']:,}"
    )

    print(
        f"Rejected:             "
        f"{stats['rejected']:,}"
    )

    print(
        f"Needs review:        "
        f"{stats['review']:,}"
    )

    print(
        f"Rule-based keeps:     "
        f"{stats['rules_keep']:,}"
    )

    print(
        f"Rule-based rejects:   "
        f"{stats['rules_reject']:,}"
    )

    print(
        f"Mistral calls:        "
        f"{stats['mistral_calls']:,}"
    )

    print(
        f"Mistral cache hits:   "
        f"{stats['cache_hits']:,}"
    )

    print(
        f"Mistral failures:     "
        f"{stats['mistral_failures']:,}"
    )

    print()
    print(
        f"Clean dataset:        "
        f"{args.output}"
    )

    print(
        f"Rejected/review:      "
        f"{args.rejected}"
    )

    print(
        f"Report:               "
        f"{args.report}"
    )

    print(
        f"Mistral cache:        "
        f"{args.cache}"
    )

    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )