"""One-shot daily monitor run.

Flow:
    sync registry <- config/career_pages.txt
    visit every enabled page (health + postings)
    diff postings against SQLite snapshot -> new openings
    apply to new openings (caps, remote-only gate, already-applied skip)
    write JSON report under data/reports/

Designed to be invoked once per day by main.py --monitor (systemd timer,
cron, or manually).
"""

from __future__ import annotations

import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path

from apps.jobboards.boards.base import BoardContext
from apps.authagent.auth import LinkedInAuth
from apps.jobboards.career_pages import CareerPageAgent
from apps.applications.sqlite_logger import AppliedJobsLogger
from apps.jobboards.page_monitor import PageMonitor, sync_store_from_file
from apps.jobboards.page_store import DEFAULT_DB_PATH, PagesStore
from apps.jobboards.remote_filter import RemoteOnlyRejection, check_job_remote
from apps.core.queue_health import get_queue_health_tracker

CONFIG_DIR = Path("config")
DEFAULT_PAGES_PATH = CONFIG_DIR / "career_pages.txt"
REPORT_DIR = Path("data/reports")


def _load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[daily] could not read {path}: {exc}")
        sys.exit(1)


def run_daily_monitor(
    *,
    headless: bool = False,
    scan_only: bool = False,
    limit_pages: int | None = None,
    only_urls: list[str] | None = None,
    max_applications: int | None = None,
) -> dict:
    """Run one monitoring cycle. Returns the report dict."""

    profile = _load_json(CONFIG_DIR / "profile.json")
    search_config = _load_json(CONFIG_DIR / "search_config.json")

    only_unseen = bool(search_config.get("only_unseen_jobs", True))
    skip_processed = bool(search_config.get("skip_processed_jobs", True))
    if only_unseen:
        print("[daily] only_unseen_jobs=ON: skipping any seen job_id")

    cap = (
        max_applications
        if max_applications is not None
        else search_config.get("max_applications_per_run", 5)
    )
    auto_submit = search_config.get("auto_submit", False)

    auth = LinkedInAuth(headless=headless)
    store = PagesStore(DEFAULT_DB_PATH)

    report: dict = {
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "scan_only": scan_only,
        "registry_sync": {},
        "scan": {},
        "applications": [],
        "applied": 0,
        "cap": cap,
    }

    try:
        auth.start()

        ctx = BoardContext(
            context=auth.context,
            profile=profile,
            headless=headless,
            auto_submit=auto_submit and not scan_only,
            max_agent_steps=search_config.get(
                "max_agent_steps_per_job", 15
            ),
        )

        agent = CareerPageAgent(
            ctx=ctx,
            keywords=search_config.get("keywords", []),
            location=search_config.get("location"),
        )

        report["registry_sync"] = sync_store_from_file(
            store,
            DEFAULT_PAGES_PATH,
            agent,
        )

        monitor = PageMonitor(ctx=ctx, store=store, agent=agent)
        summary = monitor.scan(
            limit_pages=limit_pages,
            only_urls=only_urls,
        )
        report["scan"] = summary.to_dict()

        print(
            f"\n[daily] scan done: pages={summary.pages_checked} "
            f"jobs_seen={summary.total_jobs_seen} "
            f"new_openings={len(summary.new_jobs)}"
        )

        if not scan_only and summary.new_jobs:

            logger = AppliedJobsLogger()
            applied = 0
            queue_tracker = get_queue_health_tracker()

            for key, job in summary.new_jobs:

                if cap and applied >= cap:
                    print(f"[daily] application cap ({cap}) reached.")
                    break

                if skip_processed and logger.already_processed(
                    job.job_id, only_unseen=only_unseen
                ):
                    continue

                queue_tracker.mark_queued()
                queue_tracker.mark_started()

                try:
                    check_job_remote(
                        title=job.title,
                        location=getattr(job, "location", ""),
                        source="career_monitor",
                        enabled=search_config.get("remote_only", True),
                    )
                except RemoteOnlyRejection as rejection:
                    print(f"[daily] REJECTED: {rejection}")
                    queue_tracker.record_result("rejected_non_remote")
                    outcome = {
                        "job_id": job.job_id,
                        "title": job.title,
                        "company": job.company,
                        "url": job.url,
                        "status": "rejected_non_remote",
                        "note": str(rejection),
                    }
                    report["applications"].append(outcome)
                    store.mark_applied(key, outcome["status"])
                    logger.record(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        status=outcome["status"],
                        note=outcome["note"],
                        application_type="career_monitor",
                        application_url=job.url,
                    )
                    continue

                print(f"[daily] NEW opening: {job.title} @ {job.company}")

                try:
                    result = agent.apply_to_job(job)
                    status, note = result.status, result.note
                except Exception as exc:
                    status, note = "failed", f"{type(exc).__name__}: {exc}"

                queue_tracker.record_result(status)

                print(f"[daily] Result: {status} | {note}")

                report["applications"].append(
                    {
                        "job_id": job.job_id,
                        "title": job.title,
                        "company": job.company,
                        "url": job.url,
                        "status": status,
                        "note": note,
                    }
                )
                store.mark_applied(key, status)
                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status=status,
                    note=note,
                    application_type="career_monitor",
                    application_url=job.url,
                )

                if status == "applied":
                    applied += 1

                time.sleep(random.uniform(2.0, 5.0))

            report["applied"] = applied

    finally:
        try:
            auth.stop()
        except Exception:
            pass
        store.close()

    report["finished_at"] = datetime.now().isoformat(timespec="seconds")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = REPORT_DIR / f"monitor_{stamp}.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    report["report_path"] = str(report_path)

    print(f"[daily] report saved: {report_path}")
    return report
