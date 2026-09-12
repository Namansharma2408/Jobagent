from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from apps.authagent.auth import LinkedInAuth

from apps.authagent.auth_universal import (
    AuthStatus,
    UniversalAuth,
    start_persistent_context,
)

from apps.jobboards.boards.base import BoardContext, get_board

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
    check_job_remote,
)

from apps.core.constants import validate_config, DEFAULT_CONFIG
from apps.core.queue_health import get_queue_health_tracker, reset_queue_health_tracker
from apps.core.resource_monitor import get_resource_monitor


CONFIG_DIR = Path("config")


load_dotenv()


def load_json(path: Path) -> dict:

    if not path.exists():

        print(
            f"[main] Missing config file: {path}"
        )

        sys.exit(1)

    try:
        return json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

    except json.JSONDecodeError as exc:

        print(
            f"[main] Invalid JSON: {path}"
        )

        print(exc)

        sys.exit(1)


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
            "0 = unlimited. Defaults to "
            "max_applications_per_run in "
            "search_config.json."
        ),
    )

    parser.add_argument(
        "--boards",
        type=str,
        default="linkedin",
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
            "Force dry-run mode: discover, open, scan, resolve, "
            "fill and validate forms, but never submit. "
            "Overrides --auto-submit and search_config auto_submit."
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

    args = parser.parse_args()

    if args.auth_login and args.auth_signup:

        parser.error(
            "--auth-login and --auth-signup "
            "are mutually exclusive."
        )

    if args.limit is not None and args.limit < 0:

        parser.error(
            "--limit must be 0 (unlimited) "
            "or a positive number, got: "
            f"{args.limit}"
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
    """
    Run jobs on a board.

    Backward compatible: if max_applications is provided, it is used as max_attempts.
    New signature uses target_confirmed and max_attempts separately.
    """
    # Backward compatibility
    backward_compat = (
        max_applications is not None
        and target_confirmed is None
        and max_attempts is None
    )
    if backward_compat:
        max_attempts = max_applications
        target_confirmed = max_applications  # old behavior: stop after N applied
    elif target_confirmed is None:
        target_confirmed = search_config.get("target_confirmed_applications", 10)
    if max_attempts is None:
        max_attempts = search_config.get("max_attempts_per_run", 15)

    board = get_board(board_name)(ctx)

    applied_this_run = 0
    confirmed_this_run = 0
    discovered = 0
    status_counts: dict[str, int] = {}
    company_counts: dict[str, int] = {}

    # Queue health tracking
    queue_tracker = get_queue_health_tracker()

    def _tally(status: str, company: str = "") -> None:
        status_counts[status] = status_counts.get(status, 0) + 1
        if company:
            key = " ".join(str(company).split()).lower()[:120]
            if key:
                company_counts[key] = company_counts.get(key, 0) + 1
        queue_tracker.record_result(status)

    try:

        board.login()

        # Create keyword scheduler for this board run (load persisted state)
        from apps.jobboards.search import KeywordScheduler
        keyword_scheduler = KeywordScheduler.load()

        stream_kwargs = _filter_stream_kwargs(
            board,
            {
                "keywords": search_config["keywords"],
                "location": search_config["location"],
                "job_types": search_config.get("job_type", []),
                "min_salary": search_config.get("min_salary", 0),
                "max_pages_per_keyword": search_config.get(
                    "max_pages_per_keyword", 3,
                ),
                "experience_levels": search_config.get(
                    "experience_levels", None,
                ),
                "date_posted": search_config.get("date_posted", None),
                "workplace_types": search_config.get(
                    "workplace_types", None,
                ),
                "industries": search_config.get("industries", None),
                "easy_apply_only": search_config.get(
                    "easy_apply_only", False,
                ),
                "max_jobs_per_company": search_config.get(
                    "max_jobs_per_company", None,
                ),
                "max_jobs_to_discover": search_config.get(
                    "max_jobs_to_discover", None,
                ),
                "keyword_scheduler": keyword_scheduler,
            },
        )

        for job in board.stream_jobs(**stream_kwargs):

            if max_attempts is not None and attempted_count + applied_this_run >= max_attempts:
                print(
                    f"[main] {board_name}: "
                    "max attempts reached."
                )
                break

            if confirmed_count + confirmed_this_run >= target_confirmed:
                print(
                    f"[main] {board_name}: "
                    "target confirmed reached."
                )
                break

            if logger.already_processed(
                job.job_id
            ):

                print(
                    f"[main] Already processed: "
                    f"{job.title}"
                )

                continue

            discovered += 1
            queue_tracker.mark_queued()
            queue_tracker.mark_started()

            print(
                f"\n[main] {board_name} job: "
                f"{job.title}"
            )

            # ------------------------------------------------
            # Remote-only gate (defense in depth).
            # Boards already filter, but every job is
            # re-checked here before any application.
            # ------------------------------------------------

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
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                )

                _tally("rejected_non_remote", job.company)

                continue

            try:

                result = board.apply_to_job(job)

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
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                )

                _tally(result.status, job.company)

                applied_this_run += 1
                if getattr(result, "confirmed", False):
                    confirmed_this_run += 1

            except KeyboardInterrupt:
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
                    search_keyword=getattr(job, "search_keyword", ""),
                    location=getattr(job, "location", ""),
                    salary_text=getattr(job, "salary_text", ""),
                )

                _tally("failed", job.company)

            delay = random.uniform(
                2.0,
                5.0,
            )
            time.sleep(delay)

    except KeyboardInterrupt:
        raise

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
        f"attempted={applied_this_run} "
        f"confirmed={confirmed_this_run} "
        f"statuses={status_counts} "
        f"companies={len(company_counts)}"
    )
    if company_counts:
        top = sorted(
            company_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        )[:10]
        print(f"[main] {board_name} top companies: {top}")

    # Persist keyword scheduler state
    keyword_scheduler.save()

    # Backward compatibility: return int when called with old signature
    if backward_compat:
        return applied_this_run
    return applied_this_run, confirmed_this_run, discovered, status_counts


