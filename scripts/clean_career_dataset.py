from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, field_validator


# ============================================================
# Configuration
# ============================================================

KNOWN_ATS: dict[str, str] = {
    "greenhouse.io": "greenhouse",
    "lever.co": "lever",
    "ashbyhq.com": "ashby",
    "applytojob.com": "applytojob",
    "workable.com": "workable",
    "smartrecruiters.com": "smartrecruiters",
    "myworkdayjobs.com": "workday",
    "workday.com": "workday",
    "teamtailor.com": "teamtailor",
    "recruitee.com": "recruitee",
    "personio.com": "personio",
    "breezy.hr": "breezy",
    "bamboohr.com": "bamboohr",
    "jobvite.com": "jobvite",
    "join.com": "join",
    "icims.com": "icims",
    "successfactors.com": "successfactors",
    "ultipro.com": "ultipro",
    "ukg.com": "ukg",
    "taleo.net": "taleo",
    "oraclecloud.com": "oracle",
    "careers-page.com": "careers-page",
}


COUNTRY_NORMALIZATION = {
    "us": "United States",
    "usa": "United States",
    "u.s.": "United States",
    "u.s.a.": "United States",
    "united states of america": "United States",

    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "great britain": "United Kingdom",

    "india": "India",
    "ind": "India",

    "uae": "United Arab Emirates",
    "u.a.e.": "United Arab Emirates",

    "czech republic": "Czechia",

    "south korea": "South Korea",
    "republic of korea": "South Korea",

    "russia": "Russia",
    "russian federation": "Russia",

    "vietnam": "Vietnam",
    "viet nam": "Vietnam",

    "turkey": "Turkey",
    "türkiye": "Turkey",
}


TECH_NORMALIZATION = {
    "c++": "cpp",
    "c plus plus": "cpp",
    "cpp": "cpp",

    "c#": "csharp",
    "c sharp": "csharp",

    "javascript": "javascript",
    "java script": "javascript",
    "js": "javascript",

    "typescript": "typescript",
    "ts": "typescript",

    "reactjs": "react",
    "react.js": "react",

    "nodejs": "node.js",
    "node": "node.js",

    "nextjs": "next.js",
    "next.js": "next.js",

    "postgres": "postgresql",
    "postgresql": "postgresql",

    "mongo": "mongodb",
    "mongodb": "mongodb",

    "golang": "go",

    "k8s": "kubernetes",

    "aws": "aws",
    "amazon web services": "aws",

    "gcp": "gcp",
    "google cloud": "gcp",

    "azure": "azure",

    "vuejs": "vue",
    "vue.js": "vue",

    "angularjs": "angular",
    "angular.js": "angular",
}


# ============================================================
# Utility functions
# ============================================================

def clean_string(value: Any) -> str:
    if value is None:
        return ""

    value = str(value)

    value = value.replace("\u00a0", " ")
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def normalize_company_name(value: Any) -> str:
    value = clean_string(value)

    if not value:
        return ""

    return value


def normalize_token(value: Any) -> str:
    value = clean_string(value).lower()

    if not value:
        return ""

    return value


def normalize_country(value: Any) -> str:
    value = clean_string(value)

    if not value:
        return ""

    key = value.lower()

    return COUNTRY_NORMALIZATION.get(
        key,
        value,
    )


def normalize_tech(value: Any) -> str:
    value = clean_string(value)

    if not value:
        return ""

    key = value.lower()

    return TECH_NORMALIZATION.get(
        key,
        key,
    )


def normalize_url(value: Any) -> str | None:
    """
    Normalize a URL without performing network requests.

    Examples:

        www.example.com
        ->
        https://www.example.com

        https://example.com/
        ->
        https://example.com/

    Invalid strings return None.
    """

    if value is None:
        return None

    value = clean_string(value)

    if not value:
        return None

    # Obvious garbage.
    if len(value) > 2048:
        return None

    if value.lower() in {
        "none",
        "null",
        "n/a",
        "na",
        "-",
    }:
        return None

    # Add scheme to bare domains.
    if not re.match(
        r"^[a-z][a-z0-9+.-]*://",
        value,
        re.IGNORECASE,
    ):
        value = "https://" + value

    try:
        parsed = urlparse(value)
    except Exception:
        return None

    if parsed.scheme.lower() not in {
        "http",
        "https",
    }:
        return None

    if not parsed.hostname:
        return None

    hostname = parsed.hostname.lower().rstrip(".")

    # Reject obviously malformed hostnames.
    if "." not in hostname:
        return None

    if not re.match(
        r"^[a-z0-9.-]+$",
        hostname,
        re.IGNORECASE,
    ):
        return None

    # Reconstruct normalized URL.
    scheme = parsed.scheme.lower()

    netloc = hostname

    if parsed.port:
        try:
            default_port = (
                (scheme == "http" and parsed.port == 80)
                or (scheme == "https" and parsed.port == 443)
            )

            if not default_port:
                netloc = f"{netloc}:{parsed.port}"

        except ValueError:
            return None

    path = parsed.path or "/"

    return (
        f"{scheme}://{netloc}"
        f"{path}"
        f"{('?' + parsed.query) if parsed.query else ''}"
        f"{('#' + parsed.fragment) if parsed.fragment else ''}"
    )


