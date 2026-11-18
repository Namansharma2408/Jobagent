"""Bounded live dry-run: fill+validate one Easy Apply form, never submit."""

import json
import sys

from apps.applications.application import DeterministicApplicationAgent
from apps.applications.easy_apply import get_open_dialog
from apps.jobboards.search import JobCard
from apps.browser import manager

JOB_ID = sys.argv[1] if len(sys.argv) > 1 else "4461161269"
TITLE = sys.argv[2] if len(sys.argv) > 2 else "Software Engineer"
COMPANY = sys.argv[3] if len(sys.argv) > 3 else "Appinventiv"

profile = json.loads(open("config/profile.json").read())

with manager.mandatory_browser_context(headless=True) as ctx:
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    agent = DeterministicApplicationAgent(
        page=page, profile=profile, auto_submit=False, max_steps=15
    )
    job = JobCard(
        job_id=JOB_ID,
        title=TITLE,
        company=COMPANY,
        url=f"https://www.linkedin.com/jobs/view/{JOB_ID}/",
        search_keyword="dry-run",
        location="India (Remote)",
    )
    result = agent.run(job)
    print(f"DRYRUN_FINAL: {result.status} | {result.note[:200]}")

    # Cleanup: discard any open application dialog so no draft lingers.
    dialog = get_open_dialog(page)
    if dialog is not None:
        print("DRYRUN_CLEANUP: dialog open, dismissing...")
        dismissed = False
        for name in ("Dismiss", "Close"):
            try:
                btn = dialog.get_by_role("button", name=name, exact=True)
                if btn.count() > 0 and btn.first.is_visible():
                    btn.first.click(timeout=5000)
                    dismissed = True
                    break
            except Exception:
                continue
        page.wait_for_timeout(1200)
        # Confirm discard if LinkedIn asks.
        try:
            for name in ("Discard", "Yes, discard"):
                btn = page.get_by_role("button", name=name, exact=True)
                if btn.count() > 0 and btn.first.is_visible():
                    btn.first.click(timeout=5000)
                    print(f"DRYRUN_CLEANUP: clicked {name}")
                    break
        except Exception as exc:
            print(f"DRYRUN_CLEANUP: discard confirm issue: {exc}")
        page.wait_for_timeout(1200)
        print(
            "DRYRUN_CLEANUP: dialog still open =",
            get_open_dialog(page) is not None,
        )
    else:
        print("DRYRUN_CLEANUP: no dialog open, nothing to discard")

print("DRYRUN_DONE")