"""Source-registry management: add/enable/disable/update/list/health/seed.

Follows the existing ``ats_discover`` command style (subcommands, dry-run
by default for discovery). Examples::

    python manage.py source_registry seed
    python manage.py source_registry list
    python manage.py source_registry add --name Acme --provider greenhouse --identifier acme
    python manage.py source_registry disable 3
    python manage.py source_registry enable 3
    python manage.py source_registry health
    python manage.py source_registry discover --query "software engineer" --countries Germany --remote
    python manage.py source_registry discover --query "engineer" --write --max-results 50
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.discovery.models import JobSource
from apps.discovery.sources import search as search_module
from apps.discovery.sources.engine import DiscoveryEngine
from apps.discovery.sources.registry import (
    create_source,
    disable_source,
    enable_source,
    list_sources,
    update_source,
)

DEFAULT_SEED = Path("data/job_sources_seed.json")


class Command(BaseCommand):
    help = "Manage the centralized job-source registry (no applications)."

    def add_arguments(self, parser):
        sub = parser.add_subparsers(dest="action", required=True)

        a = sub.add_parser("add", help="Register a new source.")
        a.add_argument("--name", required=True)
        a.add_argument("--provider", required=True,
                       help="Provider-registry key (greenhouse/lever/ashby).")
        a.add_argument("--identifier", default="",
                       help="Board token / site / board name (blank for global).")
        a.add_argument("--source-type", default="ats_company",
                       choices=[c for c, _ in JobSource.SourceType.choices])
        a.add_argument("--discovery-method", default="public_json",
                       choices=[c for c, _ in JobSource.DiscoveryMethod.choices])
        a.add_argument("--countries", default="",
                       help="Comma-separated country names (empty = global).")
        a.add_argument("--region", default="")
        a.add_argument("--careers-url", default="")
        a.add_argument("--priority", type=int, default=100)
        a.add_argument("--disabled", action="store_true")

        sub.add_parser("list", help="List registered sources.").add_argument(
            "--provider", default=None)
        e = sub.add_parser("enable", help="Enable a source by id.")
        e.add_argument("source_id", type=int)
        d = sub.add_parser("disable", help="Disable a source by id.")
        d.add_argument("source_id", type=int)
        u = sub.add_parser("update", help="Update source fields by id.")
        u.add_argument("source_id", type=int)
        u.add_argument("--name", default=None)
        u.add_argument("--identifier", default=None)
        u.add_argument("--priority", type=int, default=None)
        u.add_argument("--countries", default=None)
        u.add_argument("--region", default=None)
        sub.add_parser("health", help="Show source health.").add_argument(
            "--provider", default=None)

        s = sub.add_parser("seed", help="Load seed sources from JSON.")
        s.add_argument("--path", default=str(DEFAULT_SEED))

        r = sub.add_parser("discover", help="Run source-driven discovery.")
        r.add_argument("--query", default="")
        r.add_argument("--countries", default="")
        r.add_argument("--locations", default="")
        r.add_argument("--remote", action="store_true")
        r.add_argument("--onsite", action="store_true")
        r.add_argument("--employment-types", default="")
        r.add_argument("--departments", default="")
        r.add_argument("--keywords", default="")
        r.add_argument("--max-results", type=int, default=None)
        r.add_argument("--provider", default=None)
        r.add_argument("--limit-sources", type=int, default=None)
        r.add_argument("--workers", type=int, default=None,
                       help="Bounded concurrent fetch threads (default sequential).")
        r.add_argument("--write", action="store_true",
                       help="Persist to SQLite (default is dry-run).")

    def handle(self, *args, **options):
        action = options["action"]
        handler = getattr(self, f"_handle_{action}", None)
        if handler is None:
            raise CommandError(f"unknown action {action!r}")
        handler(options)

    # -- CRUD ----------------------------------------------------------

    def _handle_add(self, options):
        try:
            source = create_source(
                name=options["name"],
                source_type=options["source_type"],
                provider=options["provider"],
                identifier=options["identifier"],
                careers_url=options["careers_url"] or None,
                region=options["region"] or None,
                countries=self._csv(options["countries"]),
                discovery_method=options["discovery_method"],
                enabled=not options["disabled"],
                priority=options["priority"],
            )
        except Exception as exc:
            raise CommandError(f"add failed: {type(exc).__name__}: {exc}") from exc
        self.stdout.write(f"added id={source.pk} {source}")

    def _handle_list(self, options):
        rows = list_sources(provider=options.get("provider"))
        if not rows:
            self.stdout.write("No sources registered. Run `source_registry seed`.")
            return
        for s in rows:
            flag = "on " if s.enabled else "off"
            self.stdout.write(
                f"  id={s.pk} [{flag}] {s.source_type} {s.name} "
                f"provider={s.provider} id={s.identifier or '-'} "
                f"prio={s.priority} health={s.health_status}"
            )

    def _handle_enable(self, options):
        try:
            source = enable_source(options["source_id"])
        except JobSource.DoesNotExist as exc:
            raise CommandError(f"no source id={options['source_id']}") from exc
        self.stdout.write(f"enabled id={source.pk} {source.name}")

    def _handle_disable(self, options):
        try:
            source = disable_source(options["source_id"])
        except JobSource.DoesNotExist as exc:
            raise CommandError(f"no source id={options['source_id']}") from exc
        self.stdout.write(f"disabled id={source.pk} {source.name}")

    def _handle_update(self, options):
        patch = {}
        for key in ("name", "identifier", "priority", "region"):
            if options.get(key) is not None:
                patch[key] = options[key]
        if options.get("countries") is not None:
            patch["countries"] = self._csv(options["countries"])
        if not patch:
            raise CommandError("nothing to update")
        try:
            source = update_source(options["source_id"], **patch)
        except JobSource.DoesNotExist as exc:
            raise CommandError(f"no source id={options['source_id']}") from exc
        except Exception as exc:
            raise CommandError(f"update failed: {type(exc).__name__}: {exc}") from exc
        self.stdout.write(f"updated id={source.pk} {source}")

    def _handle_health(self, options):
        rows = list_sources(provider=options.get("provider"))
        if not rows:
            self.stdout.write("No sources registered.")
            return
        for s in rows:
            self.stdout.write(
                f"  id={s.pk} {s.name} [{s.provider}] "
                f"health={s.health_status} fails={s.consecutive_failures} "
                f"ok={s.last_success_at or '-'} err={s.last_failure_at or '-'}"
            )

    def _handle_seed(self, options):
        path = Path(options["path"])
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            raise CommandError(f"cannot read seed {path}: {exc}") from exc
        created, skipped = 0, 0
        for entry in entries:
            provider = str(entry.get("provider", "")).strip().lower()
            identifier = str(entry.get("identifier", "") or "")
            if JobSource.objects.filter(provider=provider,
                                        identifier=identifier).exists():
                skipped += 1
                continue
            create_source(
                name=entry.get("name", identifier or provider),
                source_type=entry.get("source_type", "ats_company"),
                provider=provider,
                identifier=identifier,
                careers_url=entry.get("careers_url"),
                region=entry.get("region"),
                countries=list(entry.get("countries") or []),
                language=entry.get("language", "en"),
                discovery_method=entry.get("discovery_method", "public_json"),
                enabled=bool(entry.get("enabled", True)),
                priority=int(entry.get("priority", 100)),
            )
            created += 1
        self.stdout.write(f"seed: created={created} skipped={skipped}")

    def _handle_discover(self, options):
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
        run, report = engine.execute(
            search,
            provider=options["provider"],
            limit_sources=options["limit_sources"],
            dry_run=not options["write"],
            max_workers=options["workers"],
        )
        mode = "persisted" if options["write"] else "dry-run"
        if options["write"]:
            self.stdout.write(
                f"run={run.run_id} status={run.status} mode={mode} "
                f"candidates={run.candidates} unique={run.unique_jobs} "
                f"duplicates={run.duplicates} filtered={run.filtered} "
                f"ready={run.ready} failures={run.failures}"
            )
        else:
            would = sum(o.get("jobs_would_persist", 0)
                        for o in report["sources"])
            self.stdout.write(
                f"run={run.run_id} status={run.status} mode={mode} "
                f"candidates={run.candidates} matched="
                f"{sum(o.get('jobs_matched', 0) for o in report['sources'])} "
                f"would_persist={would} persisted=0 "
                f"failures={run.failures} (no database writes)"
            )
        for outcome in report["sources"]:
            count_bit = (
                f"persisted={outcome['jobs_persisted']}"
                if options["write"]
                else f"would_persist={outcome.get('jobs_would_persist', 0)}"
            )
            self.stdout.write(
                f"  [{outcome['provider']}] {outcome['source']}: "
                f"{outcome['status']} found={outcome['jobs_found']} "
                f"matched={outcome['jobs_matched']} "
                f"{count_bit} "
                f"health={outcome['health']}"
                + (f" err={outcome['error']}" if outcome.get("error") else "")
            )
        for skipped in report["skipped"]:
            self.stdout.write(f"  skipped {skipped['source']}: {skipped['reason']}")

    @staticmethod
    def _csv(value):
        if not value:
            return []
        return [p.strip() for p in str(value).split(",") if p.strip()]
