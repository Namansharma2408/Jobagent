#!/usr/bin/env python3
"""Read-only inspection of the Indeed *application surface* of one listing.

What this script does
---------------------
It opens exactly one already-discovered Indeed listing in the operator's
dedicated, visible Chrome profile and records what the page exposes
**without interacting with it**:

* the observed route transitions (requested URL -> landed URL),
* the JSON-LD ``JobPosting`` structure the page publishes,
* the apply control (native Indeed Apply vs. "Apply on company site"),
* every form control the page renders (structure only, never a value).

What this script never does
----------------------------
* it never clicks Apply (or anything else),
* it never types into a field,
* it never submits a form,
* it never reads cookies, tokens or credentials,
* it never writes into the browser profile beyond what Chrome does.

The observation logic lives in ``apps/jobboards/boards/indeed_surface.py``
so it can be unit-tested offline against the committed fixture.

Usage::

    venv/bin/python scripts/inspect_indeed_surface.py \\
        --job-id be863b3ae8cb5be7 \\
        --out data/indeed_runs/surface_be863b3ae8cb5be7.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from apps.jobboards.boards.indeed_surface import (  # noqa: E402
    observe_surface,
    provider_coverage,
    question_rows,
    sanitize_observation,
)


def inspect(job_id: str, url: str, *, headless: bool = False) -> dict:
    from apps.browser.manager import application_context

    with application_context(headless=headless) as context:
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="commit", timeout=45_000)
        try:
            page.wait_for_timeout(2_500)
        except Exception:
            pass
        observation = observe_surface(
            page, job_id=job_id, requested_url=url
        )
    payload = sanitize_observation(observation)
    payload["ontology_rows"] = question_rows(observation)
    payload["provider_coverage"] = provider_coverage([observation])
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job-id", required=True, help="Indeed job id (jk=)")
    parser.add_argument("--url", default="", help="explicit URL (overrides --job-id)")
    parser.add_argument("--out", default="", help="where to write the JSON artifact")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args(argv)

    url = args.url or f"https://www.indeed.com/viewjob?jk={args.job_id}"
    payload = inspect(args.job_id, url, headless=args.headless)

    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"[inspect] wrote {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
