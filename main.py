from __future__ import annotations
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")
import django
django.setup()
import argparse
import json
import random
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from typing import TYPE_CHECKING, cast

from dotenv import load_dotenv

from apps.authagent.auth import LinkedInAuth

from apps.authagent.auth_universal import UniversalAuth

from apps.jobboards.boards.base import (
    BoardContext,
    board_config_overrides,
    get_board,
)

from apps.jobboards.boards.indeed import (
    IndeedBrowserClosed,
    IndeedSessionBlocked,
)

import apps.jobboards.boards.linkedin_board  # noqa: F401
import apps.jobboards.boards.glassdoor  # noqa: F401
import apps.jobboards.boards.indeed  # noqa: F401
import apps.jobboards.boards.wellfound  # noqa: F401
import apps.jobboards.boards.ats_board  # noqa: F401
import apps.jobboards.boards.naukri  # noqa: F401

from apps.jobboards.career_pages import CareerPageAgent

from apps.applications.sqlite_logger import AppliedJobsLogger

from apps.outreach.linkedin_hr import LinkedInHROutreacher

from apps.jobboards.remote_filter import (
    RemoteOnlyRejection,
    authorized_work_countries,
    check_job_remote,
    extract_remote_region,
    remote_region_is_eligible,
    remote_only_enabled,
)
from apps.jobboards.rate_limit import SourceRateLimiter, SourceRateLimited

from apps.core.queue_health import get_queue_health_tracker
from apps.core.resource_monitor import get_resource_monitor
from apps.configs.services import (
    get_search_config,
    validate_search_config,
    get_career_pages,
    record_keyword_result,
)

load_dotenv()


def parse_args():

    parser = argparse.ArgumentParser(
        description=(
            "Multi-board job application "
            "agent: LinkedIn, Glassdoor, "
            "Indeed, Wellfound, career "
            "pages, and HR outreach."
        )
    )

    parser.add_argument(
        "--headless",
        action="store_true",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help=(
            "Max applications for this run. "
            "0 removes the attempt and confirmed-success caps; "
            "configured discovery budgets and source backoff still apply. "
            "Defaults to max_attempts_per_run."
        ),
    )

    parser.add_argument(
        "--boards",
        type=str,
        default=None,
        help=(
            "Comma-separated boards: "
            "linkedin,glassdoor,indeed,"
            "wellfound,ats"
        ),
    )

    parser.add_argument(
        "--career-pages",
        action="store_true",
        help=(
            "Also apply directly on "
            "company career pages from "
            "config/career_pages.txt"
        ),
    )

    parser.add_argument(
        "--career-url",
        type=str,
        default=None,
        help=(
            "Apply only on this single "
            "career page URL (implies "
            "--career-pages)"
        ),
    )

    parser.add_argument(
        "--outreach",
        action="store_true",
        help=(
            "Search HR/recruiters on "
            "LinkedIn and message them"
        ),
    )

    parser.add_argument(
        "--people-outreach",
        action="store_true",
        help=(
            "Run only the isolated company People-page workflow using "
            "config/people_campaign.yaml"
        ),
    )

    parser.add_argument(
        "--people-queue-status",
        action="store_true",
        help="Show queue status and outstanding counts",
    )

    parser.add_argument(
        "--people-queue-list",
        type=str,
        default=None,
        help="List candidates filtered by queue state "
        "(queued, in_review, ready_for_manual_outreach, "
        "manual_action_required, resolved, skipped, blocked, error)",
    )

    parser.add_argument(
        "--people-gate-check",
        action="store_true",
        help="Check whether a new exploration run is permitted",
    )

    parser.add_argument(
        "--people-queue-resume",
        action="store_true",
        help="Resume queue review and resolution",
    )

    parser.add_argument(
        "--people-queue-batch-size",
        type=int,
        default=25,
        help="Candidates per batch for --people-queue-resume (default: 25)",
    )

    parser.add_argument(
        "--people-queue-limit",
        type=int,
        default=None,
        help="Max candidates to process for --people-queue-resume "
        "(default: all outstanding)",
    )

    parser.add_argument(
        "--people-review",
        type=str,
        default=None,
        nargs="?",
        const="outstanding",
        metavar="STATE",
        help="List candidates for manual review (default: all outstanding; "
        "or a single queue state)",
    )

    parser.add_argument(
        "--people-resolve",
        type=str,
        default=None,
        metavar="PROFILE_URL",
        help="Mark one in-review candidate resolved (requires --people-reason)",
    )

    parser.add_argument(
        "--people-skip",
        type=str,
        default=None,
        metavar="PROFILE_URL",
        help="Mark one in-review candidate skipped (requires --people-reason)",
    )

    parser.add_argument(
        "--people-reason",
        type=str,
        default=None,
        help="Explicit human reason for --people-resolve/--people-skip",
    )

    parser.add_argument(
        "--people-reconcile",
        action="store_true",
        help="Generate a read-only reconciliation report for the most recent run",
    )

    parser.add_argument(
        "--auto-submit",
        action="store_true",
        help=(
            "Actually submit applications. "
            "Keep disabled while testing."
        ),
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Force dry-run mode. For job workflows, fill and validate but "
            "never submit; for People Outreach, inspect but never connect. "
            "Overrides configured auto-submit/dry-run settings."
        ),
    )

    parser.add_argument(
        "--auth-login",
        type=str,
        default=None,
        metavar="URL",
        help=(
            "Log in on ANY website using "
            "EMAIL/PASSWORD from .env. "
            "Standalone mode; skips job runs."
        ),
    )

    parser.add_argument(
        "--auth-signup",
        type=str,
        default=None,
        metavar="URL",
        help=(
            "Sign up on ANY website using "
            "EMAIL/PASSWORD from .env and "
            "name fields from profile.json."
        ),
    )

    parser.add_argument(
        "--auth-site",
        type=str,
        default=None,
        metavar="NAME",
        help=(
            "Site token for credential "
            "overrides (e.g. linkedin reads "
            "LINKEDIN_EMAIL/LINKEDIN_PASSWORD "
            "before falling back to EMAIL)."
        ),
    )

    parser.add_argument(
        "--monitor",
        action="store_true",
        help=(
            "Daily monitoring mode: scan all "
            "career pages, detect new openings "
            "and apply to them."
        ),
    )

    parser.add_argument(
        "--scan-only",
        action="store_true",
        help=(
            "With --monitor: detect new "
            "openings but never apply."
        ),
    )

    parser.add_argument(
        "--limit-pages",
        type=int,
        default=None,
        help=(
            "With --monitor: only scan the "
            "first N career pages."
        ),
    )

    parser.add_argument(
        "--only-unseen",
        action="store_true",
        default=None,
        help=(
            "Only attempt jobs never seen before "
            "(skip ANY recorded job_id). Overrides "
            "only_unseen_jobs in config."
        ),
    )

    parser.add_argument(
        "--discover-only",
        action="store_true",
        help=(
            "Discovery-only run: search and record jobs "
            "(status 'discovered') but NEVER apply. "
            "Cannot be combined with --auto-submit."
        ),
    )

    parser.add_argument(
        "--enrich",
        action="store_true",
        help=(
            "With --discover-only: also open each discovered "
            "listing's detail page to extract the full description."
        ),
    )

    parser.add_argument(
        "--browser-login",
        action="store_true",
        help=(
            "Open the dedicated browser profile in a visible window so "
            "you can sign in manually. No credential is read, typed or "
            "stored by this command."
        ),
    )

    parser.add_argument(
        "--discovery-browser-login",
        action="store_true",
        help="Compatibility alias for --browser-login (shared profile).",
    )

    parser.add_argument(
        "--browser-profile-status",
        action="store_true",
        help=(
            "Print the configured browser profile (user-data root, "
            "profile directory, executable, lock state) and exit."
        ),
    )

    parser.add_argument(
        "--attach-cdp",
        default="",
        metavar="URL",
        help=(
            "Drive a browser you opened yourself (e.g. "
            "http://127.0.0.1:9222). You sign in and resolve any "
            "challenge by hand in that window; the agent uses the same "
            "browser. The dedicated profile is verified before the "
            "attach, and your everyday Chrome is refused."
        ),
    )

    parser.add_argument(
        "--allow-retry",
        action="store_true",
        default=None,
        help=(
            "Retry jobs stuck in needs_review/failed. "
            "Overrides only_unseen_jobs in config."
        ),
    )

    parser.add_argument(
        "--wellfound-dom",
        type=str,
        default=None,
        metavar="PATH",
        help=(
            "Run the offline Wellfound DOM bulk flow over a saved "
            "listings HTML file."
        ),
    )

    parser.add_argument(
        "--wellfound-detail",
        type=str,
        default=None,
        metavar="PATH",
        help=(
            "Saved Wellfound job-detail HTML file used for "
            "descriptions/questions."
        ),
    )

    parser.add_argument(
        "--wellfound-mode",
        type=str,
        default="dry_run",
        choices=("dry_run", "review", "submit"),
        help=(
            "Wellfound DOM mode: dry_run fills/validates only "
            "(default), review queues manual review, submit submits."
        ),
    )

    parser.add_argument(
        "--wellfound-batch-size",
        type=int,
        default=10,
        help="Wellfound DOM listings per batch (default: 10).",
    )

    parser.add_argument(
        "--wellfound-limit",
        type=int,
        default=None,
        help="Max Wellfound DOM listings to process (default: all).",
    )

    parser.add_argument(
        "--wellfound-min-score",
        type=float,
        default=0.0,
        help="Minimum listing score to attempt (default: 0.0).",
    )

    parser.add_argument(
        "--wellfound-allow-partial",
        action="store_true",
        help=(
            "Allow Wellfound DOM jobs whose full description could not be "
            "extracted to proceed (default: deferred)."
        ),
    )

    parser.add_argument(
        "--wellfound-answers",
        action="store_true",
        help=(
            "Generate grounded application answers (OpenRouter) for "
            "each eligible Wellfound DOM job without submitting."
        ),
    )

    args = parser.parse_args()

    if args.auth_login and args.auth_signup:

        parser.error(
            "--auth-login and --auth-signup "
            "are mutually exclusive."
        )

    if args.people_outreach:
        conflicts = []
        if args.outreach:
            conflicts.append("--outreach")
        if args.career_pages or args.career_url:
            conflicts.append("--career-pages/--career-url")
        if args.monitor:
            conflicts.append("--monitor")
        if args.auth_login or args.auth_signup:
            conflicts.append("--auth-login/--auth-signup")
        if args.auto_submit:
            conflicts.append("--auto-submit")
        if args.boards is not None:
            conflicts.append("--boards")
        if args.limit is not None:
            conflicts.append("--limit")
        if args.only_unseen is not None:
            conflicts.append("--only-unseen")
        if args.allow_retry is not None:
            conflicts.append("--allow-retry")
        if args.scan_only or args.limit_pages is not None:
            conflicts.append("--scan-only/--limit-pages")
        if conflicts:
            parser.error(
                "--people-outreach is an isolated command and cannot be "
                "combined with " + ", ".join(conflicts)
            )

    if args.limit is not None and args.limit < 0:

        parser.error(
            "--limit must be 0 (unlimited) "
            "or a positive number, got: "
            f"{args.limit}"
        )

    if args.enrich and not args.discover_only:

        parser.error(
            "--enrich requires --discover-only "
            "(enrichment only records listings; "
            "it never applies)."
        )

    if args.discover_only and args.auto_submit:

        parser.error(
            "--discover-only never applies: "
            "drop --auto-submit."
        )

    return args


def _limit_reached(
    applied: int,
    cap: int | None,
) -> bool:
    """
    cap of 0 (or None) means unlimited.
    """

    if not cap:
        return False

    return applied >= cap

def load_json(path: Path) -> dict:
    """Load a JSON object from disk."""
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"JSON file not found: {path}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Invalid JSON in {path}: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise RuntimeError(
            f"Expected JSON object in {path}"
        )

    return data


def _resolve_auto_submit(args, search_config: dict) -> bool:
    """Decide whether final submission is permitted.

    --dry-run always wins: it forces dry-run mode even when
    --auto-submit or search_config auto_submit request submission.
    """
    if getattr(args, "dry_run", False):
        return False

    return bool(
        getattr(args, "auto_submit", False)
        or search_config.get(
            "auto_submit",
            False,
        )
    )


