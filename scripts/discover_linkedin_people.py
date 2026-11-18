
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit


# ---------------------------------------------------------
# Project imports
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apps.authagent.auth import LinkedInAuth  # noqa: E402


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

OUTPUT_DEFAULT = Path("data/leadgen/linkedin_people.csv")
DEBUG_DIR = Path("data/leadgen")
DEBUG_SCREENSHOT = DEBUG_DIR / "linkedin_search_debug.png"
DEBUG_HTML = DEBUG_DIR / "linkedin_search_debug.html"

CHALLENGE_MARKERS = (
    "checkpoint",
    "challenge",
    "captcha",
    "verification",
)

PROFILE_LINK_SELECTOR = 'a[href*="/in/"]'

CSV_FIELDS = [
    "name",
    "headline",
    "location",
    "profile_url",
    "search_query",
]


# ---------------------------------------------------------
# URL helpers
# ---------------------------------------------------------

def is_challenge_url(url: str) -> bool:
    """Detect common LinkedIn verification URLs."""
    lowered = url.lower()
    return any(marker in lowered for marker in CHALLENGE_MARKERS)


def canonical_profile_url(raw_url: str) -> str:
    """Normalize a LinkedIn profile URL and reject non-profile URLs."""
    raw_url = (raw_url or "").strip()

    if not raw_url:
        return ""

    if raw_url.startswith("/"):
        raw_url = f"https://www.linkedin.com{raw_url}"

    try:
        parsed = urlsplit(raw_url)
    except ValueError:
        return ""

    hostname = (parsed.hostname or "").lower()

    if hostname not in {"linkedin.com", "www.linkedin.com"}:
        return ""

    if parsed.scheme not in {"http", "https"}:
        return ""

    # Only accept /in/<profile-id-or-slug>/ URLs.
    parts = [part for part in parsed.path.split("/") if part]

    if len(parts) < 2 or parts[0].lower() != "in":
        return ""

    profile_path = f"/in/{parts[1]}"

    return urlunsplit(
        ("https", "www.linkedin.com", profile_path + "/", "", "")
    )


# ---------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------

def save_diagnostics(page) -> None:
    """Save the current page for debugging selector problems."""
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)

    try:
        page.screenshot(
            path=str(DEBUG_SCREENSHOT),
            full_page=True,
        )
        print(f"Screenshot: {DEBUG_SCREENSHOT}")
    except Exception as exc:
        print(f"Screenshot failed: {exc}")

    try:
        DEBUG_HTML.write_text(page.content(), encoding="utf-8")
        print(f"HTML snapshot: {DEBUG_HTML}")
    except Exception as exc:
        print(f"HTML snapshot failed: {exc}")

    try:
        print(f"Current URL: {page.url}")
        print(f"Page title: {page.title()}")

        text = page.locator("body").inner_text(timeout=3000)
        print("\n--- Page text preview ---")
        print(text[:2500])
        print("--- End preview ---")
    except Exception as exc:
        print(f"Page-text inspection failed: {exc}")

    try:
        print(
            "Profile links in DOM:",
            page.locator(PROFILE_LINK_SELECTOR).count(),
        )
    except Exception as exc:
        print(f"Profile-link count failed: {exc}")


# ---------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------

def read_text(locator, selector: str) -> str:
    """Read a nested element's text without failing the record."""
    try:
        element = locator.locator(selector).first
        if element.count() == 0:
            return ""

        return (element.inner_text(timeout=2000) or "").strip()
    except Exception:
        return ""


def find_result_links(page):
    """
    Return links pointing to LinkedIn profiles.

    Avoid using 'main li' because it selects generic navigation,
    pagination, and other unrelated list elements.
    """
    links = page.locator(PROFILE_LINK_SELECTOR)
    print(f"Profile links found in DOM: {links.count()}")
    return links



def find_result_container(link):
    """Find a nearby ancestor containing the result's headline or location."""
    for level in range(1, 9):
        try:
            ancestor = link.locator(f"xpath=ancestor::*[{level}]").first
            if ancestor.count() == 0:
                continue

            text = (ancestor.inner_text(timeout=1000) or "").strip()

            # Avoid treating a large page section as an individual result.
            if not text or len(text) > 1800:
                continue

            if (
                "entity-result__primary-subtitle" in (
                    ancestor.get_attribute("class") or ""
                )
            ):
                continue

            return ancestor
        except Exception:
            continue

    return None


