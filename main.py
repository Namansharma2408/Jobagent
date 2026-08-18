from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

from core.application import (
    DeterministicApplicationAgent,
)
from core.auth import LinkedInAuth
from core.logger import AppliedJobsLogger
from core.search import stream_jobs


CONFIG_DIR = Path("config")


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
            "Deterministic LinkedIn "
            "Easy Apply agent"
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
    )

    parser.add_argument(
        "--auto-submit",
        action="store_true",
        help=(
            "Actually submit applications. "
            "Keep disabled while testing."
        ),
    )

    return parser.parse_args()


def main():

    args = parse_args()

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

    auto_submit = (
        args.auto_submit
        or search_config.get(
            "auto_submit",
            False,
        )
    )

    external_applications = (
        search_config.get(
            "allow_external_applications",
            False,
        )
    )

    max_steps = search_config.get(
        "max_agent_steps_per_job",
        15,
    )


    already_applied = (
        logger.applied_today_count()
    )

    if already_applied >= max_applications:

        print(
            "[main] Daily/run application "
            "limit already reached."
        )

        return

    auth = LinkedInAuth(
        headless=args.headless
    )

    applied_this_run = 0
    processed_this_run = 0

    try:

        auth.start()

        page = auth.login()

        for job in stream_jobs(
            page=page,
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
            easy_apply_only=True,
            max_pages_per_keyword=search_config.get(
                "max_pages_per_keyword",
                3,
            ),
        ):

            if (
                already_applied
                + applied_this_run
                >= max_applications
            ):

                print(
                    "[main] Application "
                    "limit reached."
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

            processed_this_run += 1

            print(
                f"\n[main] Job #{processed_this_run}: "
                f"{job.title}"
            )

            agent = DeterministicApplicationAgent(
                page=page,
                profile=profile,
                auto_submit=auto_submit,
                external_applications=(
                    external_applications
                ),
                max_steps=max_steps,
            )

            try:

                result = agent.run(job)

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
                    application_type=(
                        "linkedin_easy_apply"
                    ),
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
                    application_type=(
                        "linkedin_easy_apply"
                    ),
                    application_url=job.url,
                )
            delay = random.uniform(
                2.0,
                5.0,
            )
            time.sleep(delay)

        print(
            f"[main] Applied this run: "
            f"{applied_this_run}"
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