def _drop_blocked_boards(board_names: list[str]) -> list[str]:
    """Remove boards whose live flow is not authorized (currently: indeed).

    Fail-closed by default. When the operator explicitly enables
    ``JOBAGENT_INDEED_AUTHORIZED_BROWSER``, Indeed is treated as a
    runnable board for human-supervised browser discovery only; apply
    remains separately guarded.
    """
    if "indeed" not in board_names:
        return board_names
    import apps.jobboards.boards.indeed as indeed_module

    if indeed_module.indeed_authorized_browser_enabled():
        print(
            "[main] Board 'indeed' authorized browser mode is ENABLED "
            "(human-supervised discovery; no automated submission — "
            "submission needs a separate switch that is not set)."
        )
        return board_names
    print(
        f"[main] Board 'indeed' is disabled and will be skipped. "
        f"{indeed_module.INDEED_BLOCKED_MESSAGE}"
    )
    return [name for name in board_names if name != "indeed"]


def _filter_stream_kwargs(
    board,
    kwargs: dict,
) -> dict:
    """Pass only the stream_jobs params a board actually accepts.

    Boards evolve independently; without this, a LinkedIn-only
    parameter (e.g. experience_levels) crashes other boards with
    TypeError and kills multi-board runs.
    """
    try:
        import inspect

        params = inspect.signature(board.stream_jobs).parameters
    except (TypeError, ValueError):
        return kwargs
    if any(
        param.kind == inspect.Parameter.VAR_KEYWORD
        for param in params.values()
    ):
        return kwargs
    return {
        key: value
        for key, value in kwargs.items()
        if key in params
    }


def _stream_board_jobs(board, kwargs: dict, board_name: str):
    """Stream a board's jobs over its configured location dimensions.

    LinkedIn's search adapter consumes the full matrix internally so its
    query scheduler can rotate across pairs. Legacy adapters accept a single
    role and location, so dispatch each pair under the same bounded budget.
    """
    if board_name == "linkedin":
        yield from board.stream_jobs(**kwargs)
        return

    locations = kwargs.get("locations") or [kwargs.get("location", "")]
    keywords = kwargs.get("keywords") or []
    budget = kwargs.get("max_search_combinations_per_run")
    search_pairs = [
        (keyword, search_location)
        for keyword in keywords
        for search_location in locations
    ]
    if isinstance(budget, int) and budget > 0:
        search_pairs = search_pairs[:budget]

    for keyword, search_location in search_pairs:
        local_kwargs = dict(kwargs)
        local_kwargs.pop("locations", None)
        local_kwargs.pop("max_search_combinations_per_run", None)
        local_kwargs["keywords"] = [keyword]
        local_kwargs["location"] = search_location
        yield from board.stream_jobs(
            **_filter_stream_kwargs(board, local_kwargs)
        )


def run_board(
    board_name: str,
    ctx: BoardContext,
    search_config: dict,
    logger: AppliedJobsLogger,
    max_applications: int | None = None,
    target_confirmed: int | None = None,
    max_attempts: int | None = None,
    confirmed_count: int = 0,
    attempted_count: int = 0,
) -> int | tuple[int, int]:

    backward_compat = (
        max_applications is not None
        and target_confirmed is None
        and max_attempts is None
    )

    if backward_compat:
        max_attempts = max_applications
        target_confirmed = max_applications
    elif target_confirmed is None:
        target_confirmed = search_config.get(
            "target_confirmed_applications",
            10,
        )

    if max_attempts is None:
        max_attempts = search_config.get(
            "max_attempts_per_run",
            15,
        )

    board = get_board(board_name)(ctx)

    applied_this_run = 0
    attempted_jobs_this_run = 0
    confirmed_this_run = 0
    discovered = 0
    skipped_seen = 0
    status_counts: dict[str, int] = {}
    company_counts: dict[str, int] = {}
    application_durations: list[float] = []
    started_at = time.monotonic()

    # Unseen-only gate: when True, ANY recorded job_id (any status:
    # applied, failed, needs_review, ...) is skipped so each run
    # fills only fresh jobs instead of re-sticking on 1-2 poison jobs.
    only_unseen = bool(search_config.get("only_unseen_jobs", True))
    skip_processed = bool(search_config.get("skip_processed_jobs", True))
    remote_only = bool(
        search_config.get("remote_only", remote_only_enabled())
    )

    if only_unseen:
        print("[main] only_unseen_jobs=ON: skipping any seen job_id")
    else:
        print(
            "[main] only_unseen_jobs=OFF: retrying "
            "needs_review/failed jobs"
        )

    queue_tracker = get_queue_health_tracker()

    def _tally(status: str, company: str = "") -> None:
        status_counts[status] = status_counts.get(status, 0) + 1

        if company:
            key = " ".join(
                str(company).split()
            ).lower()[:120]

            if key:
                company_counts[key] = (
                    company_counts.get(key, 0) + 1
                )

        queue_tracker.record_result(status)

    try:
        source_limiter = SourceRateLimiter(
            board_name,
            db_path=logger.sqlite_logger.db_path,
        )
        # The source may be paused (a refusal recorded on an earlier run).
        # Refuse before ANY request is made.
        source_limiter.ensure_available()
        board.login()
        if board_name != "linkedin" and board.page is not None and hasattr(
            board.page, "on"
        ):
            def _record_board_429(response) -> None:
                if getattr(response, "status", None) != 429:
                    return
                headers = getattr(response, "headers", {}) or {}
                retry_after = next(
                    (
                        value
                        for key, value in headers.items()
                        if str(key).lower() == "retry-after"
                    ),
                    None,
                )
                source_limiter.record_response(429, retry_after)

            board.page.on("response", _record_board_429)

        from apps.jobboards.search import KeywordScheduler

        keyword_scheduler = KeywordScheduler.load()
        locations = search_config.get("locations") or [
            search_config.get("location", "")
        ]
        board_cfg = board_config_overrides(search_config, board_name)

        stream_kwargs = _filter_stream_kwargs(
            board,
            {
                "keywords": board_cfg.get(
                    "keywords", search_config["keywords"]
                ),
                "location": board_cfg.get(
                    "location", search_config["location"]
                ),
                "locations": board_cfg.get("locations", locations),
                "job_types": search_config.get(
                    "job_types",
                    [],
                ),
                "min_salary": search_config.get(
                    "min_salary",
                    0,
                ),
                "max_pages_per_keyword": board_cfg.get(
                    "max_pages_per_keyword",
                    search_config.get(
                        "max_pages_per_keyword",
                        1,
                    ),
                ),
                "remote_only": search_config.get(
                    "remote_only",
                    remote_only,
                ),
                "experience_levels": search_config.get(
                    "experience_levels",
                    None,
                ),
                "date_posted": search_config.get(
                    "date_posted",
                    None,
                ),
                "workplace_types": search_config.get(
                    "workplace_types",
                    None,
                ),
                "industries": search_config.get(
                    "industries",
                    None,
                ),
                "easy_apply_only": search_config.get(
                    "easy_apply_only",
                    True,
                ),
                "max_jobs_per_company": search_config.get(
                    "max_jobs_per_company",
                    None,
                ),
                "max_jobs_to_discover": search_config.get(
                    "max_jobs_to_discover",
                    None,
                ),
                "max_search_combinations_per_run": search_config.get(
                    "max_search_combinations_per_run",
                    40,
                ),
                "keyword_scheduler": keyword_scheduler,
            },
        )
        if board_name == "linkedin":
            stream_kwargs["rate_limiter"] = source_limiter

        for job in _stream_board_jobs(
            board,
            stream_kwargs,
            board_name,
        ):
            discovered += 1
            source_limiter.ensure_available()

            if (
                max_attempts is not None
                and attempted_count + attempted_jobs_this_run >= max_attempts
            ):
                print(
                    f"[main] {board_name}: "
                    "max attempts reached."
                )
                break

            if (
                target_confirmed is not None
                and target_confirmed > 0
                and confirmed_count + confirmed_this_run
                >= target_confirmed
            ):
                print(
                    f"[main] {board_name}: "
                    "target confirmed reached."
                )
                break

            if not skip_processed:
                pass  # config allows re-attempting everything
            elif logger.already_processed(
                job.job_id, only_unseen=only_unseen
            ):
                skipped_seen += 1
                if only_unseen:
                    print(
                        f"[main] Already seen (any status), "
                        f"skipping unseen-only: {job.title} "
                        f"[{job.job_id}]"
                    )
                else:
                    print(
                        f"[main] Already processed: "
                        f"{job.title}"
                    )
                continue

            queue_tracker.mark_queued()
            queue_tracker.mark_started()

            print(
                f"\n[main] {board_name} job: "
                f"{job.title}"
            )

            remote, remote_region = extract_remote_region(
                getattr(job, "title", ""),
                getattr(job, "location", ""),
            )
            remote = bool(getattr(job, "remote", False) or remote)
            remote_region = (
                getattr(job, "remote_region", "")
                or remote_region
            )
            job.remote = remote
            job.remote_region = remote_region

            # Only enforce the remote gate when the Admin config
            # explicitly enables remote_only.
            if remote_only:
                try:
                    check_job_remote(
                        title=getattr(
                            job,
                            "title",
                            "",
                        ),
                        location=getattr(
                            job,
                            "location",
                            "",
                        ),
                        source=board_name,
                        enabled=remote_only,
                    )

                except RemoteOnlyRejection as rejection:
                    print(
                        f"[main] REJECTED: "
                        f"{rejection}"
                    )

                    logger.record(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        status="rejected_non_remote",
                        note=str(rejection),
                        application_type=board_name,
                        application_url=job.url,
                        search_keyword=getattr(
                            job,
                            "search_keyword",
                            "",
                        ),
                        location=getattr(
                            job,
                            "location",
                            "",
                        ),
                        salary_text=getattr(
                            job,
                            "salary_text",
                            "",
                        ),
                        remote=remote,
                        remote_region=remote_region,
                    )

                    _tally(
                        "rejected_non_remote",
                        job.company,
                    )

                    continue

                authorized_countries = authorized_work_countries(
                    ctx.profile
                )
                if remote and not remote_region_is_eligible(
                    remote_region, authorized_countries
                ):
                    note = (
                        "Remote eligibility not verified: listing region "
                        f"{remote_region or 'unspecified'!r} does not match "
                        "an explicit candidate work-authorization country."
                    )
                    print(f"[main] SKIPPED: {note}")
                    logger.record(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        status="skipped",
                        note=note,
                        application_type=board_name,
                        application_url=job.url,
                        search_keyword=getattr(job, "search_keyword", ""),
                        location=getattr(job, "location", ""),
                        salary_text=getattr(job, "salary_text", ""),
                        remote=remote,
                        remote_region=remote_region,
                    )
                    _tally("skipped", job.company)
                    continue

            claimed = logger.claim(
                job_id=job.job_id,
                title=job.title,
                company=job.company,
                application_type=board_name,
                application_url=job.url,
                search_keyword=getattr(job, "search_keyword", ""),
                location=getattr(job, "location", ""),
                salary_text=getattr(job, "salary_text", ""),
                remote=remote,
                remote_region=remote_region,
                only_unseen=only_unseen,
            )
            if not claimed:
                skipped_seen += 1
                _tally("duplicate", job.company)
                print(
                    f"[main] Duplicate identity already queued: "
                    f"{job.title} [{job.job_id}]"
                )
                continue

            try:
                source_limiter.before_request()
                logger.mark_processing(job.job_id)
                attempted_jobs_this_run += 1
                application_started_at = time.monotonic()
                try:
                    result = board.apply_to_job(job)
                finally:
                    application_durations.append(
                        time.monotonic() - application_started_at
                    )

                print(
                    f"[main] Result: "
                    f"{result.status} | "
                    f"{result.note}"
                )

                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status=result.status,
                    note=result.note,
                    application_type=board_name,
                    application_url=(
                        result.application_url
                        or job.url
                    ),
                    search_keyword=getattr(
                        job,
                        "search_keyword",
                        "",
                    ),
                    location=getattr(
                        job,
                        "location",
                        "",
                    ),
                    salary_text=getattr(
                        job,
                        "salary_text",
                        "",
                    ),
                    remote=remote,
                    remote_region=remote_region,
                )

                _tally(
                    result.status,
                    job.company,
                )

                applied_this_run += 1

                if result.status == "applied" or getattr(
                    result, "confirmed", False
                ):
                    confirmed_this_run += 1

            except KeyboardInterrupt:
                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status="unknown",
                    note=(
                        "Run interrupted during processing; final submission "
                        "status was not verified."
                    ),
                    application_type=board_name,
                    application_url=job.url,
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                    remote=remote,
                    remote_region=remote_region,
                )
                _tally("unknown", job.company)
                raise

            except Exception as exc:
                print(
                    "[main] Agent error: "
                    f"{type(exc).__name__}: {exc}"
                )

                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status="failed",
                    note=str(exc),
                    application_type=board_name,
                    application_url=job.url,
                    search_keyword=getattr(
                        job,
                        "search_keyword",
                        "",
                    ),
                    location=getattr(
                        job,
                        "location",
                        "",
                    ),
                    salary_text=getattr(
                        job,
                        "salary_text",
                        "",
                    ),
                    remote=remote,
                    remote_region=remote_region,
                )

                _tally(
                    "failed",
                    job.company,
                )

            configured_delay = search_config.get(
                "inter_job_delay_s",
                [2.0, 5.0],
            )
            try:
                delay_min, delay_max = (
                    max(0.0, float(configured_delay[0])),
                    max(0.0, float(configured_delay[1])),
                )
                if delay_max < delay_min:
                    delay_min, delay_max = delay_max, delay_min
            except (TypeError, ValueError, IndexError):
                delay_min, delay_max = 2.0, 5.0

            if (
                max_attempts is None
                or attempted_count + attempted_jobs_this_run < max_attempts
            ) and (
                not target_confirmed
                or confirmed_count + confirmed_this_run < target_confirmed
            ):
                time.sleep(random.uniform(delay_min, delay_max))

    except KeyboardInterrupt:
        raise

    except SourceRateLimited as exc:
        print(f"[main] Pausing {board_name}: {exc}")
        _tally("rate_limited")

    except Exception as exc:
        print(
            f"[main] Board {board_name} failed: "
            f"{type(exc).__name__}: {exc}"
        )

    finally:
        board.stop()

    print(
        f"[main] {board_name} summary: "
        f"discovered={discovered} "
        f"attempted={attempted_jobs_this_run} "
        f"completed_with_result={applied_this_run} "
        f"confirmed={confirmed_this_run} "
        f"statuses={status_counts} "
        f"companies={len(company_counts)} "
        f"skipped_seen={skipped_seen}"
    )
    elapsed_s = max(time.monotonic() - started_at, 0.001)
    submitted_per_hour = confirmed_this_run * 3600 / elapsed_s
    print(
        f"[main] {board_name} throughput: "
        f"elapsed={elapsed_s:.1f}s "
        f"verified_submissions_per_hour={submitted_per_hour:.2f}"
    )
    average_application_s = (
        sum(application_durations) / len(application_durations)
        if application_durations
        else 0.0
    )
    print(
        f"[main] {board_name} timing: "
        f"avg_application_time={average_application_s:.2f}s "
        f"measured_attempts={len(application_durations)}"
    )
    try:
        source_stats = source_limiter.stats()
        print(
            f"[main] {board_name} rate-limit state: "
            f"requests={source_stats['requests']} "
            f"429={source_stats['429_count']} "
            f"backoff_until={source_stats['backoff_until']}"
        )
    except Exception:
        pass

    if company_counts:
        top = sorted(
            company_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:10]

        print(
            f"[main] {board_name} top companies: "
            f"{top}"
        )

    # keyword_scheduler may never have been assigned if board.login()
    # raised (run 32: TargetClosedError -> UnboundLocalError). Guard it.
    try:
        keyword_scheduler
    except NameError:
        keyword_scheduler = None

    if keyword_scheduler is None:
        print("[main] keyword_scheduler unavailable; skipping save")
        if backward_compat:
            return applied_this_run
        return (
            attempted_jobs_this_run,
            confirmed_this_run,
            discovered,
            status_counts,
        )

    keyword_scheduler.save()

    # Phase 2 item 15: keyword-result persistence must never kill the
    # batch. A Django SynchronousOnlyOperation here previously ended
    # 13 runs without END OF BATCH. Log CODE=DB_ASYNC_CONTEXT and
    # continue — job results are already tallied above.
    keyword_results: dict[str, list[int]] = {}
    for query_key, stats in keyword_scheduler.keyword_stats.items():
        if stats.times_used <= 0:
            continue
        # Search scheduling tracks a distinct role × location key. Keep the
        # existing keyword admin table useful by aggregating location runs
        # back under the role keyword.
        keyword = query_key.split("\u241f", 1)[0]
        totals = keyword_results.setdefault(keyword, [0, 0])
        totals[0] += stats.new_jobs
        totals[1] += stats.duplicate_jobs

    for keyword, (new_jobs, duplicate_jobs) in keyword_results.items():
        try:
            record_keyword_result(keyword, new_jobs, duplicate_jobs)
        except Exception as exc:
            print(
                "[main] CODE=DB_ASYNC_CONTEXT "
                f"record_keyword_result failed for {keyword!r}: "
                f"{type(exc).__name__}: {exc}; continuing batch"
            )
            try:
                from apps.observability.code_stats import record as _record

                _record("DB_ASYNC_CONTEXT")
            except Exception:
                pass

    if backward_compat:
        return applied_this_run

    return (
        attempted_jobs_this_run,
        confirmed_this_run,
        discovered,
        status_counts,
    )

