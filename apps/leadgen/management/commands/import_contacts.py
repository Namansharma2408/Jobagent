"""Import contacts from an authorized source.

Manual sources (CSV exports the operator is authorized to process)::

    python manage.py import_contacts --source csv_import --file data/exports/contacts.csv
    python manage.py import_contacts --source linkedin_export --file data/exports/sales_navigator.csv
    python manage.py import_contacts --source operator_store

Web discovery (a bounded, resumable acquisition run against the
permitted public pages)::

    python manage.py import_contacts --source web_discovery --stages people
    python manage.py import_contacts --source web_discovery --stages company_enrich
    python manage.py import_contacts --source web_discovery --target 5000 --max-requests 200

The command never bypasses an access restriction, never logs in, never
solves a challenge and never sends a message.  A source that refuses
automated access is reported as *blocked* and the run stops with a
non-zero status instead of pretending to have collected something.  The
run is bounded by the configured budget (records, requests, wall clock)
and stops as soon as the number of unique *eligible* contacts reaches
the target.
"""

from __future__ import annotations

from datetime import datetime, timezone

from django.core.management.base import BaseCommand, CommandError

from apps.leadgen.acquisition import (
    AcquisitionBudget,
    build_company_plan,
    build_people_plan,
    run_company_enrichment_stage,
    run_company_stage,
    run_enrichment_stage,
    run_people_stage,
)
from apps.leadgen.cli import (
    add_config_argument,
    add_dry_run_argument,
    add_limit_argument,
    get_config,
    split_list,
)
from apps.leadgen.companies import company_sites_from_database, load_company_sites
from apps.leadgen.discovery import run_search_plan
from apps.leadgen.geo import lookup_country
from apps.leadgen.models import DiscoveryLedgerEntry, SearchQueryRecord
from apps.leadgen.service import import_records, load_suppressions
from apps.leadgen.sources.base import SourceError
from apps.leadgen.sources.registry import build_adapter


#: The stages of the acquisition pipeline, in execution order.
STAGES = ("companies", "people", "company_enrich", "enrich")

#: Persona marker used for a manual import in the query registry.
MANUAL_JOB_PERSONA = "manual_import"


