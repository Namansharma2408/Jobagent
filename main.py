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

from apps.jobboards.career_pages import CareerPageAgent

from apps.applications.logger import AppliedJobsLogger

from apps.outreach.linkedin_hr import LinkedInHROutreacher

from apps.jobboards.remote_filter import (
    RemoteOnlyRejection,
    check_job_remote,
)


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


def run_board(
    board_name: str,
    ctx: BoardContext,
    search_config: dict,
    logger: AppliedJobsLogger,
    max_applications: int,
) -> int:

    board = get_board(board_name)(ctx)

    applied_this_run = 0

    try:

        board.login()

        for job in board.stream_jobs(
            keywords=search_config[
                "keywords"
            ],
            location=search_config[
                "location"
            ],
            job_types=search_config.get(
                "job_type",
                [],
            ),
            min_salary=search_config.get(
                "min_salary",
                0,
            ),
            max_pages_per_keyword=search_config.get(
                "max_pages_per_keyword",
                3,
            ),
        ):

            if _limit_reached(
                applied_this_run,
                max_applications,
            ):

                print(
                    f"[main] {board_name}: "
                    "application limit reached."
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
                )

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
                )

                if result.status == "applied":
                    applied_this_run += 1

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
                )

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

    return applied_this_run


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

    logger = AppliedJobsLogger()

    max_applications = (
        args.limit
        if args.limit is not None
        else search_config.get(
            "max_applications_per_run",
            5,
        )
    )

    if not max_applications:

        print(
            "[main] Application limit: "
            "UNLIMITED (no daily cap)"
        )

    board_names = [
        name.strip().lower()
        for name in args.boards.split(",")
        if name.strip()
    ]

    remaining = max_applications

    auto_submit = (
        args.auto_submit
        or search_config.get(
            "auto_submit",
            False,
        )
    )

    max_steps = search_config.get(
        "max_agent_steps_per_job",
        15,
    )

    remaining = max_applications

    auth = LinkedInAuth(
        headless=args.headless
    )

    try:

        auth.start()

        ctx = BoardContext(
            context=auth.context,
            profile=profile,
            headless=args.headless,
            auto_submit=auto_submit,
            max_agent_steps=max_steps,
        )

        for board_name in board_names:

            if _limit_reached(0, remaining) and remaining == 0 and max_applications:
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
                max_applications=remaining,
            )

            if max_applications:
                remaining -= applied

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
            f"{max_applications - remaining}"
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


if __name__ == "__main__":
    main()
