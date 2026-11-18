#!/usr/bin/env python
"""Verify every career page in config/career_pages.txt is working.

Two modes:

    --fast      plain HTTP GET per URL (~1-2s each). Confirms DNS,
                TLS and reachability but cannot verify that job
                listings actually render.
    --browser   full Playwright visit using the same extractors as
                the application agent. Confirms postings are really
                extractable. Slower (~5-15s per page).

Both modes update data/pages.db (health columns) and print a report.
Exit code is 1 when any page is broken, so it can gate CI or cron mail.

Examples:

    python scripts/health_check_career_pages.py --fast
    python scripts/health_check_career_pages.py --browser --limit 20
    python scripts/health_check_career_pages.py --fast \
        --urls https://boards.greenhouse.io/airbnb,https://jobs.lever.co/cred
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import requests  # noqa: E402

from apps.authagent.auth import LinkedInAuth  # noqa: E402
from apps.jobboards.career_pages import CareerPageAgent  # noqa: E402
from apps.jobboards.boards.base import BoardContext  # noqa: E402
from apps.jobboards.page_monitor import PageMonitor, sync_store_from_file  # noqa: E402
from apps.jobboards.page_store import DEFAULT_DB_PATH, PagesStore  # noqa: E402

PAGES_PATH = PROJECT_ROOT / "config" / "career_pages.txt"

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Health-check all configured career pages."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--fast",
        action="store_true",
        help="HTTP-only reachability check (no JS rendering).",
    )
    mode.add_argument(
        "--browser",
        action="store_true",
        help="Full Playwright extraction check (default).",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Show the browser window during --browser checks.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only check the first N pages.",
    )
    parser.add_argument(
        "--urls",
        type=str,
        default=None,
        help="Comma-separated URLs to check instead of the whole list.",
    )
    return parser.parse_args()


def collect_urls(store: PagesStore) -> list[tuple[str, str]]:
    return [
        (row["url"], row["company"] or "")
        for row in store.enabled_pages()
    ]


def check_fast(
    store: PagesStore,
    urls: list[tuple[str, str]],
) -> list[dict]:
    results = []

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    for url, label in urls:
        entry = {
            "url": url,
            "company": label,
            "mode": "fast",
            "http_status": None,
            "jobs": None,
            "status": "broken",
            "error": "",
        }
        try:
            response = session.get(url, timeout=15, allow_redirects=True)
            entry["http_status"] = response.status_code
            final = response.url.lower()
            if response.status_code >= 400:
                entry["error"] = f"http {response.status_code}"
            elif any(m in final for m in ("captcha", "challenge")):
                entry["status"] = "empty"
                entry["error"] = "challenge page"
            else:
                entry["status"] = "ok"
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"

        try:
            store.record_health(
                url,
                status=entry["status"],
                http_status=entry["http_status"],
                error=entry["error"],
                scanned=False,
            )
        except Exception:
            pass

        results.append(entry)
        flag = "OK " if entry["status"] == "ok" else "!! "
        suffix = f" [{entry['error']}]" if entry["error"] else ""
        print(f"{flag}{label or url} {entry['http_status'] or '-'}{suffix}")

    return results


def check_browser(
    store: PagesStore,
    ctx,
    agent: CareerPageAgent,
    urls: list[tuple[str, str]],
) -> list[dict]:
    monitor = PageMonitor(ctx=ctx, store=store, agent=agent)
    page = ctx.context.new_page()
    results = []

    try:
        for url, label in urls:
            result, _ = monitor.check_page(
                page,
                url,
                label=label,
                register=False,
            )
            results.append(
                {
                    "url": url,
                    "company": label,
                    "mode": "browser",
                    "http_status": result.http_status,
                    "jobs": result.job_count,
                    "status": result.status,
                    "error": result.error,
                    "platform": result.platform,
                }
            )
            flag = {"ok": "OK ", "empty": "~  "}.get(result.status, "!! ")
            suffix = f" [{result.error}]" if result.error else ""
            print(
                f"{flag}{label or url} "
                f"{result.http_status or '-'} jobs={result.job_count}"
                f" ({result.platform}){suffix}"
            )
    finally:
        try:
            page.close()
        except Exception:
            pass

    return results


def summarize(results: list[dict]) -> int:
    ok = sum(1 for r in results if r["status"] == "ok")
    empty = sum(1 for r in results if r["status"] == "empty")
    broken = [r for r in results if r["status"] == "broken"]

    print("\n=== Health summary ===")
    print(f"checked: {len(results)}  ok: {ok}  empty/no-listings: {empty}"
          f"  broken: {len(broken)}")

    if broken:
        print("\nBroken pages:")
        for r in broken:
            print(f"  - {r['company'] or ''} {r['url']} -> {r['error']}")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = PROJECT_ROOT / "data" / "reports" / f"page_health_{stamp}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    print(f"\nreport saved: {out}")

    return 1 if broken else 0


def main() -> int:
    args = parse_args()
    fast = args.fast or not args.browser

    store = PagesStore(PROJECT_ROOT / DEFAULT_DB_PATH)

    agent = CareerPageAgent(
        ctx=None,
        career_pages_path=PAGES_PATH,
    )

    sync_store_from_file(store, PAGES_PATH, agent)

    urls = collect_urls(store)

    if args.urls:
        wanted = {u.strip().rstrip("/") for u in args.urls.split(",") if u.strip()}
        urls = [(u, l) for u, l in urls if u.rstrip("/") in wanted]

    if args.limit is not None:
        urls = urls[: args.limit]

    if not urls:
        print("nothing to check")
        return 0

    print(f"checking {len(urls)} page(s) in "
          f"{'FAST' if fast else 'BROWSER'} mode...\n")

    if fast:
        results = check_fast(store, urls)
        exit_code = summarize(results)
    else:
        auth = LinkedInAuth(headless=not args.headed, discovery=True)
        auth.start()
        try:
            profile_path = PROJECT_ROOT / "config" / "profile.json"
            profile = {}
            if profile_path.exists():
                import json

                profile = json.loads(profile_path.read_text(encoding="utf-8"))
            ctx = BoardContext(context=auth.context, profile=profile)
            agent.ctx = ctx
            results = check_browser(store, ctx, agent, urls)
            exit_code = summarize(results)
        finally:
            try:
                auth.stop()
            except Exception:
                pass

    store.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
