from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)

ATS_PATTERNS = {
    "greenhouse": re.compile(
        r"boards(?:\.eu)?\.greenhouse\.io"
        r"/(?:embed/)?([a-zA-Z0-9_-]+)"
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

# Companies already skipped in the HTTP pass: giant custom
# portals where ATS scraping is pointless.
SKIP = {
    "Google", "Microsoft", "Amazon", "Apple", "Meta",
    "Netflix", "Adobe", "Salesforce", "Oracle", "IBM",
    "Intel", "AMD", "Qualcomm", "Cisco", "Uber",
    "SpaceX", "Tesla", "LinkedIn", "Salesforce India",
}


def main() -> int:

    seed = json.loads(
        Path("config/top_companies_seed.json")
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
        if (
            company["name"] not in verified_names
            and company["name"] not in SKIP
            and company.get("careers_url")
        )
    ]

    print(
        f"JS-rendered discovery for "
        f"{len(targets)} companies..."
    )

    results = []

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1366, "height": 900},
        )

        page = context.new_page()

        for index, company in enumerate(
            targets, start=1
        ):

            name = company["name"]
            url = company["careers_url"]

            found: dict[str, list[str]] = {}

            page = context.new_page()
            page.set_default_timeout(20_000)

            try:

                page.goto(
                    url,
                    wait_until="commit",
                    timeout=25_000,
                )

                try:
                    page.wait_for_load_state(
                        "networkidle",
                        timeout=10_000,
                    )
                except Exception:
                    pass

                html = page.content()

                for provider, pattern in ATS_PATTERNS.items():

                    tokens = sorted(
                        {
                            match.group(1)
                            for match in pattern.finditer(html)
                        }
                    )

                    if tokens:
                        found[provider] = tokens[:5]

            except Exception as exc:

                results.append(
                    {
                        "name": name,
                        "found": {},
                        "error": str(exc)[:120],
                    }
                )

                print(
                    f"[{index:>3}/{len(targets)}] "
                    f"{name:<32} error"
                )

                page.close()

                continue

            page.close()

            results.append(
                {"name": name, "found": found}
            )

            status = found or "-"

            print(
                f"[{index:>3}/{len(targets)}] "
                f"{name:<32} {status}"
            )

        browser.close()

    out = Path(
        "data/career_sources/raw/"
        "discovered_tokens_js.json"
    )

    out.parent.mkdir(parents=True, exist_ok=True)

    out.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    hit_count = sum(
        1 for result in results if result["found"]
    )

    print(f"\nCompanies with findings: {hit_count}")
    print(f"Saved: {out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
