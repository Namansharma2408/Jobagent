"""Generate the global search plan (query registry).

Examples::

    python manage.py generate_search_plan --source linkedin_export --dry-run
    python manage.py generate_search_plan --source licensed_api --personas tier_a_direct_technical_hiring
    python manage.py generate_search_plan --countries "Germany,India,United Kingdom" --industries "Software & SaaS"

The plan is made of narrow queries: one persona, one title family and
one geography.  Native filters (location, current title, seniority,
industry, company size) are recorded separately so the platform can
apply them as platform filters instead of Boolean text.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, add_dry_run_argument, add_limit_argument, get_config, split_list
from apps.leadgen.discovery import register_query
from apps.leadgen.geo import lookup_country, region_for_country
from apps.leadgen.queries import describe_entry, plan_queries, render_query


class Command(BaseCommand):
    help = "Generate (and persist) the global search plan for the query registry."

    def add_arguments(self, parser):
        add_config_argument(parser)
        add_dry_run_argument(parser)
        add_limit_argument(parser)
        parser.add_argument("--source", default="linkedin_export")
        parser.add_argument("--dialect", default="linkedin")
        parser.add_argument("--personas", default=None, help="Comma separated personas.")
        parser.add_argument("--countries", default=None, help="Comma separated countries.")
        parser.add_argument("--regions", default=None, help="Only these regions.")
        parser.add_argument("--industries", default=None, help="Comma separated industries.")
        parser.add_argument("--size-bands", default=None, help="Comma separated company size bands.")
        parser.add_argument("--tech-specializations", default=None)
        parser.add_argument("--hiring-activity", action="store_true")
        parser.add_argument(
            "--dimensions",
            default="persona,country,title_group",
            help="Matrix slots to cross (persona,country,industry,size_band,tech).",
        )
        parser.add_argument("--json", action="store_true")

    def handle(self, *args, **options):
        config = get_config(options)
        personas = split_list(options["personas"]) or config.personas
        countries = split_list(options["countries"]) or config.countries
        industries = split_list(options["industries"]) or None
        size_bands = split_list(options["size_bands"]) or None
        tech = split_list(options["tech_specializations"]) or None
        dimensions = tuple(split_list(options["dimensions"])) or ("persona", "country", "title_group")

        regions = set(split_list(options["regions"]))
        if regions:
            countries = [
                country
                for country in countries
                if (region_for_country(country) in regions)
            ]

        region_of = {}
        for country in countries:
            meta = lookup_country(country)
            if meta is not None:
                region_of[country] = meta.region

        entries = plan_queries(
            personas=personas,
            countries=countries,
            region_of=region_of,
            industries=industries,
            size_bands=size_bands,
            tech_specializations=tech,
            hiring_activity=options["hiring_activity"],
            dialect=options["dialect"],
            dimensions=dimensions,
            max_queries=options.get("limit"),
        )

        persisted = 0
        payload = []
        for entry in entries:
            text = render_query(entry)
            payload.append(
                {
                    "persona": entry.persona,
                    "country": entry.country,
                    "region": entry.region,
                    "industry": entry.industry,
                    "size_band": entry.size_band,
                    "title_group": list(entry.title_group),
                    "filters": entry.filters,
                    "query": text,
                    "description": describe_entry(entry),
                }
            )
            if not options["dry_run"]:
                register_query(entry, source_name=options["source"], dialect=options["dialect"])
                persisted += 1

        if options["json"]:
            from apps.leadgen.cli import emit_json

            emit_json(
                {
                    "planned": len(entries),
                    "persisted": persisted,
                    "dry_run": bool(options["dry_run"]),
                    "queries": payload,
                },
                self.stdout,
            )
            return

        self.stdout.write(
            f"planned={len(entries)} persisted={persisted} "
            f"dry_run={bool(options['dry_run'])} source={options['source']}"
        )
        for item in payload[:20]:
            self.stdout.write(f"  {item['description']}")
            self.stdout.write(f"    query: {item['query']}")
            if item["filters"]:
                self.stdout.write(f"    filters: {item['filters']}")
        if len(payload) > 20:
            self.stdout.write(f"  ... {len(payload) - 20} more")
