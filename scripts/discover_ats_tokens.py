from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)

ATS_PATTERNS = {
    "greenhouse": re.compile(
        r"boards(?:\.eu)?\.greenhouse\.io"
        r"/(?:embed/)?([a-zA-Z0-9_-]+)",
    ),
    "lever": re.compile(
        r"jobs\.(?:eu\.)?lever\.co/([a-zA-Z0-9_-]+)"
    ),
    "ashby": re.compile(
        r"jobs\.ashbyhq\.com/([a-zA-Z0-9_.-]+)"
    ),
    "workable": re.compile(
        r"apply\.workable\.com/([a-zA-Z0-9_-]+)"
    ),
    "smartrecruiters": re.compile(
        r"jobs?\.smartrecruiters\.com/"
        r"([a-zA-Z0-9_-]+)"
    ),
    "workday": re.compile(
        r"([a-zA-Z0-9_-]+)\.wd\d+\.myworkdayjobs\.com"
    ),
}

SKIP = {
    "Google", "Microsoft", "Amazon", "Apple", "Meta",
    "Netflix", "Adobe", "Salesforce", "Oracle", "IBM",
    "Intel", "AMD", "Qualcomm", "Cisco", "Uber",
    "SpaceX", "Tesla", "LinkedIn", "Salesforce India",
}


def discover(company: dict) -> dict:

    name = company["name"]
    url = company.get("careers_url", "")

    if not url or name in SKIP:
        return {"name": name, "found": {}}

    found: dict[str, set[str]] = {}

    try:

        response = requests.get(
            url,
            timeout=20,
            allow_redirects=True,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,*/*;q=0.8"
                ),
            },
        )

        html = response.text

        for provider, pattern in ATS_PATTERNS.items():

            tokens = {
                match.group(1)
                for match in pattern.finditer(html)
            }

            if tokens:
                found[provider] = sorted(tokens)

    except Exception as exc:
        return {"name": name, "found": {}, "error": str(exc)}

    return {"name": name, "found": {k: list(v) for k, v in found.items()}}


def main() -> int:

    seed = json.loads(
        Path(sys.argv[1] if len(sys.argv) > 1 else
             "config/top_companies_seed.json")
        .read_text(encoding="utf-8")
    )

    cleaned_path = Path(
        "data/career_sources/cleaned/top_companies.json"
    )

    verified_names = {
        record["name"]
        for record in json.loads(
            cleaned_path.read_text(encoding="utf-8")
        )
        if record.get("verified_boards")
    }

    targets = [
        company
        for company in seed["companies"]
        if company["name"] not in verified_names
    ]

    print(f"Discovering ATS tokens for "
          f"{len(targets)} companies...")

    results = []

    with ThreadPoolExecutor(max_workers=12) as pool:
        for result in pool.map(discover, targets):
            results.append(result)
            status = (
                result["found"] or "-"
            )
            print(f"{result['name']:<34} {status}")

    out = Path(
        "data/career_sources/raw/discovered_tokens.json"
    )

    out.parent.mkdir(parents=True, exist_ok=True)

    out.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print(f"\nSaved: {out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