def run_career_pages(
    ctx: BoardContext,
    search_config: dict,
    logger: AppliedJobsLogger,
    max_applications: int,
    career_urls: list[str] | None = None,
    only_url: str | None = None,
) -> int:

    agent = CareerPageAgent(
        ctx=ctx,
        keywords=search_config[
            "keywords"
        ],
        location=search_config.get(
            "location",
        ),
    )

    # If career_urls is provided, override the agent's load_pages method
    if career_urls:
        def _load_db_pages() -> list[str]:
            return career_urls

        agent.load_pages = _load_db_pages
    elif only_url:

        original_load = agent.load_pages

        def _load_single() -> list[str]:
            return [
                url for url in original_load()
                if url.rstrip("/") == only_url.rstrip("/")
                or only_url.rstrip("/") in url.rstrip("/")
            ]

        agent.load_pages = _load_single

    applied = 0
    only_unseen = bool(search_config.get("only_unseen_jobs", True))
    skip_processed = bool(search_config.get("skip_processed_jobs", True))
    remote_only = bool(
        search_config.get("remote_only", remote_only_enabled())
    )

    try:

        for job in agent.stream_jobs():

            if _limit_reached(
                applied,
                max_applications,
            ):
                break

            if skip_processed and logger.already_processed(
                job.job_id,
                only_unseen=only_unseen,
            ):
                continue

            print(
                f"\n[main] Career page job: "
                f"{job.title} @ {job.company}"
            )

            # ------------------------------------------------
            # Remote-only gate (defense in depth).
            # ------------------------------------------------

            remote, remote_region = extract_remote_region(
                getattr(job, "title", ""),
                getattr(job, "location", ""),
            )
            remote = bool(getattr(job, "remote", False) or remote)
            remote_region = getattr(job, "remote_region", "") or remote_region
            job.remote = remote
            job.remote_region = remote_region

            try:
                if remote_only:
                    check_job_remote(
                        title=getattr(job, "title", ""),
                        location=getattr(job, "location", ""),
                        source="career_page",
                        enabled=remote_only,
                    )
                    if remote and not remote_region_is_eligible(
                        remote_region,
                        authorized_work_countries(ctx.profile),
                    ):
                        raise RemoteOnlyRejection(
                            "Remote eligibility not verified for region "
                            f"{remote_region or 'unspecified'!r}."
                        )
            except RemoteOnlyRejection as rejection:

                print(
                    f"[main] REJECTED: "
                    f"{rejection}"
                )

                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status="rejected_non_remote",
                    note=str(rejection),
                    application_type="career_page",
                    application_url=job.url,
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                    remote=remote,
                    remote_region=remote_region,
                )

                continue

            if not logger.claim(
                job_id=job.job_id,
                title=job.title,
                company=job.company,
                application_type="career_page",
                application_url=job.url,
                search_keyword=getattr(job, "search_keyword", ""),
                location=getattr(job, "location", ""),
                salary_text=getattr(job, "salary_text", ""),
                remote=remote,
                remote_region=remote_region,
                only_unseen=only_unseen,
            ):
                continue

            try:
                logger.mark_processing(job.job_id)
                result = agent.apply_to_job(job)

                print(
                    f"[main] Result: "
                    f"{result.status} | "
                    f"{result.note}"
                )

                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status=result.status,
                    note=result.note,
                    application_type="career_page",
                    application_url=(
                        result.application_url
                        or job.url
                    ),
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                    remote=remote,
                    remote_region=remote_region,
                )

                if result.status == "applied":
                    applied += 1

            except KeyboardInterrupt:
                raise

            except Exception as exc:

                print(
                    "[main] Career page error: "
                    f"{type(exc).__name__}: {exc}"
                )

                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status="failed",
                    note=str(exc),
                    application_type="career_page",
                    application_url=job.url,
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                    remote=remote,
                    remote_region=remote_region,
                )

    except KeyboardInterrupt:
        raise

    except Exception as exc:

        print(
            f"[main] Career pages failed: "
            f"{type(exc).__name__}: {exc}"
        )

    return applied


def run_browser_profile_status() -> int:
    """Print the configured browser profile and whether it is launchable.

    Read-only: no cookies, tokens or account material are read.
    """
    from apps.browser import manager

    status = manager.browser_profile_status()
    print("[browser] configured profile status")
    print(f"[browser]   configured: {status.configured}")
    print(f"[browser]   user_data_dir: {status.user_data_dir or '-'}")
    print(f"[browser]   profile_directory: {status.profile_directory or '-'}")
    print(f"[browser]   profile_path: {status.profile_path or '-'}")
    print(f"[browser]   executable_path: {status.executable_path or '-'}")
    print(f"[browser]   channel: {status.channel or '-'}")
    print(f"[browser]   exists: {status.exists}")
    print(
        f"[browser]   is_default_chrome_dir: "
        f"{status.is_default_chrome_dir}"
    )
    print(f"[browser]   in_use: {status.in_use}")
    if status.blocker:
        print(f"[browser]   BLOCKED: {status.blocker}")
        return 2
    print("[browser]   launchable: True")
    return 0


def run_browser_login() -> int:
    """Open the configured shared browser profile for manual sign-in.

    This command never reads, types or stores a credential: the operator
    signs in inside the visible browser window. The profile is closed
    only after the operator confirms, so the new session is persisted by
    Chrome itself.
    """
    from apps.browser import manager

    status = manager.browser_profile_status()
    print("[browser] shared profile sign-in")
    print(f"[browser]   profile_path: {status.profile_path or '-'}")
    print(f"[browser]   executable_path: {status.executable_path or '-'}")
    if status.blocker:
        print(f"[browser] BLOCKED: {status.blocker}")
        return 2
    context_factory = manager.manual_signin_context

    print(
        "[browser] opening the configured shared profile in a visible window. "
        "Sign in manually, then return here and press ENTER to close it."
    )
    try:
        with context_factory(headless=False) as context:
            pages = getattr(context, "pages", [])
            page = pages[0] if pages else context.new_page()
            try:
                page.goto(
                    "chrome://version",
                    wait_until="domcontentloaded",
                    timeout=20_000,
                )
            except Exception:
                pass
            try:
                input(
                    "[browser] press ENTER here when you are done "
                    "signing in... "
                )
            except EOFError:
                print("[browser] no interactive input; closing the browser.")
    except Exception as exc:
        print(f"[browser] failed: {type(exc).__name__}: {exc}")
        return 1
    print("[browser] browser closed; the session is persisted by Chrome.")
    return 0


