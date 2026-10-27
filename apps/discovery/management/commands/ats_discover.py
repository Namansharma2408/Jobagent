"""ATS discovery command: manual provider tests + multi-company runs.

Usage (follows the existing ``discovery_run`` command style):

    python manage.py ats_discover test greenhouse <board-token>
    python manage.py ats_discover test lever <site-name>
    python manage.py ats_discover test ashby <board-name>
    python manage.py ats_discover run [--provider lever] [--limit 10] [--write]

``test`` only fetches + prints a summary (never writes, never applies).
``run`` discovers all enabled ATS companies (DB rows, or the verified
dataset with ``--from-dataset``); SQLite writes happen only with
``--write`` so dry runs are safe by default.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.discovery.ats.base import get_ats_registry
from apps.discovery.ats.companies import (
    load_companies_from_dataset,
    load_enabled_companies,
)
from apps.discovery.ats.types import ATSCompany

# Side-effect registration of greenhouse / lever / ashby / indeed.
import apps.discovery.ats.ashby  # noqa: F401
import apps.discovery.ats.greenhouse  # noqa: F401
import apps.discovery.ats.indeed  # noqa: F401
import apps.discovery.ats.lever  # noqa: F401


class Command(BaseCommand):
    help = "Test ATS providers or run ATS discovery (no applications)."

    def add_arguments(self, parser):
        sub = parser.add_subparsers(dest="action", required=True)
        t = sub.add_parser("test", help="Fetch one board and print a summary.")
        t.add_argument("provider", choices=["greenhouse", "lever", "ashby"])
        t.add_argument("identifier", help="Board token / site / board name.")
        t.add_argument("--company", default="Manual Test")
        t.add_argument("--max-jobs", type=int, default=5)

        r = sub.add_parser("run", help="Discover all enabled ATS companies.")
        r.add_argument("--provider", default=None)
        r.add_argument("--limit", type=int, default=None)
        r.add_argument("--from-dataset", action="store_true")
        r.add_argument(
            "--write",
            action="store_true",
            help="Persist to SQLite (default is dry-run).",
        )

    def handle(self, *args, **options):
        if options["action"] == "test":
            self._handle_test(options)
        else:
            self._handle_run(options)

    def _handle_test(self, options):
        registry = get_ats_registry()
        try:
            provider = registry.get(options["provider"])
        except KeyError as exc:
            raise CommandError(str(exc)) from exc
        try:
            jobs = provider.discover_jobs(
                options["company"], options["identifier"]
            )
        except Exception as exc:
            raise CommandError(
                f"{options['provider']}:{options['identifier']} failed: "
                f"{type(exc).__name__}: {exc}"
            ) from exc
        self.stdout.write(
            f"provider={options['provider']} "
            f"identifier={options['identifier']} jobs={len(jobs)}"
        )
        for job in jobs[: options["max_jobs"]]:
            self.stdout.write(
                f"  - {job.title[:70]:70} | {job.company[:24]:24} | "
                f"{job.location or '-':30} | {job.job_url or job.canonical_url}"
            )
        snap = provider.metrics_snapshot
        self.stdout.write(
            f"requests={snap['request_count']} "
            f"failures={snap['request_failures']} "
            f"rate_limited={snap['rate_limit_count']} "
            f"retries={snap['retry_count']}"
        )

    def _handle_run(self, options):
        if options["from_dataset"]:
            companies = load_companies_from_dataset()
        else:
            companies = load_enabled_companies(provider=options["provider"])
        if options["provider"] and options["from_dataset"]:
            companies = [
                c
                for c in companies
                if c.ats_provider == options["provider"]
            ]
        if options["limit"] is not None:
            companies = companies[: options["limit"]]
        if not companies:
            self.stdout.write(
                "No enabled ATS companies. Add rows to ATSCompany "
                "(admin) or run with --from-dataset."
            )
            return
        if not options["write"]:
            self._dry_run(companies)
            return
        from apps.discovery.ats.worker import run_ats_discovery

        run, per_provider = run_ats_discovery(companies)
        self.stdout.write(
            f"run={run.run_id} status={run.status} "
            f"candidates={run.candidates} unique={run.unique_jobs} "
            f"duplicates={run.duplicates} filtered={run.filtered} "
            f"ready={run.ready} failures={run.failures}"
        )
        for name, metrics in per_provider.items():
            self.stdout.write(f"  [{name}] {metrics.to_dict()}")

    def _dry_run(self, companies: list[ATSCompany]) -> None:
        registry = get_ats_registry()
        self.stdout.write(
            f"dry-run: {len(companies)} companies (use --write to persist)"
        )
        for company in companies:
            try:
                provider = registry.get(company.ats_provider)
                jobs = provider.discover_jobs(
                    company.name, company.ats_identifier
                )
                self.stdout.write(
                    f"  [{company.ats_provider}] {company.name} "
                    f"({company.ats_identifier}): {len(jobs)} jobs"
                )
            except Exception as exc:
                self.stdout.write(
                    f"  [{company.ats_provider}] {company.name} FAILED: "
                    f"{type(exc).__name__}: {exc}"
                )
