from __future__ import annotations

import json
import random
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


# ==== Constants ====

SEARCH_URL_TEMPLATE = (
    "https://www.linkedin.com/search/results/people/"
    "?keywords={keywords}&origin=GLOBAL_SEARCH_HEADER"
)

CHALLENGE_MARKERS = (
    "checkpoint",
    "challenge",
    "captcha",
    "verify",
    "verification",
)

# Headlines that clearly indicate an HR/recruiter profile. LinkedIn people
# search also returns random engineers, so non-matching results are skipped
# unless the headline mentions the target company.
HR_HEADLINE_RE = re.compile(
    r"\b(recruiter|recruiting|recruitment|talent|human\s+resources|hr|"
    r"hiring|people\s+operations|people\s+partner)\b",
    re.IGNORECASE,
)

DEFAULT_TEMPLATE = (
    "Hi {hr_name}, I'm {my_name}, a {role} developer. "
    "I noticed openings at {company} and would love to connect."
)

MAX_NOTE_LENGTH = 300

SUCCESS_STATUSES = ("sent_note", "sent_message", "pending")

DEFAULT_LOG_PATH = Path("data/outreach_log.json")


# ==== Logger (mirrors core/logger.py) ====

class OutreachLogger:
    def __init__(self, log_path: str | Path = DEFAULT_LOG_PATH) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._entries: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:

        if not self.log_path.exists():
            return

        try:
            rows = json.loads(
                self.log_path.read_text(
                    encoding="utf-8"
                )
            )

            if not isinstance(rows, list):
                raise TypeError("log root must be a list")

            self._entries = {
                str(row["profile_url"]): row
                for row in rows
                if isinstance(row, dict) and "profile_url" in row
            }

        except (json.JSONDecodeError, OSError, TypeError, KeyError):
            print("[outreach] Existing log could not be read; starting fresh.")
            self._entries = {}

    def _flush(self) -> None:
        rows = list(self._entries.values())
        tmp = self.log_path.with_suffix(self.log_path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(rows, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(self.log_path)

    def already_contacted(self, profile_url: str) -> bool:
        entry = self._entries.get(str(profile_url))
        return bool(
            entry
            and entry.get("status") in SUCCESS_STATUSES
        )

    def record(self, profile_url: str, name: str, company: str, status: str) -> None:
        with self._lock:
            self._entries[str(profile_url)] = {
                "profile_url": str(profile_url),
                "name": name,
                "company": company,
                "status": status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self._flush()

    def stats(self) -> dict[str, int]:

        counts: dict[str, int] = {}

        for row in self._entries.values():
            status = row.get("status", "unknown")
            counts[status] = counts.get(status, 0) + 1

        return counts


# ==== HR Outreach Agent ====

class LinkedInHROutreacher:
    def __init__(
        self,
        page: Page,
        profile: dict,
        max_messages_per_run: int = 10,
        delay_range: tuple[float, float] = (4.0, 9.0),
        log_path: str | Path = DEFAULT_LOG_PATH,
    ) -> None:

        self.page = page
        self.profile = profile
        self.max_messages_per_run = max_messages_per_run
        self.delay_range = delay_range
        self.logger = OutreachLogger(log_path)

        self.my_name = (
            profile.get("full_name")
            or f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
            or profile.get("name", "")
            or "a candidate"
        )

        self.my_role = (
            profile.get("headline")
            or profile.get("title")
            or profile.get("current_role")
            or "software"
        )

        self.my_skills = (
            profile.get("top_skills")
            or profile.get("skills")
            or []
        )

        self.outreach_template = (
            profile.get("outreach_template")
            or profile.get("outreach", {}).get("template", "")
            if isinstance(profile.get("outreach"), dict)
            else profile.get("outreach_template", "")
        ) or DEFAULT_TEMPLATE

        self._messages_sent = 0

    # ==== Helpers ====

    def _sleep(self) -> None:
        delay = random.uniform(*self.delay_range)
        print(f"[outreach] Sleeping {delay:.1f}s ...")
        time.sleep(delay)

    def _check_challenge(self) -> None:
        url = self.page.url.lower()
        if any(marker in url for marker in CHALLENGE_MARKERS):
            raise RuntimeError(
                "LinkedIn challenge detected — resolve manually."
            )

    def _render_note(self, person: dict, company: str, role: str) -> str:

        hr_name = "there"

        raw_name = (person.get("name") or "").strip()
        if raw_name:
            hr_name = raw_name.split()[0]

        skills = ", ".join(self.my_skills[:3]) if self.my_skills else ""

        try:
            note = self.outreach_template.format(
                hr_name=hr_name,
                my_name=self.my_name,
                role=role or self.my_role,
                company=company,
                skills=skills,
            )
        except (KeyError, IndexError):
            print("[outreach] Template rendering failed; using default template.")
            note = DEFAULT_TEMPLATE.format(
                hr_name=hr_name,
                my_name=self.my_name,
                role=role or self.my_role,
                company=company,
                skills=skills,
            )

        note = " ".join(note.split())

        if len(note) > MAX_NOTE_LENGTH:
            note = note[: MAX_NOTE_LENGTH - 1].rstrip() + "…"

        return note

    @staticmethod
    def _is_hr_headline(headline: str, company: str) -> bool:
        """True when the headline looks like an HR/recruiter profile, or
        at least clearly mentions the target company."""
        lowered = (headline or "").lower()
        if not lowered:
            return False
        if HR_HEADLINE_RE.search(lowered):
            return True
        return bool(company) and company.lower() in lowered

    # ==== Search ====

    def search_hr(
        self,
        company: str,
        role_hint: str = "recruiter",
        max_results: int = 5,
    ) -> list[dict]:

        keywords = f"{role_hint} {company}"
        url = SEARCH_URL_TEMPLATE.format(keywords=quote(keywords))

        print(f"[outreach] Searching HR: {keywords}")

        results: list[dict] = []

        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            self._check_challenge()
            self.page.wait_for_timeout(random.uniform(1500, 3000))
        except RuntimeError:
            raise
        except Exception as exc:
            print(f"[outreach] Search navigation failed: {exc}")
            return results

        # ==== Wait for result containers (multi-fallback) ====

        containers = [
            "ul.reusable-search__entity-result-list",
            "div.entity-result",
            "a[href*='/in/']",
        ]

        found = False

        for selector in containers:
            try:
                self.page.wait_for_selector(
                    selector, timeout=5_000
                )
                found = True
                break
            except PlaywrightTimeoutError:
                continue
            except Exception as exc:
                print(f"[outreach] Selector wait error ({selector}): {exc}")

        if not found:
            print("[outreach] No search results found.")
            return results

        # ==== Extract candidate cards ====

        try:
            cards = self.page.locator(
                "div.entity-result, li.reusable-search__result-container"
            )
            count = cards.count()
        except Exception as exc:
            print(f"[outreach] Could not enumerate results: {exc}")
            return results

        for index in range(min(count, max_results * 3)):

            if len(results) >= max_results:
                break

            card = cards.nth(index)

            try:

                name_el = card.locator(
                    "span.entity-result__title-text a span[aria-hidden='true'], "
                    ".entity-result__title-text a span:first-child"
                ).first
                name = (name_el.inner_text(timeout=3_000) or "").strip()

                headline = ""
                try:
                    headline_el = card.locator(
                        ".entity-result__primary-subtitle"
                    ).first
                    headline = (
                        headline_el.inner_text(timeout=2_000) or ""
                    ).strip()
                except Exception:
                    pass

                location = ""
                try:
                    location_el = card.locator(
                        ".entity-result__secondary-subtitle"
                    ).first
                    location = (
                        location_el.inner_text(timeout=2_000) or ""
                    ).strip()
                except Exception:
                    pass

                profile_url = ""
                try:
                    link_el = card.locator("a[href*='/in/']").first
                    profile_url = link_el.get_attribute("href", timeout=2_000) or ""
                except Exception:
                    pass

                if not profile_url:
                    continue

                if profile_url.startswith("/"):
                    profile_url = f"https://www.linkedin.com{profile_url}"

                if "/in/" not in profile_url:
                    continue

                profile_url = profile_url.split("?")[0].rstrip("/") + "/"

                if not name:
                    continue

                if not self._is_hr_headline(headline, company):
                    print(
                        f"[outreach] Skipping non-HR result: "
                        f"{name} ({headline or 'no headline'})"
                    )
                    continue

                if self.logger.already_contacted(profile_url):
                    print(f"[outreach] Skipping (already contacted): {name}")
                    continue

                results.append(
                    {
                        "name": name,
                        "headline": headline,
                        "profile_url": profile_url,
                        "location": location,
                        "connected": False,
                    }
                )

            except Exception as exc:
                print(f"[outreach] Failed to parse card #{index}: {exc}")
                continue

        print(f"[outreach] Found {len(results)} HR candidates for {company}.")

        return results

    # ==== Connection / Message ====

    def _find_connect_button(self):
        """Return a visible Connect entry point, or None."""

        page = self.page

        # 1) Direct Connect button on the profile.
        try:
            direct = page.locator(
                "button[aria-label*='Connect']:visible, "
                "button:has-text('Connect'):visible"
            ).first
            if direct.count() > 0 and direct.is_visible():
                return direct
        except Exception:
            pass

        # 2) Connect hidden in the "More" overflow menu.
        try:
            more = page.locator(
                "button[aria-label='More actions']:visible, "
                "button[aria-label*='More']:visible"
            ).first
            if more.count() > 0 and more.is_visible():
                more.click(timeout=5_000)
                self.page.wait_for_timeout(random.uniform(800, 1500))

                menu_item = page.locator(
                    "div[role='menuitem']:has-text('Connect'), "
                    "button[role='menuitem']:has-text('Connect'), "
                    "[role='menu'] :text-is('Connect')"
                ).first
                if menu_item.count() > 0 and menu_item.is_visible():
                    return menu_item
        except Exception as exc:
            print(f"[outreach] Overflow menu Connect search failed: {exc}")

        return None

    def _send_invite_with_note(self, note: str) -> str:
        """Handle the invite modal: Add a note -> fill -> Send."""

        page = self.page

        # "Add a note" step.
        add_note = page.locator(
            "button[aria-label*='Add a note']:visible, "
            "button:has-text('Add a note'):visible"
        ).first

        try:
            add_note.click(timeout=5_000)
            page.wait_for_timeout(random.uniform(800, 1500))
        except Exception:
            print("[outreach] No 'Add a note' option; invite will be sent plain.")

            send_btn = page.locator(
                "button[aria-label*='Send']:visible, "
                "button:has-text('Send'):visible"
            ).first
            try:
                send_btn.click(timeout=5_000)
                return "pending"
            except Exception as exc:
                print(f"[outreach] Plain invite send failed: {exc}")
                return "failed"

        # Fill the note textarea.
        textarea = page.locator("textarea[name='message'], textarea").first
        try:
            textarea.wait_for(state="visible", timeout=5_000)
            textarea.fill(note)
        except Exception as exc:
            print(f"[outreach] Could not fill note: {exc}")
            return "failed"

        self._sleep()

        # Final Send.
        send_btn = page.locator(
            "button[aria-label*='Send']:visible, "
            "button:has-text('Send'):visible"
        ).first
        try:
            send_btn.click(timeout=5_000)
            page.wait_for_timeout(random.uniform(1500, 2500))
            return "sent_note"
        except Exception as exc:
            print(f"[outreach] Final Send click failed: {exc}")
            return "failed"

    def _send_direct_message(self, note: str) -> str:
        """Already connected: use the message composer. Click-only send."""

        page = self.page

        try:
            message_btn = page.locator(
                "button[aria-label*='Message']:visible, "
                "a[aria-label*='Message']:visible, "
                "button:has-text('Message'):visible"
            ).first
            message_btn.click(timeout=5_000)
            page.wait_for_timeout(random.uniform(1000, 2000))
        except Exception as exc:
            print(f"[outreach] Message entry point not found: {exc}")
            return "skipped"

        composer = page.locator(
            "div[role='textbox'][contenteditable='true']:visible"
        ).first
        try:
            composer.wait_for(state="visible", timeout=8_000)
            composer.click()
            composer.type(note, delay=random.uniform(20, 60))
        except Exception as exc:
            print(f"[outreach] Message composer not usable: {exc}")
            return "failed"

        self._sleep()

        try:
            send_btn = page.locator(
                "button[aria-label*='Send']:visible"
            ).first
            send_btn.click(timeout=5_000)
            page.wait_for_timeout(random.uniform(1500, 2500))
            return "sent_message"
        except Exception as exc:
            print(f"[outreach] Message send button failed: {exc}")
            return "failed"

    def send_connection_with_note(self, person: dict, company: str, role: str) -> str:

        profile_url = person.get("profile_url", "")

        if not profile_url:
            print("[outreach] No profile_url on person; skipping.")
            return "skipped"

        if self._messages_sent >= self.max_messages_per_run:
            print("[outreach] Per-run message limit reached; skipping.")
            return "skipped"

        print(f"[outreach] Opening profile: {person.get('name')} — {profile_url}")

        try:
            self.page.goto(profile_url, wait_until="domcontentloaded", timeout=30_000)
            self._check_challenge()
            self.page.wait_for_timeout(random.uniform(1500, 3000))
        except RuntimeError:
            raise
        except Exception as exc:
            print(f"[outreach] Profile navigation failed: {exc}")
            return "failed"

        note = self._render_note(person, company, role)

        status = "skipped"

        # ==== Path 1: Connect (with note) ====

        connect_el = self._find_connect_button()

        if connect_el is not None:
            try:
                connect_el.click(timeout=5_000)
                self.page.wait_for_timeout(random.uniform(1000, 2000))
                status = self._send_invite_with_note(note)
            except Exception as exc:
                print(f"[outreach] Connect flow failed: {exc}")
                status = "failed"
        else:
            # ==== Path 2: Already connected -> direct message ====
            print("[outreach] No Connect button; trying direct message.")
            status = self._send_direct_message(note)

        self._messages_sent += 1
        self.logger.record(
            profile_url=profile_url,
            name=person.get("name", ""),
            company=company,
            status=status,
        )

        print(f"[outreach] Result for {person.get('name')}: {status}")

        self._sleep()

        return status

    # ==== Runner ====

    def run(
        self,
        companies: list[str],
        role: str = "",
        roles_hint: list[str] = ["recruiter", "talent acquisition", "hr manager"],
    ) -> dict:

        by_status: dict[str, int] = {}
        contacted = 0

        for company in companies:

            if contacted >= self.max_messages_per_run:
                print("[outreach] Max messages per run reached; stopping.")
                break

            print(f"\n[outreach] ==== Company: {company} ====")

            for hint in roles_hint:

                if contacted >= self.max_messages_per_run:
                    break

                try:
                    people = self.search_hr(
                        company=company,
                        role_hint=hint,
                        max_results=5,
                    )
                except RuntimeError:
                    raise
                except Exception as exc:
                    print(f"[outreach] search_hr error: {exc}")
                    continue

                self._sleep()

                for person in people:

                    if contacted >= self.max_messages_per_run:
                        break

                    if self.logger.already_contacted(person["profile_url"]):
                        print(
                            f"[outreach] Skipping (already contacted): "
                            f"{person['name']}"
                        )
                        continue

                    try:
                        status = self.send_connection_with_note(
                            person=person,
                            company=company,
                            role=role,
                        )
                    except RuntimeError:
                        raise
                    except Exception as exc:
                        print(f"[outreach] Outreach attempt failed: {exc}")
                        status = "failed"

                    by_status[status] = by_status.get(status, 0) + 1

                    if status in SUCCESS_STATUSES:
                        contacted += 1

        print(f"[outreach] Run summary: contacted={contacted} by_status={by_status}")

        return {
            "contacted": contacted,
            "by_status": by_status,
        }