def extract_card(link, query: str) -> dict[str, str] | None:
    """Extract a profile URL and available visible result information."""
    try:
        href = link.get_attribute("href", timeout=2000) or ""
        profile_url = canonical_profile_url(href)

        if not profile_url:
            return None

        # The profile link itself often contains the person's name.
        name = ""
        try:
            name = (link.inner_text(timeout=2000) or "").strip()
        except Exception:
            pass

        if not name:
            for attribute in ("aria-label", "title"):
                try:
                    name = (link.get_attribute(attribute) or "").strip()
                except Exception:
                    pass
                if name:
                    break

        container = find_result_container(link)

        headline = ""
        location = ""

        if container is not None:
            headline = read_text(
                container, ".entity-result__primary-subtitle"
            )
            location = read_text(
                container, ".entity-result__secondary-subtitle"
            )

            if not name:
                name = read_text(
                    container, ".entity-result__title-text"
                )

        name = " ".join(name.split())

        # Do not invent a name if LinkedIn hides it.
        if not name:
            print(f"Could not read the name for {profile_url}")
            return None

        return {
            "name": name,
            "headline": " ".join(headline.split()),
            "location": " ".join(location.split()),
            "profile_url": profile_url,
            "search_query": query,
        }

    except Exception as exc:
        print(f"Could not parse profile link: {exc}")
        return None


def extract_name(container, link) -> str:
    """Try known result-title elements, then the profile link text."""
    for selector in (
        ".entity-result__title-text",
        ".entity-result__title-text span[aria-hidden='true']",
        "span[aria-hidden='true']",
        "h3",
    ):
        name = read_text(container, selector)

        if name:
            return " ".join(name.split())

    try:
        return " ".join((link.inner_text(timeout=2000) or "").split())
    except Exception:
        return ""


def extract_card(link, query: str) -> dict[str, str] | None:
    """Extract one profile from its link and nearest result container."""
    try:
        href = link.get_attribute("href", timeout=2000) or ""
        profile_url = canonical_profile_url(href)

        if not profile_url:
            return None

        container = find_result_container(link)

        if container is None:
            return None

        name = extract_name(container, link)

        if not name:
            return None

        headline = read_text(
            container,
            ".entity-result__primary-subtitle",
        )

        location = read_text(
            container,
            ".entity-result__secondary-subtitle",
        )

        return {
            "name": name,
            "headline": " ".join(headline.split()),
            "location": " ".join(location.split()),
            "profile_url": profile_url,
            "search_query": query,
        }

    except Exception as exc:
        print(f"Could not parse profile link: {exc}")
        return None


# ---------------------------------------------------------
# CSV storage
# ---------------------------------------------------------

def append_csv(
    output: Path,
    records: list[dict[str, str]],
) -> None:
    """Append new profile URLs while preserving existing CSV entries."""
    output.parent.mkdir(parents=True, exist_ok=True)

    existing_urls: set[str] = set()

    if output.exists() and output.stat().st_size > 0:
        try:
            with output.open(
                "r",
                newline="",
                encoding="utf-8-sig",
            ) as file:
                reader = csv.DictReader(file)

                for row in reader:
                    normalized = canonical_profile_url(
                        row.get("profile_url", "")
                    )

                    if normalized:
                        existing_urls.add(normalized)

        except (OSError, csv.Error) as exc:
            raise RuntimeError(
                f"Could not read existing CSV {output}: {exc}"
            ) from exc

    new_records = []
    batch_urls: set[str] = set()

    for record in records:
        profile_url = record["profile_url"]

        if profile_url in existing_urls or profile_url in batch_urls:
            continue

        batch_urls.add(profile_url)
        new_records.append(record)

    write_header = not output.exists() or output.stat().st_size == 0

    with output.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=CSV_FIELDS,
            extrasaction="ignore",
        )

        if write_header:
            writer.writeheader()

        writer.writerows(new_records)

    print(f"New profiles written: {len(new_records)}")
    print(f"Duplicates skipped: {len(records) - len(new_records)}")
    print(f"CSV saved to: {output.resolve()}")


# ---------------------------------------------------------
# Discovery
# ---------------------------------------------------------