def reconcile_discovery_counts(
    board_counters: dict,
    *,
    discovered: int,
    recorded: int,
    duplicates: int,
    rejected_non_remote: int,
    dropped_by_cap: int,
) -> dict:
    """Check that a discovery run's card accounting adds up.

    Two identities must hold:

    ``cards_parsed``
        ``= cards_duplicate_in_search + cards_rejected_remote
           + cards_below_min_salary + cards_accepted``

    ``cards_accepted``
        ``= jobs_yielded + jobs_dropped_budget`` and
        ``jobs_yielded = discovered + dropped_by_cap``

    A mismatch means a card was lost on the way, so the run is reported
    as *not* reconciled instead of printing numbers that cannot be
    explained.
    """
    counters = dict(board_counters or {})
    parsed = int(counters.get("cards_parsed", 0))
    outcomes = (
        int(counters.get("cards_duplicate_in_search", 0))
        + int(counters.get("cards_rejected_remote", 0))
        + int(counters.get("cards_below_min_salary", 0))
        + int(counters.get("cards_accepted", 0))
    )
    accepted = int(counters.get("cards_accepted", 0))
    yielded = int(counters.get("jobs_yielded", 0))
    dropped_budget = int(counters.get("jobs_dropped_budget", 0))
    return {
        "cards_parsed": parsed,
        "card_outcomes": outcomes,
        "cards_accepted": accepted,
        "jobs_yielded": yielded,
        "jobs_dropped_budget": dropped_budget,
        "discovered": discovered,
        "dropped_by_cap": dropped_by_cap,
        "cards_balanced": parsed == outcomes,
        "accepted_balanced": accepted == yielded + dropped_budget,
        "yielded_balanced": yielded == discovered + dropped_by_cap,
        "balanced": (
            parsed == outcomes
            and accepted == yielded + dropped_budget
            and yielded == discovered + dropped_by_cap
        ),
    }


def run_discovery_only(
    board_name: str,
    search_config: dict,
    *,
    profile: dict,
    headless: bool = False,
    enrich_details: bool = False,
    max_discoveries: int | None = None,
    attach_cdp: str = "",
) -> dict:
    """Discover and persist jobs from one board WITHOUT applying.

    Discovery-only is structurally incapable of submitting an
    application: ``apply_to_job`` is never called and no queue claim
    is taken. Each job is recorded with status ``discovered`` in the
    existing tracking table (dedup via ``ever_seen``), reads its
    originating search keyword, and honors the same remote-eligibility
    gates as the application pipeline.

    ``--allow-retry`` on a later run re-attempts discovered jobs; a
    normal ``only_unseen`` run skips them because they are seen.
    """

    if attach_cdp:
        print(
            "[discover-only] --attach-cdp is disabled; discovery uses the "
            "configured shared profile and cannot attach to an arbitrary CDP browser."
        )
        return 2

    import uuid
    import time as _time

    from apps.authagent.auth import LinkedInAuth

    run_id = f"disc-{uuid.uuid4().hex[:10]}"
    started_at = _time.monotonic()

    logger = AppliedJobsLogger()

    board = get_board(board_name)(
        BoardContext(
            context=None,
            profile=profile,
            search_config=search_config,
            headless=headless,
            auto_submit=False,  # discovery-only never submits
            max_agent_steps=search_config.get(
                "max_agent_steps_per_job", 20
            ),
            dry_run=True,
        )
    )

    # The adapter needs a persistent browser context before login().
    auth = LinkedInAuth(headless=headless, discovery=True)
    #: The operator's own browser, when the run attaches to it instead
    #: of launching a second one.
    attached = None
    stack = ExitStack()

    remote_only = bool(
        search_config.get("remote_only", remote_only_enabled())
    )

    source_limiter = SourceRateLimiter(
        board_name,
        db_path=logger.sqlite_logger.db_path,
    )

    discovered = 0
    recorded = 0
    duplicates = 0
    rejected_non_remote = 0
    enriched = 0
    easy_apply_count = 0
    external_count = 0
    errors = 0
    blocked = ""
    #: Jobs the board yielded but that the run-level cap discarded
    #: (they are neither recorded nor counted as duplicates).
    dropped_by_cap = 0

    try:
        if attach_cdp:
            # The operator opened the browser and signed in (and resolves
            # challenges) by hand. Driving that browser keeps a human in
            # the loop and avoids a second instance on the same profile.
            from apps.browser import manager

            attached = stack.enter_context(
                manager.attach_cdp_context(attach_cdp)
            )
            board.ctx.context = attached
            # The operator is in front of this browser: the board may
            # pause and let them clear a challenge by hand.
            board.ctx.operator_attached = True
            print(
                f"[discover-only] attached to the operator's browser at "
                f"{attach_cdp}"
            )
        else:
            auth.start()
            board.ctx.context = auth.context
        # The source may be paused (a refusal recorded on an earlier run).
        # Refuse before ANY request is made — including the board's own
        # login navigation — so a paused source stays completely quiet.
        source_limiter.ensure_available()
        board.login()

        locations = search_config.get("locations") or [
            search_config.get("location", "")
        ]
        board_cfg = board_config_overrides(search_config, board_name)

        stream_kwargs = _filter_stream_kwargs(
            board,
            {
                "keywords": board_cfg.get(
                    "keywords", search_config["keywords"]
                ),
                "location": board_cfg.get(
                    "location", search_config["location"]
                ),
                "locations": board_cfg.get("locations", locations),
                "job_types": search_config.get("job_types", []),
                "min_salary": search_config.get("min_salary", 0),
                "max_pages_per_keyword": board_cfg.get(
                    "max_pages_per_keyword",
                    search_config.get("max_pages_per_keyword", 1),
                ),
                "remote_only": remote_only,
                "experience_levels": search_config.get(
                    "experience_levels", None
                ),
                "date_posted": search_config.get("date_posted", None),
                "workplace_types": search_config.get(
                    "workplace_types", None
                ),
                "industries": search_config.get("industries", None),
                "easy_apply_only": search_config.get(
                    "easy_apply_only", True
                ),
                "max_jobs_per_company": search_config.get(
                    "max_jobs_per_company", None
                ),
                "max_jobs_to_discover": max_discoveries,
                "max_search_combinations_per_run": search_config.get(
                    "max_search_combinations_per_run", 40
                ),
                # Pacing + optional detail enrichment are shared by the
                # boards that support them; boards with a fixed
                # signature simply drop the keys they do not accept.
                "rate_limiter": source_limiter,
                "enrich_details": enrich_details,
            },
        )

        for job in _stream_board_jobs(
            board,
            stream_kwargs,
            board_name,
        ):
            source_limiter.ensure_available()

            if (
                max_discoveries is not None
                and recorded >= max_discoveries
            ):
                dropped_by_cap += 1
                print(
                    f"[discover-only] Discovery cap reached: "
                    f"{recorded}/{max_discoveries}"
                )
                break

            discovered += 1

            remote, remote_region = extract_remote_region(
                getattr(job, "title", ""),
                getattr(job, "location", ""),
            )
            remote = bool(
                getattr(job, "remote", False) or remote
            )
            remote_region = (
                getattr(job, "remote_region", "") or remote_region
            )
            job.remote = remote
            job.remote_region = remote_region

            if remote_only:
                try:
                    check_job_remote(
                        title=getattr(job, "title", ""),
                        location=getattr(job, "location", ""),
                        source=board_name,
                        enabled=remote_only,
                    )
                except RemoteOnlyRejection as rejection:
                    print(f"[discover-only] REJECTED: {rejection}")
                    rejected_non_remote += 1
                    logger.record(
                        job_id=job.job_id,
                        title=job.title,
                        company=job.company,
                        status="rejected_non_remote",
                        note=str(rejection),
                        application_type=board_name,
                        application_url=job.url,
                        search_keyword=getattr(
                            job, "search_keyword", ""
                        ),
                        location=getattr(job, "location", ""),
                        salary_text=getattr(job, "salary_text", ""),
                        remote=remote,
                        remote_region=remote_region,
                    )
                    continue

            # Never re-record a job already tracked by ANY run.
            if logger.ever_seen(job.job_id):
                duplicates += 1
                # Enrichment may have produced detail fields the stored
                # row does not have yet. Fill ONLY the missing ones —
                # never overwrite an existing value with an empty one.
                if enrich_details and getattr(job, "job_description", ""):
                    try:
                        updated = logger.update_observed_fields(
                            job_id=job.job_id,
                            job_description=getattr(
                                job, "job_description", ""
                            ),
                            company=getattr(job, "company", ""),
                            location=getattr(job, "location", ""),
                            salary_text=getattr(job, "salary_text", ""),
                        )
                        if updated:
                            enriched += 1
                    except Exception as exc:
                        errors += 1
                        print(
                            f"[discover-only] detail update failed for "
                            f"{job.job_id}: {type(exc).__name__}: {exc}"
                        )
                continue

            try:
                logger.record(
                    job_id=job.job_id,
                    title=job.title,
                    company=job.company,
                    status="discovered",
                    note=(
                        "discovery-only run "
                        f"{run_id}; enrich_details="
                        f"{enrich_details}"
                    ),
                    application_type=board_name,
                    application_url=job.url,
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                    remote=remote,
                    remote_region=remote_region,
                    job_description=getattr(job, "job_description", ""),
                )
                recorded += 1

                if getattr(job, "list_easy_apply", False):
                    easy_apply_count += 1
                else:
                    external_count += 1

                if getattr(job, "enriched", False):
                    enriched += 1

                desc_len = len(
                    getattr(job, "job_description", "") or ""
                )
                print(
                    f"[discover-only] recorded: "
                    f"{job.title[:80]} @ {job.company[:40]} "
                    f"[{job.job_id}] "
                    f"easy_apply={bool(getattr(job, 'list_easy_apply', False))} "
                    f"description_chars={desc_len}"
                )

            except Exception as exc:
                errors += 1
                print(
                    f"[discover-only] record failed for "
                    f"{job.job_id}: {type(exc).__name__}: {exc}"
                )

    except KeyboardInterrupt:
        raise

    except SourceRateLimited as limited:
        # The source is paused (HTTP 429 / persistent backoff). This is
        # a state, not a failure: stop this board and report it.
        blocked = "rate_limited"
        print(
            f"[discover-only] {board_name} paused by the source rate "
            f"limiter: {limited}"
        )

    except IndeedSessionBlocked as blocked_exc:
        # The site itself refused the request (checkpoint / access
        # denial). No automated bypass is attempted; the source stops.
        blocked = blocked_exc.state
        print(
            f"[discover-only] {board_name} stopped by the site: "
            f"{blocked_exc.state}: {blocked_exc}"
        )

    except IndeedBrowserClosed as closed_exc:
        # The operator closed the visible browser. Stop instead of
        # retrying against a dead page.
        blocked = "browser_closed"
        print(
            f"[discover-only] {board_name} stopped: {closed_exc}"
        )

    except Exception as exc:
        errors += 1
        print(
            f"[discover-only] {board_name} discovery failed: "
            f"{type(exc).__name__}: {exc}"
        )

    finally:
        try:
            board.stop()
        except Exception:
            pass
        try:
            auth.stop()
        except Exception:
            pass
        try:
            stack.close()
        except Exception:
            pass

    elapsed_s = max(_time.monotonic() - started_at, 0.001)

    # The board's own card accounting (see IndeedBoard.outcome_counters).
    # Every parsed card ends in exactly one outcome, so the arithmetic
    # below must add up; if it does not, the summary says so instead of
    # printing a set of numbers that cannot be reconciled.
    board_counters: dict[str, int] = {}
    try:
        board_counters = dict(board.outcome_counters())
    except Exception:
        board_counters = {}

    # Observed route transitions (home -> search -> detail).
    route_trace: list[dict[str, str]] = []
    try:
        route_trace = list(board.route_trace())
    except Exception:
        route_trace = []

    summary = {
        "run_id": run_id,
        "board": board_name,
        "discovered": discovered,
        "recorded": recorded,
        "duplicates": duplicates,
        "rejected_non_remote": rejected_non_remote,
        "board_rejected": int(getattr(board, "rejected_count", 0) or 0),
        "enriched": enriched,
        "easy_apply": easy_apply_count,
        "external": external_count,
        "errors": errors,
        "blocked": blocked,
        "dropped_by_cap": dropped_by_cap,
        "board_counters": board_counters,
        "route_trace": route_trace,
        "elapsed_s": round(elapsed_s, 2),
    }

    print(
        "\n[discover-only] SUMMARY "
        f"run_id={run_id} board={board_name} "
        f"discovered={discovered} recorded={recorded} "
        f"duplicates={duplicates} "
        f"rejected_non_remote={rejected_non_remote} "
        f"board_rejected={summary['board_rejected']} "
        f"enriched={enriched} easy_apply={easy_apply_count} "
        f"external={external_count} errors={errors} "
        f"blocked={blocked or 'none'} "
        f"elapsed={elapsed_s:.1f}s"
    )

    try:
        source_stats = source_limiter.stats()
        print(
            "[discover-only] rate-limit state: "
            f"requests={source_stats['requests']} "
            f"429={source_stats['429_count']} "
            f"backoff_until={source_stats['backoff_until']}"
        )
    except Exception:
        pass

    if board_counters:
        reconciliation = reconcile_discovery_counts(
            board_counters,
            discovered=discovered,
            recorded=recorded,
            duplicates=duplicates,
            rejected_non_remote=rejected_non_remote,
            dropped_by_cap=dropped_by_cap,
        )
        print(
            "[discover-only] CARDS "
            f"dom_seen={board_counters.get('cards_seen', 0)} "
            f"parsed={reconciliation['cards_parsed']} "
            f"unparsed={board_counters.get('cards_unparsed', 0)} "
            f"= duplicate_in_search="
            f"{board_counters.get('cards_duplicate_in_search', 0)} "
            f"+ rejected_remote="
            f"{board_counters.get('cards_rejected_remote', 0)} "
            f"+ below_min_salary="
            f"{board_counters.get('cards_below_min_salary', 0)} "
            f"+ accepted={reconciliation['cards_accepted']} "
            f"| accepted={reconciliation['cards_accepted']} "
            f"= yielded={reconciliation['jobs_yielded']} "
            f"+ dropped_budget={reconciliation['jobs_dropped_budget']} "
            f"| yielded={reconciliation['jobs_yielded']} "
            f"= discovered={discovered} "
            f"(recorded={recorded} duplicates={duplicates} "
            f"rejected_non_remote={rejected_non_remote}) "
            f"+ dropped_by_cap={dropped_by_cap} "
            f"| pages_rendered={board_counters.get('pages_rendered', 0)} "
            f"pages_empty={board_counters.get('pages_empty', 0)} "
            f"| reconciled={reconciliation['balanced']}"
        )
        summary["reconciliation"] = reconciliation

    if route_trace:
        print(
            f"[discover-only] ROUTES {len(route_trace)} navigation(s): "
            + " | ".join(
                f"{item.get('kind')}:{item.get('landed', '')}"
                for item in route_trace[:12]
            )
            + (" ..." if len(route_trace) > 12 else "")
        )

    return summary