def normalize_url_list(
    values: Any,
) -> list[str]:
    if not isinstance(values, list):
        return []

    result: list[str] = []
    seen: set[str] = set()

    for value in values:
        normalized = normalize_url(value)

        if not normalized:
            continue

        key = normalized.lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(normalized)

    return result


def detect_ats(url: str) -> str | None:
    try:
        hostname = urlparse(url).hostname

        if not hostname:
            return None

        hostname = hostname.lower().rstrip(".")

    except Exception:
        return None

    for domain, provider in KNOWN_ATS.items():

        if (
            hostname == domain
            or hostname.endswith("." + domain)
        ):
            return provider

    return None


def canonical_company_key(name: str) -> str:
    value = normalize_token(name)

    value = re.sub(
        r"[^a-z0-9]+",
        "",
        value,
    )

    return value


# ============================================================
# Pydantic models
# ============================================================

class ATSLink(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )

    provider: str = "unknown"
    url: HttpUrl

    @field_validator("provider")
    @classmethod
    def clean_provider(cls, value: str) -> str:
        return normalize_token(value) or "unknown"


class CareerCompany(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )

    name: str
    website: HttpUrl | None = None

    industry_category: str | None = None
    type: str | None = None

    game_genre: list[str] = Field(
        default_factory=list
    )

    tech_stack: list[str] = Field(
        default_factory=list
    )

    countries: list[str] = Field(
        default_factory=list
    )

    ats_links: list[HttpUrl] = Field(
        default_factory=list
    )

    list_urls: list[HttpUrl] = Field(
        default_factory=list
    )

    ats: list[ATSLink] = Field(
        default_factory=list
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = normalize_company_name(value)

        if not value:
            raise ValueError(
                "company name is empty"
            )

        return value


# ============================================================
# Normalization
# ============================================================

def normalize_list(
    values: Any,
    normalizer,
) -> list[str]:

    if not isinstance(values, list):
        return []

    result: list[str] = []
    seen: set[str] = set()

    for value in values:

        normalized = normalizer(value)

        if not normalized:
            continue

        key = normalized.lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(normalized)

    return result


def normalize_company(
    raw: dict[str, Any],
    stats: Counter,
) -> CareerCompany | None:

    # --------------------------------------------------------
    # Name
    # --------------------------------------------------------

    name = normalize_company_name(
        raw.get("name")
    )

    if not name:
        stats["removed_missing_name"] += 1
        return None

    # --------------------------------------------------------
    # Website
    # --------------------------------------------------------

    raw_website = raw.get("website")

    website = normalize_url(
        raw_website
    )

    if raw_website and not website:
        stats["invalid_websites"] += 1

    if (
        raw_website
        and website
        and clean_string(raw_website) != website
    ):
        stats["normalized_websites"] += 1

    # --------------------------------------------------------
    # ATS URLs
    # --------------------------------------------------------

    raw_ats_links = raw.get(
        "ats_links",
        [],
    )

    raw_list_urls = raw.get(
        "list_urls",
        [],
    )

    ats_links = normalize_url_list(
        raw_ats_links
    )

    list_urls = normalize_url_list(
        raw_list_urls
    )

    raw_ats_count = (
        len(raw_ats_links)
        if isinstance(raw_ats_links, list)
        else 0
    )

    raw_list_count = (
        len(raw_list_urls)
        if isinstance(raw_list_urls, list)
        else 0
    )

    if raw_ats_count > len(ats_links):
        stats["invalid_ats_urls"] += (
            raw_ats_count - len(ats_links)
        )

    if raw_list_count > len(list_urls):
        stats["invalid_list_urls"] += (
            raw_list_count - len(list_urls)
        )

    # --------------------------------------------------------
    # Combine ATS + list URLs for ATS detection.
    #
    # We preserve the original semantic distinction:
    #
    # ats_links = explicitly supplied ATS links
    # list_urls = career/job listing URLs
    #
    # But ATS metadata is detected from both.
    # --------------------------------------------------------

    all_ats_candidates = list(
        dict.fromkeys(
            ats_links + list_urls
        )
    )

    ats_records: list[ATSLink] = []

    seen_ats: set[str] = set()

    for url in all_ats_candidates:

        provider = detect_ats(url)

        if provider is None:
            continue

        key = f"{provider}:{url.lower()}"

        if key in seen_ats:
            continue

        seen_ats.add(key)

        try:
            ats_records.append(
                ATSLink(
                    provider=provider,
                    url=url,
                )
            )
        except ValidationError:
            stats["invalid_ats_records"] += 1

    # --------------------------------------------------------
    # Other metadata
    # --------------------------------------------------------

    industry = clean_string(
        raw.get("industry_category")
    ) or None

    company_type = clean_string(
        raw.get("type")
    ) or None

    game_genre = normalize_list(
        raw.get("game_genre", []),
        clean_string,
    )

    tech_stack = normalize_list(
        raw.get("tech_stack", []),
        normalize_tech,
    )

    countries = normalize_list(
        raw.get("countries", []),
        normalize_country,
    )

    # --------------------------------------------------------
    # Build Pydantic object
    # --------------------------------------------------------

    try:

        company = CareerCompany(
            name=name,
            website=website,
            industry_category=industry,
            type=company_type,
            game_genre=game_genre,
            tech_stack=tech_stack,
            countries=countries,
            ats_links=ats_links,
            list_urls=list_urls,
            ats=ats_records,
        )

    except ValidationError as exc:

        stats["validation_errors"] += 1

        # Keep the error available in the report.
        stats[
            "validation_error_details"
        ] += 1

        print(
            f"[warning] Validation failed for "
            f"{name!r}: {exc}"
        )

        return None

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    if not ats_records:
        stats["companies_without_detected_ats"] += 1
    else:
        stats["companies_with_detected_ats"] += 1

    stats["companies_valid"] += 1

    return company


# ============================================================
# Deduplication
# ============================================================

def deduplicate_companies(
    companies: list[CareerCompany],
    stats: Counter,
) -> list[CareerCompany]:

    result: list[CareerCompany] = []

    by_name: dict[str, CareerCompany] = {}

    for company in companies:

        key = canonical_company_key(
            company.name
        )

        if not key:
            continue

        existing = by_name.get(key)

        if existing is None:

            by_name[key] = company
            result.append(company)
            continue

        stats["duplicate_companies"] += 1

        # ----------------------------------------------------
        # Merge useful information from duplicate records.
        # ----------------------------------------------------

        if (
            existing.website is None
            and company.website is not None
        ):
            existing.website = company.website

        existing.ats_links = merge_urls(
            existing.ats_links,
            company.ats_links,
        )

        existing.list_urls = merge_urls(
            existing.list_urls,
            company.list_urls,
        )

        existing.ats = merge_ats(
            existing.ats,
            company.ats,
        )

        existing.tech_stack = merge_strings(
            existing.tech_stack,
            company.tech_stack,
        )

        existing.countries = merge_strings(
            existing.countries,
            company.countries,
        )

        existing.game_genre = merge_strings(
            existing.game_genre,
            company.game_genre,
        )

        if (
            not existing.industry_category
            and company.industry_category
        ):
            existing.industry_category = (
                company.industry_category
            )

        if (
            not existing.type
            and company.type
        ):
            existing.type = company.type

    return result


def merge_strings(
    first: list[str],
    second: list[str],
) -> list[str]:

    result: list[str] = []
    seen: set[str] = set()

    for value in first + second:

        key = value.lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(value)

    return result


def merge_urls(
    first: list[HttpUrl],
    second: list[HttpUrl],
) -> list[HttpUrl]:

    result: list[HttpUrl] = []
    seen: set[str] = set()

    for value in first + second:

        url = str(value)
        key = url.lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(value)

    return result


def merge_ats(
    first: list[ATSLink],
    second: list[ATSLink],
) -> list[ATSLink]:

    result: list[ATSLink] = []
    seen: set[str] = set()

    for value in first + second:

        key = (
            f"{value.provider}:"
            f"{str(value.url).lower()}"
        )

        if key in seen:
            continue

        seen.add(key)
        result.append(value)

    return result


# ============================================================
# Input / output
# ============================================================

def load_json(
    path: Path,
) -> list[dict[str, Any]]:

    print(
        f"[load] Reading: {path}"
    )

    try:

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:

            data = json.load(file)

    except FileNotFoundError:
        raise SystemExit(
            f"[error] File not found: {path}"
        )

    except json.JSONDecodeError as exc:
        raise SystemExit(
            f"[error] Invalid JSON: "
            f"{path}\n{exc}"
        )

    if not isinstance(data, list):
        raise SystemExit(
            "[error] Expected the top-level "
            "JSON value to be a list."
        )

    return data


def write_json(
    path: Path,
    data: list[dict[str, Any]],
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
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )

        file.write("\n")


def write_report(
    path: Path,
    stats: Counter,
    input_count: int,
    output_count: int,
) -> None:

    report = {
        "input_records": input_count,
        "output_records": output_count,
        "removed_records": (
            input_count - output_count
        ),
        "statistics": dict(
            sorted(stats.items())
        ),
    }

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False,
        )

        file.write("\n")