def run_career_pages(
    ctx: BoardContext,
    search_config: dict,
    logger: AppliedJobsLogger,
    max_applications: int,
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

    if only_url:

        original_load = agent.load_pages

        def _load_single() -> list[str]:
            return [
                url for url in original_load()
                if url.rstrip("/") == only_url.rstrip("/")
                or only_url.rstrip("/") in url.rstrip("/")
            ]

        agent.load_pages = _load_single

    applied = 0

    try:

        for job in agent.stream_jobs():

            if _limit_reached(
                applied,
                max_applications,
            ):
                break

            if logger.already_processed(
                job.job_id
            ):
                continue

            print(
                f"\n[main] Career page job: "
                f"{job.title} @ {job.company}"
            )

            # ------------------------------------------------
            # Remote-only gate (defense in depth).
            # ------------------------------------------------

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
                    source="career_page",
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
                )

                continue

            try:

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
                )

    except KeyboardInterrupt:
        raise

    except Exception as exc:

        print(
            f"[main] Career pages failed: "
            f"{type(exc).__name__}: {exc}"
        )

    return applied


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


def run_auth(args) -> int:
    """
    Standalone auth mode: log in / sign up on any URL using .env
    credentials and the shared persistent browser profile.
    """

    url = args.auth_login or args.auth_signup

    signup_mode = bool(args.auth_signup)

    pw, context = start_persistent_context(headless=args.headless)

    try:

        engine = UniversalAuth(context, headless=args.headless)

        if signup_mode:

            result = engine.signup(
                url=url,
                site=args.auth_site,
                profile=profile,
            )

        else:

            result = engine.login(
                url=url,
                site=args.auth_site,
            )

    finally:

        try:
            context.close()
            pw.stop()
        except Exception:
            pass

    print(f"\n[main] auth status: {result.status.value}")

    print(f"[main] {result.message}")

    return 0 if result.ok else 1


