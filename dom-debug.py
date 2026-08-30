from __future__ import annotations

import argparse
import json
from pathlib import Path

from apps.authagent.auth import LinkedInAuth
from apps.browser.dom import compact_snapshot, observe


OUT = Path("debug_dom")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)

    auth = LinkedInAuth(headless=args.headless)

    try:
        auth.start()
        page = auth.login()

        print(f"[debug] Opening: {args.url}")
        page.goto(
            args.url,
            wait_until="domcontentloaded",
            timeout=30_000,
        )
        page.wait_for_timeout(1500)

        snapshot = observe(page)

        (OUT / "page.html").write_text(
            page.content(),
            encoding="utf-8",
        )
        (OUT / "snapshot.json").write_text(
            json.dumps(
                compact_snapshot(snapshot),
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (OUT / "visible_text.txt").write_text(
            snapshot.text,
            encoding="utf-8",
        )
        page.screenshot(
            path=str(OUT / "page.png"),
            full_page=True,
        )

        print(f"[debug] URL: {page.url}")
        print(f"[debug] Title: {page.title()}")
        print(
            f"[debug] Interactive elements: "
            f"{len(snapshot.elements)}"
        )
        print(
            f"[debug] Job links: "
            f"{len(snapshot.job_links)}"
        )
        print(f"[debug] Saved: {OUT.resolve()}")

    finally:
        auth.stop()


if __name__ == "__main__":
    main()