def run_outreach(
    page,
    profile: dict,
    search_config: dict,
) -> None:

    companies = search_config.get(
        "outreach_companies",
        [],
    )

    if not companies:

        print(
            "[main] No outreach_companies "
            "in search_config.json."
        )

        return

    outreacher = LinkedInHROutreacher(
        page=page,
        profile=profile,
        max_messages_per_run=search_config.get(
            "max_outreach_per_run",
            10,
        ),
    )

    summary = outreacher.run(
        companies=companies,
        role=search_config.get(
            "outreach_role",
            "",
        ),
    )

    print(
        f"[main] Outreach summary: {summary}"
    )


def run_people_outreach(page, *, config=None, store=None) -> dict:
    """Run the isolated company People workflow."""
    from apps.outreach.people_config import (
        get_people_campaign_config,
        load_company_urls,
    )
    from apps.outreach.people_workflow import CompanyPeopleWorkflow
    from apps.outreach.people_store import PeopleCandidateStore

    config = config or get_people_campaign_config(refresh=True)

    if not config.enabled:
        print("[people] People Outreach disabled by campaign config.")
        return {
            "companies": [],
            "errors": ["CAMPAIGN_DISABLED"],
            "contacted": 0,
        }

    company_urls = load_company_urls(
        config.company_input_file
    )

    # Apply the campaign limit here as well as inside the workflow.
    # This makes the boundary explicit at the entry point and protects
    # against accidental over-processing if workflow internals change.
    selected_company_urls = company_urls[
        : config.max_companies_per_run
    ]

    print("[people] People Outreach selected")
    print(f"[people] config_file={config.config_path}")
    print(
        f"[people] company_input_file={config.company_input_file}"
    )
    print(
        f"[people] company_input_source={config.company_input_source}"
    )
    print(
        f"[people] input_companies={len(company_urls)}"
    )
    print(
        f"[people] selected_companies={len(selected_company_urls)}"
    )
    print(
        f"[people] max_companies_per_run="
        f"{config.max_companies_per_run} "
        f"({config.max_companies_source})"
    )
    print(
        f"[people] dry_run={config.dry_run} "
        f"({config.dry_run_source})"
    )
    print(
        f"[people] review_mode={config.review_mode} "
        f"({config.review_mode_source})"
    )

    if not company_urls:
        print(
            "[people] Company input file contains no company URLs."
        )
        return {
            "companies": [],
            "errors": ["NO_COMPANIES"],
            "contacted": 0,
        }

    store = store or PeopleCandidateStore()

    workflow = CompanyPeopleWorkflow(
        page=page,
        store=store,
        config=config,
    )

    summary = workflow.run(
        selected_company_urls
    )

    print("[people] Company diagnostic:")
    print(
        "Company | People page | Employees | Targets | "
        "Excluded | Unknown | Errors | Status"
    )

    for company in summary.get("companies", []):
        counts = company.get(
            "classification_counts",
            {},
        )
        employees = company.get(
            "employees",
            [],
        )
        errors = company.get(
            "errors",
            [],
        )

        print(
            f"{company.get('company', '')} | "
            f"{company.get('people_page_url') or '(not reached)'} | "
            f"{company.get('people_discovered', 0)} | "
            f"{len(company.get('ranked', []))} | "
            f"{counts.get('EXCLUDED', 0)} | "
            f"{counts.get('UNKNOWN', 0)} | "
            f"{', '.join(errors) or '-'} | "
            f"{'OK' if not errors else 'ERROR'}"
        )

        print(
            "  categories: "
            + ", ".join(
                f"{name}={count}"
                for name, count in counts.items()
            )
        )

        ranked_by_url = {
            candidate["profile_url"]: candidate
            for candidate in company.get(
                "ranked",
                [],
            )
        }

        if employees:
            print(
                "  Name | Role evidence | Full headline | "
                "Company association | Location | Profile URL | "
                "Category | Score | Reason | Confidence"
            )

            for employee in employees:
                ranked = ranked_by_url.get(
                    employee.get("profile_url"),
                    {},
                )

                print(
                    "  "
                    + " | ".join(
                        str(value or "(missing)")
                        for value in (
                            employee.get("name"),
                            employee.get("title"),
                            employee.get("headline"),
                            (
                                f"{employee.get('company_name') or '(missing)'} "
                                f"({employee.get('company_context') or 'association uncertain'})"
                            ),
                            employee.get("location")
                            or "(not shown)",
                            employee.get("profile_url"),
                            employee.get("category"),
                            ranked.get("score"),
                            ranked.get("reason")
                            or employee.get(
                                "classification_reason"
                            ),
                            ranked.get("confidence")
                            or employee.get(
                                "classification_confidence"
                            ),
                        )
                    )
                )

        if company.get("connection_states"):
            print(
                f"  connection states: "
                f"{company['connection_states']}"
            )

    print(
        f"[people] processed_companies="
        f"{len(summary.get('companies', []))} | "
        f"input_companies={len(company_urls)} | "
        f"selected_companies="
        f"{len(selected_company_urls)} | "
        f"dry_run={config.dry_run} | "
        f"errors={summary.get('errors', [])}"
    )

    return summary