def main():

    global profile

    args = parse_args()

    if args.auth_login or args.auth_signup:

        profile = load_json(
            CONFIG_DIR / "profile.json"
        )

        sys.exit(run_auth(args))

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

    profile = load_json(
        CONFIG_DIR / "profile.json"
    )

    search_config = load_json(
        CONFIG_DIR / "search_config.json"
    )

    # Validate configuration at startup
    try:
        validate_config(search_config)
    except ValueError as exc:
        print(f"[main] Configuration error: {exc}")
        sys.exit(1)

    logger = AppliedJobsLogger()

    target_confirmed = search_config.get("target_confirmed_applications", 10)
    max_attempts = search_config.get("max_attempts_per_run", 15)

    if args.limit is not None:
        if args.limit == 0:
            max_attempts = None  # unlimited
        else:
            max_attempts = args.limit

    print(
        f"[main] Target confirmed: {target_confirmed} | "
        f"Max attempts: {max_attempts if max_attempts else 'UNLIMITED'}"
    )

    board_names = [
        name.strip().lower()
        for name in args.boards.split(",")
        if name.strip()
    ]

    auto_submit = _resolve_auto_submit(args, search_config)

    if getattr(args, "dry_run", False):
        print(
            "[main] DRY RUN: submissions disabled "
            "(discover/scan/fill/validate only)."
        )

    max_steps = search_config.get(
        "max_agent_steps_per_job",
        20,
    )

    auth = LinkedInAuth(
        headless=args.headless
    )

    # Initialize monitoring
    queue_tracker = get_queue_health_tracker()
    queue_tracker.reset()
    resource_monitor = get_resource_monitor()
    resource_monitor.set_baseline()

    try:

        auth.start()

        ctx = BoardContext(
            context=auth.context,
            profile=profile,
            headless=args.headless,
            auto_submit=auto_submit,
            max_agent_steps=max_steps,
        )

        confirmed_count = 0
        attempted_count = 0
        total_discovered = 0
        total_status_counts: dict[str, int] = {}

        for board_name in board_names:

            if max_attempts is not None and attempted_count >= max_attempts:
                print(
                    f"[main] Max attempts ({max_attempts}) reached."
                )
                break

            if confirmed_count >= target_confirmed:
                print(
                    f"[main] Target confirmed ({target_confirmed}) reached."
                )
                break

            print(
                f"\n[main] === Board: "
                f"{board_name} ==="
            )

            applied = run_board(
                board_name=board_name,
                ctx=ctx,
                search_config=search_config,
                logger=logger,
                target_confirmed=target_confirmed - confirmed_count,
                max_attempts=(
                    max_attempts - attempted_count
                    if max_attempts is not None
                    else None
                ),
                confirmed_count=confirmed_count,
                attempted_count=attempted_count,
            )

            # run_board returns (applied_count, confirmed_count_increment, discovered, status_counts)
            if isinstance(applied, tuple) and len(applied) >= 4:
                attempted_this_run, confirmed_this_run, discovered_this_run, status_counts_this_run = applied
            elif isinstance(applied, tuple):
                attempted_this_run, confirmed_this_run = applied
                discovered_this_run = 0
                status_counts_this_run = {}
            else:
                attempted_this_run = applied
                confirmed_this_run = 1 if applied > 0 else 0
                discovered_this_run = 0
                status_counts_this_run = {}

            attempted_count += attempted_this_run
            confirmed_count += confirmed_this_run
            total_discovered += discovered_this_run
            for status, count in status_counts_this_run.items():
                total_status_counts[status] = total_status_counts.get(status, 0) + count

        if (
            (args.career_pages or args.career_url)
            and not _limit_reached(0, remaining)
        ):

            print(
                "\n[main] === Career pages ==="
            )

            applied = run_career_pages(
                ctx=ctx,
                search_config=search_config,
                logger=logger,
                max_applications=remaining,
                only_url=args.career_url,
            )

            remaining -= applied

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

        print(
            f"[main] Applied this run: "
            f"{attempted_count}"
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

    # Generate final batch report
    _print_batch_report(
        target_confirmed=target_confirmed,
        max_attempts=max_attempts if max_attempts is not None else "UNLIMITED",
        dry_run=getattr(args, "dry_run", False),
        auto_submit=auto_submit,
        logger=logger,
        search_config=search_config,
        queue_tracker=queue_tracker,
        resource_monitor=resource_monitor,
        current_run_attempted=attempted_count,
        current_run_confirmed=confirmed_count,
        current_run_discovered=total_discovered,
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
    print(f"  unique_jobs: N/A")
    print(f"  unique_companies: N/A")

    # Queue stats (current run from queue_tracker)
    qh = queue_tracker.get_summary()
    print("\nQueue (Current Run):")
    print(f"  eligible: N/A")
    print(f"  queued: {qh['queued']}")

    # Execution stats (current run)
    attempted = current_run_attempted
    confirmed = current_run_confirmed
    print("\nExecution (Current Run):")
    print(f"  attempted: {attempted}")
    print(f"  form_opened: N/A")
    print(f"  filled: N/A")
    print(f"  validated: N/A")
    print(f"  submit_attempted: N/A")
    print(f"  submitted: N/A")
    print(f"  confirmed: {confirmed}")
    print(f"  needs_review: N/A")
    print(f"  failed: N/A")
    print(f"  skipped: N/A")
    print(f"  blocked: N/A")

    # Application methods
    print("\nApplication Methods (Current Run):")
    print(f"  easy_apply: N/A")
    print(f"  external: N/A")
    print(f"  unavailable: N/A")
    print(f"  auth_required: N/A")
    print(f"  security_challenge: N/A")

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
    print(f"  needs_review: N/A")
    print(f"  failed_confirmation: N/A")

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

    # Percentages
    if attempted > 0:
        print("\nPercentages:")
        confirmation_rate = confirmed / attempted
        validation_rate = stats.get("validated", 0) / attempted
        submission_rate = stats.get("submitted", 0) / max(1, stats.get("submit_attempted", 1))
        needs_review_rate = stats.get("needs_review", 0) / attempted
        failure_rate = stats.get("failed", 0) / attempted

        print(f"  confirmation_rate: {confirmation_rate:.2%}")
        print(f"  validation_rate: {validation_rate:.2%}")
        print(f"  submission_rate: {submission_rate:.2%}")
        print(f"  needs_review_rate: {needs_review_rate:.2%}")
        print(f"  failure_rate: {failure_rate:.2%}")

    print("\n" + "=" * 60)
    print("=== END OF BATCH REPORT ===")
    print("=" * 60)


if __name__ == "__main__":
    main()