def discover_people(
    query: str,
    limit: int,
    output: Path,
    keep_browser_open: bool = True,
) -> int:
    """Collect visible People Search results without contacting anyone."""
    auth = LinkedInAuth(headless=False, discovery=True)
    records: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    try:
        auth.start()
        page = auth.login()

        search_url = (
            "https://www.linkedin.com/search/results/people/?"
            + urlencode({"keywords": query})
        )

        print(f"\nSearch query: {query}")
        print(f"Maximum profiles to collect: {limit}")
        print("Opening LinkedIn People Search...")

        page.goto(
            search_url,
            wait_until="domcontentloaded",
            timeout=30_000,
        )

        page.wait_for_timeout(2500)

        if is_challenge_url(page.url):
            print(
                "LinkedIn verification detected. "
                "Stopping without attempting to bypass it."
            )
            save_diagnostics(page)
            return 1

        try:
            page.wait_for_load_state(
                "domcontentloaded",
                timeout=5000,
            )
        except Exception:
            pass

        print(f"Current URL: {page.url}")
        print(f"Page title: {page.title()}")

        # Do not attempt to bypass LinkedIn's profile-search limits.
        try:
            page_text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            page_text = ""

        limit_notice = (
            "you've reached the monthly limit for profile searches"
        )

        if limit_notice in page_text.lower():
            print(
                "\nLinkedIn reports that the monthly profile-search "
                "limit has been reached. Stopping this run."
            )
            save_diagnostics(page)
            return 1

        links = find_result_links(page)

        if links.count() == 0:
            print("No profile links were found.")
            save_diagnostics(page)
            return 1

        total_links = links.count()
        print(f"Candidate profile links: {total_links}")

        # Snapshot hrefs first so DOM changes don't shift indexes.
        hrefs: list[str] = []

        for index in range(total_links):
            try:
                href = links.nth(index).get_attribute("href", timeout=1500)
                if href:
                    hrefs.append(href)
            except Exception:
                continue

        for index, href in enumerate(hrefs):
            if len(records) >= limit:
                break

            profile_url = canonical_profile_url(href)

            if not profile_url or profile_url in seen_urls:
                continue

            seen_urls.add(profile_url)

            # Locate the corresponding link again using its canonical URL.
            # No profile page is opened.
            matching_link = page.locator(
                f'a[href="{href}"]'
            ).first

            try:
                record = extract_card(matching_link, query)
            except Exception as exc:
                print(f"Result {index + 1}: extraction error: {exc}")
                continue

            if record is None:
                print(
                    f"Result {index + 1}: profile URL found, "
                    "but its result card could not be parsed."
                )
                continue

            records.append(record)

            print(
                f"[{len(records)}/{limit}] "
                f"{record['name']} | "
                f"{record['headline'] or 'Headline unavailable'}"
            )

        if not records:
            print(
                "\nProfile links exist, but no complete result cards "
                "could be parsed."
            )
            print(
                "The saved HTML and screenshot can help identify "
                "the current result markup."
            )
            save_diagnostics(page)
        else:
            append_csv(output, records)

        print("\nDiscovery summary")
        print("-----------------")
        print(f"Search query: {query}")
        print(f"Profile links found: {total_links}")
        print(f"Profiles extracted: {len(records)}")
        print("Connection requests sent: 0")
        print("Messages sent: 0")

        return 0 if records else 1

    except KeyboardInterrupt:
        print("\nDiscovery interrupted by user.")
        return 130

    except Exception as exc:
        print(f"\nDiscovery failed: {type(exc).__name__}: {exc}")
        return 1

    finally:
        if keep_browser_open:
            try:
                input(
                    "\nPress ENTER to close the JobAgent browser..."
                )
            except (EOFError, KeyboardInterrupt):
                pass

        auth.stop()


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only LinkedIn People Search discovery. "
            "Does not send connection requests or messages."
        )
    )

    parser.add_argument(
        "--query",
        required=True,
        help='Search query, e.g. "Technical Recruiter"',
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum profiles to collect (1–25).",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_DEFAULT,
        help="Output CSV path.",
    )

    parser.add_argument(
        "--close-browser",
        action="store_true",
        help="Close the browser without waiting for ENTER.",
    )

    args = parser.parse_args()

    if not 1 <= args.limit <= 25:
        parser.error("--limit must be between 1 and 25")

    return discover_people(
        query=args.query,
        limit=args.limit,
        output=args.output,
        keep_browser_open=not args.close_browser,
    )


if __name__ == "__main__":
    raise SystemExit(main())