def run_people_outreach_command(
    *,
    headless: bool = False,
    dry_run: bool = False,
) -> int:
    """Run People Outreach using the existing persistent LinkedIn session."""
    from apps.outreach.people_config import (
        get_people_campaign_config,
    )
    from apps.pacing.linkedin import (
        LinkedInProtectionError,
        assert_linkedin_allowed,
        check_linkedin_page,
    )
    from dataclasses import replace

    config = get_people_campaign_config(
        refresh=True
    )

    # CLI --dry-run is an explicit safety override.
    if dry_run:
        config = replace(
            config,
            dry_run=True,
            dry_run_source="cli",
        )

    if not config.enabled:
        print(
            "[people] People Outreach is disabled "
            "by campaign config."
        )
        return 1

    auth = LinkedInAuth(
        headless=headless
    )

    try:
        context = auth.start()

        page = (
            context.pages[0]
            if context.pages
            else context.new_page()
        )

        print(
            "[people] Checking the existing "
            "persistent LinkedIn session."
        )

        page.goto(
            "https://www.linkedin.com/feed/",
            wait_until="domcontentloaded",
            timeout=30_000,
        )

        page.wait_for_timeout(1000)

        raw_url = page.url or ""
        current_url = raw_url.lower()

        body = (
            page.locator("body")
            .inner_text(timeout=5_000)
            or ""
        )

        try:
            assert_linkedin_allowed(
                url=current_url,
                text=body,
            )
        except LinkedInProtectionError as exc:
            event = exc.signal.event.value
            matched = exc.signal.matched_text or ""
            auth_state, reason = _classify_linkedin_session_state(
                url_lower=current_url, signal_event=event
            )
            _log_linkedin_session_check(
                page=page,
                signal_event=event,
                signal_matched=matched,
                reason=reason,
                auth_state=auth_state,
            )
            if event == "login_challenge":
                print("AUTHENTICATION_REQUIRED")
                return 2

            print(
                "[people] LINKEDIN_PROTECTION_STOP: "
                f"{event}"
            )
            return 2

        if any(
            marker in current_url
            for marker in (
                "/login",
                "/uas/",
                "authwall",
            )
        ):
            probed = check_linkedin_page(url=current_url, text=body)
            auth_state, reason = _classify_linkedin_session_state(
                url_lower=current_url, signal_event=probed.event.value
            )
            _log_linkedin_session_check(
                page=page,
                signal_event=probed.event.value,
                signal_matched=probed.matched_text or "",
                reason=reason,
                auth_state=auth_state,
            )
            print("AUTHENTICATION_REQUIRED")
            return 2

        if "/feed" not in current_url:
            probed = check_linkedin_page(url=current_url, text=body)
            auth_state, reason = _classify_linkedin_session_state(
                url_lower=current_url, signal_event=probed.event.value
            )
            _log_linkedin_session_check(
                page=page,
                signal_event=probed.event.value,
                signal_matched=probed.matched_text or "",
                reason=reason,
                auth_state=auth_state,
            )
            print(
                "AUTHENTICATION_REQUIRED "
                f"(feed not reached: {raw_url})"
            )
            return 2

        print(
            "[people] Existing LinkedIn session "
            f"available at {page.url}"
        )

        summary = run_people_outreach(
            page,
            config=config,
        )

        return (
            1
            if summary.get("errors")
            else 0
        )

    except Exception as exc:
        print(
            "[people] People Outreach failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return 1

    finally:
        auth.stop()


if TYPE_CHECKING:
    from apps.outreach.people_store import PeopleCandidateStore

def _people_queue_status(store: PeopleCandidateStore) -> None:
    """Show queue status and outstanding counts."""
    summary = store.queue_counts_by_state()
    print("Queue state counts:")
    for state, count in sorted(summary.items()):
        print(f"  {state}: {count}")

    outstanding = store.has_outstanding_work()
    print(f"\nOutstanding work: {'YES' if outstanding else 'NO'}")

    may_start, gate_counts = store.can_start_exploration()
    print(f"May start new exploration: {'YES' if may_start else 'NO'}")

    if gate_counts:
        print(f"Outstanding counts by state: {gate_counts}")


def _people_queue_list(store: PeopleCandidateStore, state_filter: str | None) -> None:
    """List candidates filtered by queue state."""
    valid_states = {
        "queued",
        "classified",
        "failed",
        "discovered",
        "in_review",
        "ready_for_manual_outreach",
        "manual_action_required",
        "resolved",
        "skipped",
        "blocked",
        "error",
    }

    if state_filter is None:
        print("Error: --people-queue-list requires a state filter.")
        print(f"Valid states: {', '.join(sorted(valid_states))}")
        print("Hint: --people-review lists all outstanding work for review.")
        return

    state_lower = state_filter.lower()
    if state_lower not in valid_states:
        print(f"Error: '{state_filter}' is not a valid queue state.")
        print(f"Valid states: {', '.join(sorted(valid_states))}")
        return

    candidates = store.candidates_by_status(state_lower)

    if not candidates:
        print(f"No candidates found in state '{state_lower}'.")
        return

    print(f"Candidates in state '{state_lower}' ({len(candidates)}):")
    for c in candidates[:100]:
        url = c.get("profile_url", "(missing)")
        name = c.get("name", "(missing)")
        company = c.get("company", "(missing)")
        category = c.get("category", "(missing)")
        score = c.get("score", "(missing)")
        reason = c.get("reason", "(missing)")
        print(f"  - {url} | {name} | {company} | {category} | score={score} | reason={reason}")
    if len(candidates) > 100:
        print(f"  ... and {len(candidates) - 100} more (refine with --people-review)")


def _people_gate_check(store: PeopleCandidateStore) -> None:
    """Check whether a new exploration run is permitted."""
    may_start, gate_counts = store.can_start_exploration()

    if may_start:
        print("Exploration gate: PERMITTED - no outstanding queue work.")
        return

    print("Exploration gate: BLOCKED - outstanding queue work exists.")
    print(f"Outstanding counts by state: {gate_counts}")

    # Show detailed info
    outstanding = store.has_outstanding_work()
    if outstanding:
        detail = store.get_outstanding()
        print(f"\nOutstanding candidates ({len(detail)}):")
        for c in detail[:10]:  # Show first 10
            url = c.get("profile_url", "(missing)")
            name = c.get("name", "(missing)")
            status = c.get("status", "(missing)")
            print(f"  - {url} | {name} | status={status}")


def _people_queue_resume(
    store: PeopleCandidateStore,
    *,
    batch_size: int = 25,
    limit: int | None = None,
) -> None:
    """Resume offline processing of already-persisted candidates.

    Drains ``classified``/``queued``/``failed`` rows in configurable batches
    toward ``in_review`` for human review, using only validated state-machine
    transitions (existing columns only -- no ``reviewed_at`` column exists or
    is required). Each transition commits immediately so an interrupted run
    resumes safely without losing or duplicating work. Never starts company
    discovery, never opens a browser page, and never sends (or retries)
    LinkedIn connection requests/messages.
    """
    from apps.outreach.people_workflow import process_persisted_queue

    if batch_size <= 0:
        print("Error: --people-queue-batch-size must be > 0.")
        return
    if limit is not None and limit <= 0:
        print("Error: --people-queue-limit must be > 0.")
        return

    summary = process_persisted_queue(
        store, batch_size=batch_size, limit=limit
    )
    print(
        f"Queue resume: scanned={summary['scanned']} "
        f"moved_to_review={summary['moved_to_review']} "
        f"promoted_classified={summary['promoted_classified_to_queued']} "
        f"requeued_failed={summary['requeued_failed_to_review']} "
        f"batches={summary['batches']} errors={len(summary['errors'])}"
    )
    for item in summary["errors"][:10]:
        print(f"  ! {item.get('profile_url')}: {item.get('error')}")
    if len(summary["errors"]) > 10:
        print(f"  ... and {len(summary['errors']) - 10} more errors")

    # Now show status
    _people_queue_status(store)


def _people_review(store: PeopleCandidateStore, state_filter: str | None) -> None:
    """List outstanding candidates for manual review (read-only)."""
    if state_filter is None or state_filter.lower() in {"outstanding", "all"}:
        candidates = store.get_outstanding()
        label = "outstanding"
    else:
        from apps.outreach.people_store import CANDIDATE_STATUSES

        state_lower = state_filter.lower()
        if state_lower not in set(CANDIDATE_STATUSES):
            print(f"Error: '{state_filter}' is not a valid queue state.")
            return
        candidates = store.candidates_by_status(state_lower)
        label = state_lower
    if not candidates:
        print(f"No {label} candidates to review.")
        may_start, _ = store.can_start_exploration()
        print(f"May start new exploration: {'YES' if may_start else 'NO'}")
        return
    print(f"Candidates awaiting manual review ({label}, {len(candidates)}):")
    for c in sorted(
        candidates, key=lambda r: (r.get("discovered_at") or 0)
    )[:50]:
        print(
            f"  - {c.get('profile_url')} | {c.get('name')} "
            f"| {c.get('company')} | {c.get('category')} "
            f"| score={c.get('score')} | status={c.get('status')} "
            f"| reason={c.get('reason')}"
        )
    if len(candidates) > 50:
        print(f"  ... and {len(candidates) - 50} more")
    print("\nResolve one with:")
    print("  python main.py --people-resolve <profile_url> --people-reason '<reason>'")
    print("Skip one with:")
    print("  python main.py --people-skip <profile_url> --people-reason '<reason>'")


def _people_manual_decision(
    store: PeopleCandidateStore, *, profile_url: str, action: str, reason: str | None
) -> int:
    """Apply one explicit manual resolve/skip decision."""
    if not reason or not reason.strip():
        print(f"Error: --people-reason is required to mark a candidate {action}.")
        return 2
    try:
        if action == "resolved":
            store.resolve_candidate(profile_url, reason=reason)
        else:
            store.skip_candidate(profile_url, reason=reason)
    except KeyError as exc:
        print(f"Error: {exc}")
        return 1
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1
    print(f"Candidate {action}: {profile_url} (reason recorded)")
    may_start, gate_counts = store.can_start_exploration()
    print(f"May start new exploration: {'YES' if may_start else 'NO'}")
    if gate_counts:
        print(f"Outstanding counts by state: {gate_counts}")
    return 0


# Queue resume is a module-level helper invoked directly from main().


def _classify_linkedin_session_state(
    *, url_lower: str, signal_event: str = ""
) -> tuple[str, str]:
    """Deterministic session classification; detection only, no bypass."""
    if signal_event and signal_event != "none":
        if signal_event == "authentication_challenge":
            return "AUTHWALL", f"protection:{signal_event}"
        if signal_event == "login_challenge":
            if "checkpoint" in url_lower:
                return "CHECKPOINT", f"protection:{signal_event} url-contains-checkpoint"
            return "LOGIN_REQUIRED", f"protection:{signal_event}"
        return "UNKNOWN", f"protection:{signal_event}"
    if "authwall" in url_lower:
        return "AUTHWALL", "url:authwall"
    if "checkpoint" in url_lower or "/challenge/" in url_lower:
        return "CHECKPOINT", "url:checkpoint-or-challenge"
    if "/login" in url_lower or "/uas/" in url_lower:
        return "LOGIN_REQUIRED", "url:login"
    if "/feed" not in url_lower:
        return "UNKNOWN", "feed-not-reached"
    return "AUTHENTICATED", "feed-reached"


def _log_linkedin_session_check(*, page, signal_event: str = "", signal_matched: str = "", reason: str = "", auth_state: str = "") -> None:
    """Deterministic diagnostics for the startup session check. Never logs secrets."""
    try:
        raw_url = page.url or ""
    except Exception:
        raw_url = ""
    url_lower = (raw_url or "").lower()
    try:
        title = page.title() or ""
    except Exception:
        title = "(unavailable)"
    title = " ".join(str(title).split())[:200] or "(unavailable)"
    has_feed = "/feed" in url_lower
    has_login = ("/login" in url_lower) or ("/uas/" in url_lower)
    has_authwall = "authwall" in url_lower
    has_checkpoint = "checkpoint" in url_lower
    if not auth_state or not reason:
        computed_state, computed_reason = _classify_linkedin_session_state(
            url_lower=url_lower, signal_event=signal_event or "none"
        )
        auth_state = auth_state or computed_state
        reason = reason or computed_reason
    signal_display = f"{signal_event or 'none'}:{signal_matched}" if (signal_event or signal_matched) else "none"
    print("[people] LinkedIn session check")
    print(f"url={raw_url or '(unavailable)'}")
    print(f"title={title}")
    print(f"has_feed={has_feed}")
    print(f"has_login={has_login}")
    print(f"has_authwall={has_authwall}")
    print(f"has_checkpoint={has_checkpoint}")
    print(f"signal={signal_display}")
    print(f"auth_state={auth_state}")
    print(f"reason={reason}")


def run_wellfound_dom_command(args) -> int:
    """Offline Wellfound DOM bulk run. Safe defaults: dry-run, no submit."""
    from pathlib import Path as _Path

    from apps.wellfound_dom.orchestrator import WellfoundBulkRun
    from apps.wellfound_dom.pipeline import (
        build_jobs_from_files,
        generate_answers_for_jobs,
    )

    if not args.wellfound_dom or not _Path(args.wellfound_dom).exists():
        print(f"[wellfound-dom] listings file not found: {args.wellfound_dom}")
        return 2

    search_config = get_search_config()
    dom_cfg = search_config.get("wellfound_dom", {}) or {}

    mode = args.wellfound_mode or dom_cfg.get("mode", "dry_run")
    allow_submit = mode == "submit"

    detail_paths = [
        p.strip()
        for p in str(args.wellfound_detail or "").split(",")
        if p.strip()
    ]
    detail_paths = [p for p in detail_paths if _Path(p).exists()]

    jobs, parse_stats = build_jobs_from_files(
        listings_path=args.wellfound_dom,
        detail_paths=detail_paths,
        keywords=search_config.get("keywords", []),
        limit=args.wellfound_limit,
    )

    # Answer generation needs the configured Mistral provider. Dry-run
    # stays offline-safe: a missing key simply skips answer generation.
    provider = None
    if args.wellfound_answers:
        try:
            from apps.llm.mistral import MistralProvider

            provider = MistralProvider.from_env()
        except Exception as exc:
            print(f"[wellfound-dom] answers disabled: {exc}")

    answer_stats: dict[str, int] = {}
    if provider is not None:
        try:
            answer_stats = generate_answers_for_jobs(jobs, llm_provider=provider)
        except Exception as exc:
            print(f"[wellfound-dom] answer generation failed: {exc}")

    try:
        run = WellfoundBulkRun(
            mode=mode,
            batch_size=args.wellfound_batch_size or dom_cfg.get("batch_size", 10),
            min_score=(
                args.wellfound_min_score
                if args.wellfound_min_score
                else dom_cfg.get("min_score", 35.0)
            ),
            per_run_limit=dom_cfg.get("max_applications_per_run", 100),
            allow_partial=(
                args.wellfound_allow_partial
                or dom_cfg.get("allow_partial_description", False)
            ),
            allow_submit=allow_submit,
            search_config=search_config,
        )
    except RuntimeError as exc:
        # Fail-closed submit gate (automation.yaml + explicit flag).
        print(f"[wellfound-dom] {exc}")
        return 2

    result = run.run(jobs)

    summary = dict(result.get("summary", {}))
    summary["listings"] = parse_stats.get("listings", 0)
    summary["unique"] = parse_stats.get("unique", 0)
    summary["descriptions_complete"] = parse_stats.get("detail_matched", 0)
    summary["answers_generated"] = answer_stats.get("answered", 0)
    summary["answers_unresolved"] = answer_stats.get("unresolved", 0)

    print_wellfound_dom_summary(result["mode"], summary, result["files_created"])
    failures = summary.get("failed", 0) + summary.get("unknown", 0)
    return 1 if failures else 0


def print_wellfound_dom_summary(
    mode: str,
    summary: dict,
    files_created: list[str] | None = None,
) -> None:
    """Concise, single-screen run summary (stdout only)."""
    print("\nWellfound DOM run summary (%s)" % mode)
    print(f"  listings found: {summary.get('listings', 0)}")
    print(f"  unique jobs: {summary.get('unique', 0)}")
    print(f"  descriptions extracted: {summary.get('descriptions_complete', 0)}")
    print(f"  eligible: {summary.get('eligible', 0)}")
    print(f"  filtered: {summary.get('filtered', 0)} (deferred: {summary.get('deferred', 0)})")
    print(f"  prepared: {summary.get('prepared', 0)}")
    print(f"  awaiting review: {summary.get('awaiting_review', 0)}")
    print(f"  answers generated: {summary.get('answers_generated', 0)}"
          f" (unresolved: {summary.get('answers_unresolved', 0)})")
    print(f"  submitted (confirmed): {summary.get('submitted', 0)}")
    print(f"  duplicates skipped: {summary.get('duplicates', 0)}")
    print(f"  linkedin contacts added: {summary.get('contacts_upserted', 0)}")
    print(f"  failures: {summary.get('failed', 0)}")
    print(f"  unknown submission states: {summary.get('unknown', 0)}")
    for path in files_created or []:
        print(f"  report: {path}")


def run_auth(args) -> int:
    """
    Standalone auth mode: log in / sign up on any URL using .env
    credentials and the MANDATORY Chrome profile.
    """

    url = args.auth_login or args.auth_signup

    signup_mode = bool(args.auth_signup)
    signup_profile = (
        load_json(Path("config") / "profile.json")
        if signup_mode
        else None
    )

    from apps.browser import manager

    with manager.mandatory_browser_context(headless=args.headless) as context:

        engine = UniversalAuth(context, headless=args.headless)

        if signup_mode:

            result = engine.signup(
                url=url,
                site=args.auth_site,
                profile=signup_profile,
            )

        else:

            result = engine.login(
                url=url,
                site=args.auth_site,
            )

    print(f"\n[main] auth status: {result.status.value}")

    print(f"[main] {result.message}")

    return 0 if result.ok else 1


def main():

    global profile

    args = parse_args()

    # Offline Wellfound DOM bulk flow (dry-run by default; never submits
    # unless --wellfound-mode submit). Returns before browser automation.
    if args.wellfound_dom:
        return run_wellfound_dom_command(args)

    # This command returns before job configuration, board setup, limits,
    # application logging, or the normal browser automation is initialized.
    # ------------------------------------------------------------
    # Browser profile diagnostics / manual sign-in.
    # ------------------------------------------------------------
    if args.browser_profile_status:
        return run_browser_profile_status()

    if args.browser_login:
        return run_browser_login()

    if args.discovery_browser_login:
        return run_browser_login()

    # ------------------------------------------------------------
    # Discovery-only mode: never applies, never claims queue slots.
    # Returns before application limits/machinery are set in motion.
    # ------------------------------------------------------------
    if args.discover_only:
        from apps.configs.services import get_search_config as _get_search_config

        profile = load_json(
            Path("config") / "profile.json"
        )

        search_config = _get_search_config()

        try:
            validate_search_config(search_config)
        except Exception as exc:
            print(
                f"[main] Configuration error: "
                f"{type(exc).__name__}: {exc}"
            )
            sys.exit(1)

        board_names = [
            name.strip().lower()
            for name in (args.boards or "linkedin").split(",")
            if name.strip()
        ]
        board_names = _drop_blocked_boards(board_names)

        if not board_names:
            print(
                "[main] No runnable boards remain after removing "
                "disabled/unauthorized boards. Nothing to do."
            )
            sys.exit(2)

        # --limit N on a discovery run bounds how many listings are
        # recorded; --limit 0 falls back to the configured
        # max_jobs_to_discover budget.
        cap = (
            args.limit
            if (args.limit or 0) > 0
            else search_config.get("max_jobs_to_discover")
        )

        print(
            "[main] DISCOVERY-ONLY RUN: "
            "applications disabled for this run."
        )

        total_summary = {}
        for board_name in board_names:
            print(f"\n[main] === Discover-only board: {board_name} ===")
            summary = run_discovery_only(
                board_name=board_name,
                search_config=search_config,
                profile=profile,
                headless=args.headless,
                enrich_details=bool(args.enrich),
                max_discoveries=cap,
                attach_cdp=str(getattr(args, "attach_cdp", "") or ""),
            )
            total_summary[board_name] = summary

        print("\n[main] Discovery-only run complete.")
        for board_name, summary in total_summary.items():
            print(
                f"[main] {board_name}: recorded={summary['recorded']} "
                f"duplicates={summary['duplicates']} "
                f"enriched={summary['enriched']} "
                f"errors={summary['errors']}"
            )
        return 0

    if args.people_outreach:
        return run_people_outreach_command(
            headless=args.headless,
            dry_run=args.dry_run,
        )

    # People queue management commands (no LinkedIn session required).
    if args.people_queue_status:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        _people_queue_status(store)
        return 0

    if args.people_queue_list is not None:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        _people_queue_list(store, args.people_queue_list)
        return 0

    if args.people_gate_check:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        _people_gate_check(store)
        return 0

    if args.people_queue_resume:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        _people_queue_resume(
            store,
            batch_size=args.people_queue_batch_size,
            limit=args.people_queue_limit,
        )
        return 0

    if args.people_review is not None:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        _people_review(store, args.people_review)
        return 0

    if args.people_resolve is not None:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        return _people_manual_decision(
            store,
            profile_url=args.people_resolve,
            action="resolved",
            reason=args.people_reason,
        )

    if args.people_skip is not None:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        return _people_manual_decision(
            store,
            profile_url=args.people_skip,
            action="skipped",
            reason=args.people_reason,
        )

    if args.people_reconcile:
        from apps.outreach.people_store import PeopleCandidateStore

        store = PeopleCandidateStore()
        report = store.reconciliation_report()
        print("=== People Outreach Reconciliation Report ===")
        print(f"Total candidates in DB: {report['total_candidates_in_db']}")
        print(f"Unique profile URLs: {report['unique_profile_urls']}")
        print(f"Deduplication issue (duplicates): {report['deduplication_issue']}")
        print()
        print("Candidates by state:")
        for state, count in sorted(report["candidates_by_state"].items()):
            print(f"  {state}: {count}")
        print()
        print("Queue state counts:")
        for state, count in sorted(report["queue_state_counts"].items()):
            print(f"  {state}: {count}")
        print()
        print("Connection request results:")
        for state, count in sorted(report["connection_request_results"].items()):
            print(f"  {state}: {count}")
        print()
        print("Classification by method:")
        for method, count in sorted(report["classification_by_method"].items()):
            print(f"  {method}: {count}")
        print(f"Candidates with evidence: {report['candidates_with_evidence']}")
        print(f"Candidates with evidence hash: {report['candidates_with_evidence_hash']}")
        print(f"Resolved and skipped: {report['resolved_and_skipped']}")
        print(f"Outstanding (non-terminal): {report['outstanding']}")
        print(f"Outstanding detail: {report['outstanding_detail']}")
        print(f"Unknown outcomes: {report['unknown_outcomes']}")
        print(f"Eligible candidates: {report['eligible_candidates']}")
        print(
            f"Discrepancy (eligible but unranked): "
            f"{report['discrepancy_eligible_but_unranked']}"
        )
        print(f"Report timestamp: {report['report_timestamp']}")
        return 0

    # ------------------------------------------------------------
    # Standalone authentication mode
    # ------------------------------------------------------------
    if args.auth_login or args.auth_signup:

        profile = load_json(
            Path("config") / "profile.json"
        )

        sys.exit(run_auth(args))

    # ------------------------------------------------------------
    # Daily monitoring mode
    # ------------------------------------------------------------
    if args.monitor:

        from apps.jobboards.daily_runner import run_daily_monitor

        run_daily_monitor(
            headless=args.headless,
            scan_only=args.scan_only,
            limit_pages=args.limit_pages,
            only_urls=(
                [args.career_url]
                if args.career_url
                else None
            ),
            max_applications=args.limit,
        )

        return

    # ------------------------------------------------------------
    # Load canonical configuration from Django database
    # ------------------------------------------------------------
    search_config = get_search_config()

    # CLI overrides for the unseen-only gate.
    # --only-unseen forces True, --allow-retry forces False.
    if getattr(args, "only_unseen", False):
        search_config["only_unseen_jobs"] = True
    if getattr(args, "allow_retry", False):
        search_config["only_unseen_jobs"] = False

    # ------------------------------------------------------------
    # Validate configuration
    # ------------------------------------------------------------
    try:
        validate_search_config(search_config)
    except Exception as exc:
        print(
            f"[main] Configuration error: "
            f"{type(exc).__name__}: {exc}"
        )
        sys.exit(1)

    # ------------------------------------------------------------
    # Load user profile
    # ------------------------------------------------------------
    profile = load_json(
        Path("config") / "profile.json"
    )

    logger = AppliedJobsLogger()

    # ------------------------------------------------------------
    # Application limits
    # ------------------------------------------------------------
    target_confirmed = search_config.get(
        "target_confirmed_applications",
        10,
    )

    max_attempts = search_config.get(
        "max_attempts_per_run",
        15,
    )

    # CLI --limit overrides the database max_attempts_per_run.
    if args.limit is not None:

        if args.limit == 0:
            max_attempts = None  # unlimited
            # --limit 0 is the explicit long-run mode: do not stop after
            # the configured success target either.
            target_confirmed = 0

        else:
            max_attempts = args.limit

    print(
        f"[main] Target confirmed: "
        f"{target_confirmed if target_confirmed else 'UNBOUNDED'} | "
        f"Max attempts: "
        f"{max_attempts if max_attempts is not None else 'UNLIMITED'}"
    )

    # ------------------------------------------------------------
    # Boards
    # ------------------------------------------------------------
    board_names = [
        name.strip().lower()
        for name in (args.boards or "linkedin").split(",")
        if name.strip()
    ]

    # Refuse boards without an authorized live integration before any
    # browser context is created (fail-closed; see docs/indeed_integration.md).
    board_names = _drop_blocked_boards(board_names)

    if not board_names:
        print(
            "[main] No runnable boards remain after removing "
            "disabled/unauthorized boards. Nothing to do."
        )
        sys.exit(2)

    # ------------------------------------------------------------
    # Submission mode
    # ------------------------------------------------------------
    auto_submit = _resolve_auto_submit(
        args,
        search_config,
    )

    if getattr(args, "dry_run", False):
        print(
            "[main] DRY RUN: submissions disabled "
            "(discover/scan/fill/validate only)."
        )

    # ------------------------------------------------------------
    # Agent limits
    # ------------------------------------------------------------
    max_steps = search_config.get(
        "max_agent_steps_per_job",
        20,
    )

    # ------------------------------------------------------------
    # Browser authentication
    # ------------------------------------------------------------
    auth = LinkedInAuth(
        headless=args.headless
    )

    # ------------------------------------------------------------
    # Runtime monitoring
    # ------------------------------------------------------------
    queue_tracker = get_queue_health_tracker()
    queue_tracker.reset()

    resource_monitor = get_resource_monitor()
    resource_monitor.set_baseline()

    try:

        auth.start()

        ctx = BoardContext(
            context=auth.context,
            profile=profile,
            search_config=search_config,
            headless=args.headless,
            auto_submit=auto_submit,
            max_agent_steps=max_steps,
            dry_run=getattr(args, "dry_run", False),
        )

        confirmed_count = 0
        attempted_count = 0
        total_discovered = 0
        total_status_counts: dict[str, int] = {}

        # ========================================================
        # Board runs
        # ========================================================

        for board_name in board_names:

            # Stop when maximum attempts are exhausted.
            if (
                max_attempts is not None
                and attempted_count >= max_attempts
            ):
                print(
                    f"[main] Max attempts "
                    f"({max_attempts}) reached."
                )
                break

            # Stop when target confirmed applications are reached.
            if target_confirmed and confirmed_count >= target_confirmed:
                print(
                    f"[main] Target confirmed "
                    f"({target_confirmed}) reached."
                )
                break

            print(
                f"\n[main] === Board: "
                f"{board_name} ==="
            )

            remaining_attempts = (
                max_attempts - attempted_count
                if max_attempts is not None
                else None
            )

            remaining_confirmed = (
                target_confirmed - confirmed_count
                if target_confirmed
                else 0
            )

            result = run_board(
                board_name=board_name,
                ctx=ctx,
                search_config=search_config,
                logger=logger,
                target_confirmed=remaining_confirmed,
                max_attempts=remaining_attempts,
                confirmed_count=confirmed_count,
                attempted_count=attempted_count,
            )

            # ----------------------------------------------------
            # Normalize run_board() result
            # ----------------------------------------------------

            if (
                isinstance(result, tuple)
                and len(result) >= 4
            ):
                (
                    attempted_this_run,
                    confirmed_this_run,
                    discovered_this_run,
                    status_counts_this_run,
                ) = cast(
                    tuple[int, int, int, dict[str, int]],
                    result,
                )

            elif isinstance(result, tuple):

                (
                    attempted_this_run,
                    confirmed_this_run,
                ) = result

                discovered_this_run = 0
                status_counts_this_run = {}

            else:

                attempted_this_run = result
                confirmed_this_run = (
                    1
                    if result > 0
                    else 0
                )
                discovered_this_run = 0
                status_counts_this_run = {}

            # ----------------------------------------------------
            # Update global run counters
            # ----------------------------------------------------

            attempted_count += attempted_this_run
            confirmed_count += confirmed_this_run
            total_discovered += discovered_this_run

            for status, count in (
                status_counts_this_run.items()
            ):
                total_status_counts[status] = (
                    total_status_counts.get(status, 0)
                    + count
                )

        # ========================================================
        # Career pages
        # ========================================================

        remaining_attempts = (
            max_attempts - attempted_count
            if max_attempts is not None
            else None
        )

        remaining_confirmed = (
            target_confirmed - confirmed_count
            if target_confirmed
            else 0
        )

        should_run_career_pages = (
            (args.career_pages or args.career_url)
            and (
                remaining_attempts is None
                or remaining_attempts > 0
            )
            and (not target_confirmed or remaining_confirmed > 0)
        )

        if should_run_career_pages:

            print(
                "\n[main] === Career pages ==="
            )

            career_urls: list[str] = []

            if args.career_url:
                career_urls = [args.career_url]

            elif args.career_pages:
                career_urls = get_career_pages()

            if career_urls:

                career_limit = (
                    remaining_attempts
                    if remaining_attempts is not None
                    else remaining_confirmed
                )

                applied = run_career_pages(
                    ctx=ctx,
                    search_config=search_config,
                    logger=logger,
                    max_applications=career_limit,
                    career_urls=career_urls,
                )

                attempted_count += applied

                # Career page applications are counted as attempts.
                remaining_attempts = (
                    max_attempts - attempted_count
                    if max_attempts is not None
                    else None
                )

        # ========================================================
        # LinkedIn outreach
        # ========================================================

        if args.outreach:

            page = (
                auth.context.pages[0]
                if auth.context.pages
                else auth.context.new_page()
            )

            run_outreach(
                page=page,
                profile=profile,
                search_config=search_config,
            )

        # ========================================================
        # Final runtime summary
        # ========================================================

        print(
            f"[main] Application attempts this run: "
            f"{attempted_count}"
        )

        print(
            f"[main] Confirmed applications: "
            f"{confirmed_count}"
        )

        print(
            f"[main] Jobs discovered: "
            f"{total_discovered}"
        )

        print(
            f"[main] Status counts: "
            f"{total_status_counts}"
        )

        print(
            f"[main] Totals: "
            f"{logger.stats()}"
        )

    finally:

        try:
            auth.stop()
        except Exception:
            pass

    # ============================================================
    # Final batch report
    # ============================================================

    _print_batch_report(
        target_confirmed=target_confirmed,
        max_attempts=(
            max_attempts
            if max_attempts is not None
            else "UNLIMITED"
        ),
        dry_run=getattr(
            args,
            "dry_run",
            False,
        ),
        auto_submit=auto_submit,
        logger=logger,
        search_config=search_config,
        queue_tracker=queue_tracker,
        resource_monitor=resource_monitor,
        current_run_attempted=attempted_count,
        current_run_confirmed=confirmed_count,
        current_run_discovered=total_discovered,
        current_run_statuses=dict(total_status_counts),
    )
    
    
def _print_batch_report(
    target_confirmed: int,
    max_attempts: int | str,
    dry_run: bool,
    auto_submit: bool,
    logger: AppliedJobsLogger,
    search_config: dict,
    queue_tracker,
    resource_monitor,
    current_run_attempted: int = 0,
    current_run_confirmed: int = 0,
    current_run_discovered: int = 0,
    current_run_statuses: dict | None = None,
) -> None:
    """Print comprehensive batch execution report."""
    print("\n" + "=" * 60)
    print("=== APPLICATION BATCH REPORT ===")
    print("=" * 60)

    # Configuration
    print("\nConfiguration:")
    print(f"  target_confirmed: {target_confirmed}")
    print(f"  max_attempts: {max_attempts}")
    print(f"  dry_run: {dry_run}")
    print(f"  auto_submit: {auto_submit}")

    # Get stats from logger (historical/cumulative)
    stats = logger.stats()

    # Discovery stats (current run)
    print("\nDiscovery (Current Run):")
    print(f"  raw_jobs: {current_run_discovered}")
    print("  unique_jobs: N/A")
    print("  unique_companies: N/A")

    # Queue stats (current run from queue_tracker)
    qh = queue_tracker.get_summary()
    print("\nQueue (Current Run):")
    print("  eligible: N/A")
    print(f"  queued: {qh['queued']}")

    # Execution stats (current run)
    attempted = current_run_attempted
    confirmed = current_run_confirmed
    statuses = dict(current_run_statuses or {})
    print("\nExecution (Current Run):")
    print(f"  attempted: {attempted}")
    print("  form_opened: N/A")
    print("  filled: N/A")
    print("  validated: N/A")
    print("  submit_attempted: N/A")
    print("  submitted: N/A")
    print(f"  confirmed: {confirmed}")
    # Phase 6 item 36: distinguish terminal statuses from the
    # current-run counts (previously all "N/A", hiding the
    # applied vs needs_review vs failed split).
    print(f"  applied: {statuses.get('applied', 0)}")
    print(f"  needs_review: {statuses.get('needs_review', 0)}")
    print(f"  failed: {statuses.get('failed', 0)}")
    print(f"  skipped: {statuses.get('skipped', 0)}")
    print(f"  blocked: {statuses.get('blocked', 0)}")
    _other_statuses = {
        key: value
        for key, value in sorted(statuses.items())
        if key
        not in {
            "applied",
            "needs_review",
            "failed",
            "skipped",
            "blocked",
        }
        and value
    }
    for key, value in _other_statuses.items():
        print(f"  {key}: {value}")

    # Application methods
    print("\nApplication Methods (Current Run):")
    print("  easy_apply: N/A")
    print("  external: N/A")
    print("  unavailable: N/A")
    print("  auth_required: N/A")
    print("  security_challenge: N/A")

    # Performance
    print("\nPerformance:")
    avg_ms = stats.get("avg_ms", "N/A")
    median_ms = stats.get("median_ms", "N/A")
    p95_ms = stats.get("p95_ms", "N/A")
    llm_calls = stats.get("llm_calls", "N/A")
    llm_time_ms = stats.get("llm_time_ms", "N/A")
    print(f"  average_ms: {avg_ms}")
    print(f"  median_ms: {median_ms}")
    print(f"  p95_ms: {p95_ms}")
    print(f"  llm_calls: {llm_calls}")
    print(f"  llm_time_ms: {llm_time_ms}")

    # Company distribution
    print("\nCompany Distribution (Current Run):")
    print("  N/A (not tracked in current run)")

    # Failure breakdown (historical/cumulative from logger)
    print("\nFailure Breakdown (Historical/Cumulative):")
    failure_types = {
        "auth_failure": stats.get("auth_failure", 0),
        "security_challenge": stats.get("security_challenge", 0),
        "job_unavailable": stats.get("job_unavailable", 0),
        "application_open_failure": stats.get("application_open_failure", 0),
        "state_transition_failure": stats.get("state_transition_failure", 0),
        "form_scan_failure": stats.get("form_scan_failure", 0),
        "form_resolution_failure": stats.get("form_resolution_failure", 0),
        "form_fill_failure": stats.get("form_fill_failure", 0),
        "validation_failure": stats.get("validation_failure", 0),
        "submission_failure": stats.get("submission_failure", 0),
        "confirmation_timeout": stats.get("confirmation_timeout", 0),
        "browser_failure": stats.get("browser_failure", 0),
        "configuration_error": stats.get("configuration_error", 0),
        "unknown_failure": stats.get("unknown_failure", 0),
    }
    has_failures = any(v > 0 for v in failure_types.values())
    if has_failures:
        for ftype, count in sorted(failure_types.items(), key=lambda x: -x[1]):
            if count > 0:
                print(f"  {ftype}: {count}")
    else:
        print("  None")

    # Confirmation breakdown (Current Run)
    print("\nConfirmation Breakdown (Current Run):")
    print(f"  confirmed: {confirmed}")
    print("  needs_review: N/A")
    print("  failed_confirmation: N/A")

    # Cleanup (Historical)
    print("\nCleanup (Historical):")
    print(f"  orphan_processes: {stats.get('orphan_processes', 'N/A')}")
    print(f"  dialogs_left_open: {stats.get('dialogs_left_open', 'N/A')}")

    # Security (Historical)
    print("\nSecurity (Historical):")
    print(f"  pii_log_violations: {stats.get('pii_log_violations', 0)}")
    print(f"  secret_log_violations: {stats.get('secret_log_violations', 0)}")

    # Regression
    print("\nRegression:")
    print(f"  tests: {stats.get('tests_passed', 'N/A')}/{stats.get('tests_total', 'N/A')}")

    # Queue Health (Current Run from queue_tracker)
    print("\nQueue Health (Current Run):")
    qh = queue_tracker.get_summary()
    print(f"  queued: {qh['queued']}")
    print(f"  started: {qh['started']}")
    print(f"  completed: {qh['completed']}")
    print(f"  failed: {qh['failed']}")
    print(f"  skipped: {qh['skipped']}")
    print(f"  needs_review: {qh['needs_review']}")
    print(f"  submission_uncertain: {qh['submission_uncertain']}")
    print(f"  security_challenge: {qh['security_challenge']}")
    print(f"  auth_required: {qh['auth_required']}")
    print(f"  success_rate: {qh['success_rate']:.2%}")
    print(f"  failure_rate: {qh['failure_rate']:.2%}")
    print(f"  throughput_per_minute: {qh['throughput_per_minute']:.2f}")

    # Resource Monitoring
    print("\nResource Monitoring:")
    rm_snapshot = resource_monitor.get_current_snapshot()
    print(f"  open_pages: {rm_snapshot.open_pages}")
    print(f"  open_contexts: {rm_snapshot.open_contexts}")
    print(f"  memory_mb: {rm_snapshot.memory_mb:.1f}")
    print(f"  thread_count: {rm_snapshot.thread_count}")
    print(f"  gc_objects: {rm_snapshot.gc_objects}")
    rm_trend = resource_monitor.get_trend()
    if not rm_trend.get("insufficient_data"):
        print(f"  memory_trend_mb: {rm_trend['memory_trend_mb']:.1f}")
        print(f"  page_trend: {rm_trend['page_trend']}")
        print(f"  context_trend: {rm_trend['context_trend']}")
        print(f"  thread_trend: {rm_trend['thread_trend']}")

    # Percentages — Phase 6 item 35. Previously these divided
    # HISTORICAL cumulative sqlite counts by CURRENT-run attempted,
    # producing impossible rates (needs_review 300%, failure 130%).
    # All rates below use current-run numerators over current-run
    # attempted, so each stays within [0, 100%].
    if attempted > 0:
        print("\nPercentages (Current Run):")
        confirmation_rate = min(1.0, confirmed / attempted)
        applied_rate = min(1.0, statuses.get("applied", 0) / attempted)
        needs_review_rate = min(1.0, statuses.get("needs_review", 0) / attempted)
        failure_rate = min(1.0, statuses.get("failed", 0) / attempted)

        print(f"  confirmation_rate: {confirmation_rate:.2%}")
        print(f"  applied_rate: {applied_rate:.2%}")
        print(f"  needs_review_rate: {needs_review_rate:.2%}")
        print(f"  failure_rate: {failure_rate:.2%}")

    # Error summary by CODE — Phase 6 item 37. In-process counts of
    # every CODE= emission this run (see apps/observability/code_stats).
    # Recurring failures are visible here without grepping logs.
    try:
        from apps.observability.code_stats import summary as _code_summary

        _codes = _code_summary()
    except Exception:
        _codes = {}
    print("\nError Summary by CODE (Current Run):")
    if _codes:
        for _code, _count in _codes.items():
            print(f"  {_code}: {_count}")
    else:
        print("  None")

    print("\n" + "=" * 60)
    print("=== END OF BATCH REPORT ===")
    print("=" * 60)


if __name__ == "__main__":
    sys.exit(main() or 0)