class Command(BaseCommand):
    help = "Import contacts from an authorized source (CSV export or licensed API)."

    def add_arguments(self, parser):
        add_config_argument(parser)
        add_dry_run_argument(parser)
        add_limit_argument(parser)
        parser.add_argument("--source", default="csv_import")
        parser.add_argument("--file", default=None, help="CSV file to import.")
        parser.add_argument("--permission-basis", default=None)
        parser.add_argument(
            "--resume",
            action="store_true",
            help="Skip queries that already completed (continue an interrupted run).",
        )
        parser.add_argument("--personas", default=None)
        parser.add_argument("--countries", default=None)
        parser.add_argument("--size-bands", default=None)
        parser.add_argument(
            "--industries",
            default=None,
            help="Comma separated industries to cross the plan with "
            "(a public search index has no industry filter, so the "
            "industry is part of the query text).",
        )
        parser.add_argument("--dialect", default=None)
        parser.add_argument(
            "--stages",
            default=",".join(STAGES),
            help="Comma separated stages to run (companies,people,enrich).",
        )
        parser.add_argument(
            "--target",
            type=int,
            default=None,
            help="Stop once this many unique eligible contacts exist.",
        )
        parser.add_argument("--max-records", type=int, default=None)
        parser.add_argument("--max-requests", type=int, default=None)
        parser.add_argument("--max-credits", type=int, default=None)
        parser.add_argument("--max-seconds", type=int, default=None)
        parser.add_argument(
            "--company-list",
            default=None,
            help="CSV/JSON file with the companies whose public team pages "
            "are harvested (name,website[,country,region]).",
        )
        parser.add_argument(
            "--categories",
            default=None,
            help="Comma separated public directory categories "
            "(the directory source reads the employers they list).",
        )
        parser.add_argument(
            "--from-database",
            action="store_true",
            help="Build the company list from the employers that are "
            "already resolved in the database (their public team pages "
            "are harvested).",
        )
        parser.add_argument(
            "--require-size",
            action="store_true",
            help="With --from-database: only the employers whose size is "
            "verified are used.",
        )

    def handle(self, *args, **options):
        config = get_config(options)
        source_config = config.source(options["source"])
        if source_config is None:
            raise CommandError(
                f"source '{options['source']}' is not configured "
                "(run `manage.py configure_sources list`)"
            )
        source_config = dict(source_config)
        if options["permission_basis"]:
            source_config["permission_basis"] = options["permission_basis"]

        try:
            adapter = build_adapter(source_config)
        except SourceError as exc:
            raise CommandError(str(exc)) from exc

        if adapter.type in ("csv_import", "linkedin_export", "operator_store"):
            self._import_file(adapter, options, config)
        elif hasattr(adapter, "fetch_people_page"):
            self._run_acquisition(adapter, options, config)
        else:
            self._run_api(adapter, options, config)

    # -- manual import ---------------------------------------------------
    def _import_file(self, adapter, options, config) -> None:
        path = options.get("file")
        if adapter.type == "operator_store" and not path:
            # The operator's own store: the records are already in the
            # project database and are read from there.
            path = None
        elif not path:
            raise CommandError(
                f"--file is required for the manual source '{adapter.name}' "
                "(this source is used through an operator-provided export)"
            )
        result = adapter.import_file(
            path,
            permission_basis=options.get("permission_basis"),
        )
        records = result.records
        if options.get("limit"):
            records = records[: options["limit"]]

        if options["dry_run"]:
            self.stdout.write(
                f"dry-run source={adapter.name} file={path} "
                f"records={len(records)} errors={len(result.errors)}"
            )
            for error in result.errors[:10]:
                self.stdout.write(f"  error: {error}")
            return

        import_result = import_records(
            records, config=config, suppressions=load_suppressions()
        )
        summary = import_result.summary

        # The import is an execution too: it is registered like a search
        # so the registry and the report tell the whole story.
        job, _created = SearchQueryRecord.objects.get_or_create(
            source_name=adapter.name,
            persona=MANUAL_JOB_PERSONA,
            country="",
            industry="",
            size_band="",
            query_text=f"manual import from {path or adapter.source_config.get('table', 'store')}",
            defaults={
                "query_dialect": adapter.dialect,
                "filters": {"record_count": len(records)},
                "status": "completed",
            },
        )
        job.status = "completed"
        job.last_run_at = datetime.now(timezone.utc)
        job.run_count += 1
        job.records_returned += len(records)
        job.new_records += summary.created
        job.save()

        ledger = DiscoveryLedgerEntry(
            query=job,
            source_name=adapter.name,
            status="completed",
            records_returned=len(records),
            new_records=summary.created,
            duplicate_records=len(records) - summary.created,
            ineligible_records=summary.rejected,
            review_records=summary.review,
            errors=list(result.errors) + list(summary.errors),
        )
        ledger.save()

        self.stdout.write(
            f"source={adapter.name} received={summary.received} "
            f"new={summary.created} updated={summary.updated} "
            f"rejected={summary.rejected} review={summary.review} "
            f"errors={len(summary.errors)}"
        )
        for error in (result.errors + summary.errors)[:10]:
            self.stdout.write(f"  error: {error}")

    # -- licensed API: bounded acquisition pipeline ------------------------
    def _run_acquisition(self, adapter, options, config) -> None:
        stages = [stage.strip() for stage in split_list(options.get("stages")) if stage]
        unknown = [stage for stage in stages if stage not in STAGES]
        if unknown:
            raise CommandError(
                f"unknown stage(s): {', '.join(unknown)} (known: {', '.join(STAGES)})"
            )
        if not stages:
            raise CommandError(f"--stages must name at least one of {', '.join(STAGES)}")

        budget_defaults = config.budget
        budget = AcquisitionBudget(
            max_records=options.get("max_records") or budget_defaults.get("max_records"),
            max_requests=options.get("max_requests")
            or budget_defaults.get("max_requests"),
            max_credits=options.get("max_credits") or budget_defaults.get("max_credits"),
            max_seconds=options.get("max_seconds") or budget_defaults.get("max_seconds"),
        )
        target = options.get("target") or config.target_default

        personas = split_list(options.get("personas")) or config.personas
        countries = split_list(options.get("countries")) or config.countries
        size_bands = split_list(options.get("size_bands")) or config.size_bands
        region_of = {}
        for country in countries:
            meta = lookup_country(country)
            if meta is not None:
                region_of[country] = meta.region

        # A source may define its own company list (the web source
        # harvests the public team pages of the companies it is given).
        company_sites = list(adapter.source_config.get("company_sites") or [])
        if options.get("company_list"):
            company_sites = load_company_sites(options["company_list"])
        elif options.get("from_database"):
            company_sites = company_sites_from_database(
                limit=options.get("limit"),
                countries=split_list(options.get("countries")) or None,
                require_size=bool(options.get("require_size")),
                min_employees=config.min_employees,
                max_employees=config.max_employees,
            )
            self.stdout.write(
                f"company list: {len(company_sites)} employer(s) from the database"
            )

        max_queries = options.get("limit")
        results = []
        exit_error = ""

        if "companies" in stages:
            categories = split_list(options.get("categories"))
            if categories:
                from apps.leadgen.sources.wikipedia_directory import (
                    build_directory_plan,
                )

                plan = build_directory_plan(
                    categories=categories,
                    countries=split_list(options.get("countries")) or None,
                    region_of=region_of,
                    max_queries=max_queries,
                )
            else:
                plan = build_company_plan(
                    countries=countries,
                    region_of=region_of,
                    size_bands=size_bands,
                    max_queries=max_queries,
                    dialect=adapter.dialect,
                )
            result = run_company_stage(
                adapter=adapter,
                entries=plan,
                config=config,
                budget=budget,
                target=target,
                resume=options["resume"],
                dry_run=options["dry_run"],
            )
            results.append(result)
            self._report(result)

        if "people" in stages:
            industries = split_list(options.get("industries"))
            if not industries and adapter.dialect == "web":
                # A public index cannot filter by industry, so the
                # industry belongs in the query text.  The configured
                # industries are the matrix of the run.
                industries = list(config.industries)
            plan = build_people_plan(
                personas=personas,
                countries=countries,
                region_of=region_of,
                size_bands=size_bands,
                industries=industries or None,
                max_queries=max_queries,
                dialect=adapter.dialect,
                company_sites=company_sites or None,
            )
            result = run_people_stage(
                adapter=adapter,
                entries=plan,
                config=config,
                budget=budget,
                target=target,
                resume=options["resume"],
                dry_run=options["dry_run"],
            )
            results.append(result)
            self._report(result)

        if "company_enrich" in stages:
            if not hasattr(adapter, "enrich_organization"):
                raise CommandError(
                    f"the source '{adapter.name}' does not support company enrichment"
                )
            result = run_company_enrichment_stage(
                adapter=adapter,
                config=config,
                budget=budget,
                limit=options.get("limit"),
                dry_run=options["dry_run"],
            )
            results.append(result)
            self._report(result)

        if "enrich" in stages:
            result = run_enrichment_stage(
                adapter=adapter,
                config=config,
                budget=budget,
                limit=options.get("limit"),
                dry_run=options["dry_run"],
            )
            results.append(result)
            self._report(result)

        if not results:
            raise CommandError("no stage ran")

        failed = sum(result.jobs_failed for result in results)
        executed = sum(result.jobs_executed for result in results)
        if failed and failed >= executed:
            exit_error = "every job failed"
        elif failed:
            exit_error = f"{failed} job(s) failed"
        if exit_error:
            raise CommandError(exit_error)

    def _report(self, result) -> None:
        self.stdout.write(
            f"stage={result.stage} source={result.source_name} "
            f"jobs={result.jobs_executed}/{result.jobs_planned} "
            f"skipped={result.jobs_skipped} failed={result.jobs_failed} "
            f"pages={result.pages_fetched} fetched={result.records_fetched} "
            f"created={result.contacts_created} updated={result.contacts_updated} "
            f"companies_created={result.companies_created} "
            f"rejected={result.rejected} review={result.review} "
            f"credits={result.credits_used} requests={result.requests_made} "
            f"eligible={result.eligible} stopped={result.stopped_reason}"
        )
        for error in result.errors[:10]:
            self.stdout.write(f"  error: {error}")

    # -- licensed API: generic adapter ------------------------------------
    def _run_api(self, adapter, options, config) -> None:
        personas = split_list(options.get("personas")) or config.personas
        countries = split_list(options.get("countries")) or config.countries
        region_of = {}
        for country in countries:
            meta = lookup_country(country)
            if meta is not None:
                region_of[country] = meta.region

        entries = build_people_plan(
            personas=personas,
            countries=countries,
            region_of=region_of,
            size_bands=split_list(options.get("size_bands")) or config.size_bands,
            max_queries=options.get("limit"),
            dialect=adapter.dialect,
        )
        summary = run_search_plan(
            adapter=adapter,
            entries=entries,
            config=config,
            dry_run=options["dry_run"],
            resume=options["resume"],
            limit=options.get("limit"),
        )
        self.stdout.write(
            f"source={adapter.name} planned={summary.queries_planned} "
            f"executed={summary.queries_executed} skipped={summary.queries_skipped} "
            f"failed={summary.queries_failed} returned={summary.records_returned} "
            f"new={summary.new_records} duplicates={summary.duplicate_records} "
            f"rejected={summary.ineligible_records} review={summary.review_records} "
            f"rate_limited={summary.rate_limited}"
        )
        for error in summary.errors[:10]:
            self.stdout.write(f"  error: {error}")
        if summary.queries_failed and not summary.rate_limited:
            raise CommandError("one or more queries failed")
