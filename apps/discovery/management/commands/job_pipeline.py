"""Full discovery pipeline: search -> persist -> filter/score -> queue report.

Runs the source-driven discovery engine and prints the Phase-35 report
sections (discovery / matching / persistence / queue / health /
performance). Never applies to jobs; application work stays in the
application worker. Writes happen only with ``--write`` (default dry-run)::

    python manage.py job_pipeline --query "software engineer" --countries Germany --remote --max-results 10
    python manage.py job_pipeline --query "engineer" --write --workers 4
"""

from __future__ import annotations

import time

from django.core.management.base import BaseCommand

from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.discovery.sources import search as search_module
from apps.discovery.sources.engine import DiscoveryEngine, validate_report
from apps.pacing.state_machine import ApplicationState


class Command(BaseCommand):
    help = "Run discovery -> persistence -> filter/score and report (no applications)."

    def add_arguments(self, parser):
        parser.add_argument("--query", default="")
        parser.add_argument("--countries", default="")
        parser.add_argument("--locations", default="")
        parser.add_argument("--remote", action="store_true")
        parser.add_argument("--onsite", action="store_true")
        parser.add_argument("--employment-types", default="")
        parser.add_argument("--departments", default="")
        parser.add_argument("--keywords", default="")
        parser.add_argument("--max-results", type=int, default=None)
        parser.add_argument("--provider", default=None)
        parser.add_argument("--limit-sources", type=int, default=None)
        parser.add_argument("--workers", type=int, default=None,
                            help="Bounded concurrent fetch threads (default sequential).")
        parser.add_argument("--write", action="store_true",
                            help="Persist to SQLite (default is dry-run).")

    def handle(self, *args, **options):
        remote = True if options["remote"] else (False if options["onsite"] else None)
        search = search_module.SearchRequest(
            query=options["query"],
            countries=self._csv(options["countries"]),
            locations=self._csv(options["locations"]),
            remote=remote,
            employment_types=self._csv(options["employment_types"]),
            departments=self._csv(options["departments"]),
            keywords=self._csv(options["keywords"]),
            max_results=options["max_results"],
        )
        engine = DiscoveryEngine()
        started = time.monotonic()
        run, report = engine.execute(
            search,
            provider=options["provider"],
            limit_sources=options["limit_sources"],
            dry_run=not options["write"],
            max_workers=options["workers"],
        )
        elapsed = time.monotonic() - started
        try:
            validate_report(run, report)
            invariants = "ok"
        except AssertionError as exc:
            invariants = f"VIOLATED: {exc}"
        sources = report["sources"]
        found = sum(o.get("jobs_found", 0) for o in sources)
        matched = sum(o.get("jobs_matched", 0) for o in sources)
        mode = "WRITE" if options["write"] else "DRY-RUN (no database writes)"

        self.stdout.write(f"run={run.run_id} status={run.status} mode={mode}")
        self.stdout.write("DISCOVERY")
        self.stdout.write(
            f"  sources selected={len(sources)} "
            f"skipped={len(report['skipped'])} "
            f"providers={sorted(report['per_provider'])}"
        )
        for name, metrics in report["per_provider"].items():
            self.stdout.write(
                f"  [{name}] requests={metrics['request_count']} "
                f"failures={metrics['request_failures']} "
                f"rate_limited={metrics['rate_limit_count']} "
                f"retries={metrics['retry_count']} "
                f"avg_ms={metrics['average_request_ms']} "
                f"found={metrics['jobs_found']}"
            )
        for skipped in report["skipped"]:
            self.stdout.write(f"  skipped {skipped['source']}: {skipped['reason']}")

        self.stdout.write("MATCHING")
        self.stdout.write(
            f"  found={found} matched={matched} "
            f"filtered={run.filtered} invariants={invariants}"
        )

        self.stdout.write("PERSISTENCE")
        if options["write"]:
            self.stdout.write(
                f"  inserted={run.unique_jobs} "
                f"updated={sum(o.get('jobs_updated', 0) for o in sources)} "
                f"unchanged={sum(o.get('jobs_unchanged', 0) for o in sources)} "
                f"duplicates={run.duplicates} ready={run.ready} "
                f"stale={sum(o.get('jobs_staled', 0) for o in sources)} "
                f"cross_source_links="
                f"{sum(o.get('cross_source_links', 0) for o in sources)} "
                f"backpressure_holds="
                f"{sum(o.get('backpressure_holds', 0) for o in sources)}"
            )
        else:
            would = sum(o.get("jobs_would_persist", 0) for o in sources)
            self.stdout.write(
                f"  would_persist={would} persisted=0 "
                f"(dry-run performs no database mutation)"
            )

        self.stdout.write("QUEUE")
        queued_states = [
            ApplicationState.QUEUED.value,
            ApplicationState.PREPARING.value,
            ApplicationState.READY.value,
            ApplicationState.FAILED.value,
            ApplicationState.REQUIRES_HUMAN.value,
            ApplicationState.UNKNOWN_SUBMISSION_STATE.value,
        ]
        counts = {
            s: DiscoveredJob.objects.filter(status=s).count()
            for s in queued_states
        }
        self.stdout.write(
            f"  ready_this_run={run.ready} "
            f"QUEUED={counts[ApplicationState.QUEUED.value]} "
            f"PREPARING={counts[ApplicationState.PREPARING.value]} "
            f"READY={counts[ApplicationState.READY.value]} "
            f"FAILED={counts[ApplicationState.FAILED.value]} "
            f"REQUIRES_HUMAN={counts[ApplicationState.REQUIRES_HUMAN.value]} "
            f"UNKNOWN={counts[ApplicationState.UNKNOWN_SUBMISSION_STATE.value]} "
            f"depth={discovery_queue.queue_depth()}"
        )

        self.stdout.write("HEALTH")
        for outcome in sources:
            self.stdout.write(
                f"  [{outcome['provider']}] {outcome['source']}: "
                f"{outcome['status']} health={outcome['health']}"
                + (f" class={outcome['error_class']}"
                   if outcome.get("error_class") else "")
                + (f" err={outcome['error']}" if outcome.get("error") else "")
            )

        self.stdout.write("PERFORMANCE")
        minutes = max(elapsed / 60.0, 1e-9)
        total_requests = sum(
            m["request_count"] for m in report["per_provider"].values()
        )
        self.stdout.write(
            f"  duration_s={elapsed:.1f} jobs_min={found / minutes:.1f} "
            f"requests_min={total_requests / minutes:.1f}"
        )

    @staticmethod
    def _csv(value):
        if not value:
            return []
        return [p.strip() for p in str(value).split(",") if p.strip()]