# ============================================================
# CLI
# ============================================================

def parse_args() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description=(
            "Normalize and clean a career-company "
            "JSON dataset."
        )
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Raw JSON dataset",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(
            "data/career_sources/"
            "cleaned/companies.json"
        ),
        help=(
            "Output cleaned JSON path"
        ),
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=Path(
            "data/career_sources/"
            "cleaned/cleaning_report.json"
        ),
        help=(
            "Cleaning report path"
        ),
    )

    return parser.parse_args()


# ============================================================
# Main
# ============================================================

def main() -> int:

    args = parse_args()

    print()
    print("=" * 72)
    print("CAREER DATASET CLEANER")
    print("=" * 72)

    print(
        f"Input:  {args.input}"
    )

    print(
        f"Output: {args.output}"
    )

    print(
        f"Report: {args.report}"
    )

    print("=" * 72)
    print()

    raw_records = load_json(
        args.input
    )

    stats = Counter()

    stats["input_records"] = len(
        raw_records
    )

    companies: list[CareerCompany] = []

    # --------------------------------------------------------
    # Normalize every record
    # --------------------------------------------------------

    for index, raw in enumerate(
        raw_records,
        start=1,
    ):

        if not isinstance(raw, dict):

            stats[
                "removed_non_object_records"
            ] += 1

            continue

        company = normalize_company(
            raw,
            stats,
        )

        if company is not None:
            companies.append(company)

        if index % 1000 == 0:

            print(
                f"[clean] Processed "
                f"{index:,}/{len(raw_records):,}"
            )

    # --------------------------------------------------------
    # Deduplicate
    # --------------------------------------------------------

    print(
        "[clean] Deduplicating companies..."
    )

    companies = deduplicate_companies(
        companies,
        stats,
    )

    # --------------------------------------------------------
    # Convert Pydantic models to JSON
    # --------------------------------------------------------

    output_data: list[dict[str, Any]] = []

    for company in companies:

        output_data.append(
            company.model_dump(
                mode="json"
            )
        )

    # --------------------------------------------------------
    # Write results
    # --------------------------------------------------------

    write_json(
        args.output,
        output_data,
    )

    write_report(
        args.report,
        stats,
        len(raw_records),
        len(output_data),
    )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("CLEANING COMPLETE")
    print("=" * 72)

    print(
        f"Input records:          "
        f"{len(raw_records):,}"
    )

    print(
        f"Valid records:          "
        f"{stats.get('companies_valid', 0):,}"
    )

    print(
        f"Final unique companies: "
        f"{len(output_data):,}"
    )

    print(
        f"Duplicate companies:    "
        f"{stats.get('duplicate_companies', 0):,}"
    )

    print(
        f"Invalid ATS URLs:       "
        f"{stats.get('invalid_ats_urls', 0):,}"
    )

    print(
        f"Invalid list URLs:      "
        f"{stats.get('invalid_list_urls', 0):,}"
    )

    print(
        f"Invalid websites:       "
        f"{stats.get('invalid_websites', 0):,}"
    )

    print(
        f"Companies with ATS:     "
        f"{stats.get('companies_with_detected_ats', 0):,}"
    )

    print(
        f"Companies without ATS:  "
        f"{stats.get('companies_without_detected_ats', 0):,}"
    )

    print()
    print(
        f"Clean dataset: {args.output}"
    )

    print(
        f"Cleaning report: {args.report}"
    )

    print("=" * 72)

    return 0


if __name__ == "__main__":
    sys.exit(main())