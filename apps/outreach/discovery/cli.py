"""Command line interface of the hiring decision-maker discovery worker.

::

    python -m apps.outreach.discovery --help
    python -m apps.outreach.discovery --target 2000 --headless --resume
    python -m apps.outreach.discovery --status
    python -m apps.outreach.discovery --output data/discovery/qualified.csv

The command is **discovery only**.  It never sends a message, never
requests a connection and never changes an outreach status; it only
reads result pages and writes profiles into the lead generation
database.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

from apps.outreach.discovery.config import DiscoveryConfig, load_config
from apps.outreach.discovery.errors import BackoffPolicy


EXPORT_FIELDS = (
    "name",
    "headline",
    "location",
    "company",
    "profile_url",
    "role_category",
    "score",
    "source",
    "search_query",
    "discovered_at",
    "review_status",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m apps.outreach.discovery",
        description=(
            "Discover hiring decision-makers (recruiters, HR, founders and "
            "hiring managers) from authorized sources. Discovery only: the "
            "command never sends a message and never requests a connection."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to the discovery configuration (default: config/discovery.yaml).",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=None,
        help="Stop once this many unique qualified profiles are stored.",
    )
    parser.add_argument(
        "--headless",
        dest="headless",
        action="store_true",
        default=None,
        help="Run the browser in headless mode (the default).",
    )
    parser.add_argument(
        "--headed",
        dest="headless",
        action="store_false",
        help="Run the browser with a visible window (debugging).",
    )
    parser.add_argument(
        "--no-resume",
        dest="resume",
        action="store_false",
        default=None,
        help="Run every query again instead of skipping the completed ones.",
    )
    parser.add_argument(
        "--resume",
        dest="resume",
        action="store_true",
        default=None,
        help="Skip the queries that already completed (the default).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Plan and fetch, but do not write anything to the database.",
    )
    parser.add_argument(
        "--limit-per-query",
        type=int,
        default=None,
        help="Maximum number of profiles per query.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=None,
        help="Maximum number of attempts per query.",
    )
    parser.add_argument(
        "--max-queries",
        type=int,
        default=None,
        help="Maximum number of queries to execute in this run.",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=None,
        help="Maximum number of sources executed in parallel.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Write the qualified profiles to this CSV file.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print the progress of the discovery run and exit.",
    )
    parser.add_argument(
        "--source",
        default="",
        help="Only run this source.",
    )
    parser.add_argument(
        "--role-category",
        default="",
        help="Only run the queries of this role category "
        "(recruiter_hr, founder_executive, decision_maker).",
    )
    parser.add_argument(
        "--reclassify",
        action="store_true",
        help="Apply the role taxonomy to the profiles already stored.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the run summary as JSON.",
    )
    return parser


def _setup_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")
    import django

    django.setup()


def export_qualified(path: str | Path, *, target_categories=None) -> int:
    """Write the qualified profiles to a CSV file."""
    from apps.leadgen.models import Contact
    from apps.outreach.discovery.roles import QUALIFIED_CATEGORIES

    categories = list(target_categories or QUALIFIED_CATEGORIES)
    rows = (
        Contact.objects.filter(role_category__in=categories)
        .exclude(linkedin_profile_url__isnull=True)
        .exclude(linkedin_profile_url="")
        .order_by("-role_score", "full_name")
    )
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(EXPORT_FIELDS))
        writer.writeheader()
        for contact in rows:
            evidence = contact.role_evidence or {}
            score = evidence.get("score") or {}
            classification = evidence.get("classification") or {}
            writer.writerow(
                {
                    "name": contact.full_name,
                    "headline": contact.current_job_title or "",
                    "location": ", ".join(
                        part
                        for part in (
                            contact.contact_city,
                            contact.contact_region,
                            contact.contact_country,
                        )
                        if part
                    ),
                    "company": contact.current_company_name or "",
                    "profile_url": contact.linkedin_profile_url or "",
                    "role_category": contact.role_category or "",
                    "score": contact.role_score or 0.0,
                    "source": contact.source_name or "",
                    "search_query": evidence.get("search_query", "")
                    or (classification.get("evidence") or {}).get("search_query", ""),
                    "discovered_at": contact.first_discovered_at.isoformat()
                    if contact.first_discovered_at
                    else "",
                    "review_status": contact.verification_status,
                }
            )
            written += 1
    return written


def print_status(stream=sys.stdout) -> None:
    from apps.outreach.discovery.store import metrics_snapshot

    snapshot = metrics_snapshot()
    stream.write(json.dumps(snapshot, indent=2, sort_keys=True))
    stream.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    _setup_django()

    from apps.outreach.discovery.worker import (
        DiscoveryWorker,
        WorkerOptions,
        reclassify_existing,
    )

    config: DiscoveryConfig = load_config(args.config)
    if args.target is not None:
        config.target = args.target
    if args.limit_per_query is not None:
        config.limit_per_query = args.limit_per_query
    if args.max_retries is not None:
        config.max_retries = args.max_retries
    if args.concurrency is not None:
        config.concurrency = args.concurrency
    if args.headless is not None:
        config.headless = args.headless
    if args.resume is not None:
        config.resume = args.resume

    if args.status:
        print_status()
        return 0

    if args.reclassify:
        counters = reclassify_existing(config)
        if args.json:
            sys.stdout.write(json.dumps(counters, indent=2, sort_keys=True) + "\n")
        else:
            sys.stdout.write(
                "reclassified: {examined} examined, {qualified} qualified, "
                "{excluded} excluded, {unclassified} unclassified, "
                "{updated} updated\n".format(**counters)
            )
        return 0

    from apps.outreach.discovery.sources import build_source

    sources = {}
    for spec in config.enabled_sources():
        if args.source and spec.name != args.source:
            continue
        try:
            sources[spec.name] = build_source(spec, config=config)
        except Exception as exc:  # noqa: BLE001 - reported, not fatal
            sys.stderr.write(f"source {spec.name!r} cannot be used: {exc}\n")

    if not sources:
        sys.stderr.write(
            "no enabled discovery source; configure one in "
            "config/discovery.yaml (or pass --source)\n"
        )
        return 2

    options = WorkerOptions(
        target=config.target,
        resume=config.resume,
        dry_run=bool(args.dry_run or config.dry_run),
        limit_per_query=config.limit_per_query,
        max_retries=config.max_retries,
        max_queries=args.max_queries,
        source=args.source,
        role_category=args.role_category,
        backoff=BackoffPolicy(max_attempts=max(1, config.max_retries)),
    )

    worker = DiscoveryWorker(config=config, sources=sources, options=options)
    try:
        metrics = worker.run()
    finally:
        for source in sources.values():
            try:
                source.close()
            except Exception:  # pragma: no cover - defensive
                pass

    summary = {
        "target": config.target,
        "dry_run": options.dry_run,
        "metrics": metrics.as_dict(),
        "queries": [
            {
                "query": outcome.query.text,
                "source": outcome.source,
                "status": outcome.status,
                "returned": outcome.records_returned,
                "new": outcome.new_records,
                "duplicates": outcome.duplicates,
                "qualified": outcome.qualified,
                "review": outcome.review,
                "errors": [error.to_dict() for error in outcome.errors],
            }
            for outcome in worker.outcomes
        ],
    }

    if args.output:
        written = export_qualified(args.output)
        summary["export"] = {"path": str(args.output), "rows": written}

    if args.json:
        sys.stdout.write(json.dumps(summary, indent=2, sort_keys=True, default=str) + "\n")
    else:
        counters = summary["metrics"]
        sys.stdout.write(
            "discovered {qualified} qualified profiles "
            "({unique_profiles} stored, target {target})\n".format(
                qualified=counters["qualified"],
                unique_profiles=counters["unique_profiles"],
                target=summary["target"],
            )
        )
        sys.stdout.write(
            "  urls {valid_profile_urls}, names {named_profiles}, "
            "duplicates {duplicates}, review {needs_review}\n".format(**counters)
        )
        sys.stdout.write(
            "  recruiter_hr {recruiter_hr}, founder_executive {founder_executive}, "
            "other {other_decision_makers}, excluded {excluded_individual_contributors}\n".format(
                **counters
            )
        )
        if counters["errors_by_category"]:
            sys.stdout.write(
                "  errors: {}\n".format(
                    ", ".join(
                        f"{key}={value}"
                        for key, value in sorted(counters["errors_by_category"].items())
                    )
                )
            )
        if "export" in summary:
            sys.stdout.write(
                "  exported {rows} profiles to {path}\n".format(**summary["export"])
            )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
