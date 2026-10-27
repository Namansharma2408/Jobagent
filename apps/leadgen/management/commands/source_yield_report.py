"""Report which sources produce usable professional profile URLs.

    python manage.py source_yield_report
    python manage.py source_yield_report --output-dir data/leadgen_exports --json

The report answers, per source:

* **did it work?** - the observed access result: the hostname, the HTTP
  status and the failure category of the last refusal (or ``available``);
* **what did it produce?** - requests, pages, raw URLs, valid profile
  URLs, unique profiles, named profiles and relevant hiring roles;
* **how good is it?** - the share of the URLs that carry a name and a
  hiring-manager role, and the share that became an eligible contact.

A source that produces mostly irrelevant pages or URL-only candidates is
reported as such.  The numbers come from the database (the discovery
ledger, the contacts and the provenance rows), so the report can never
claim more than the stored records support.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, emit_json, ensure_output_dir, get_config
from apps.leadgen.exports import (
    build_source_yield_report,
    export_source_yield_csv,
    write_source_yield_report,
)


class Command(BaseCommand):
    help = "Report the yield of every discovery source."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument("--output-dir", default=None)
        parser.add_argument("--json", action="store_true")

    def handle(self, *args, **options):
        config = get_config(options)
        report = build_source_yield_report(config=config)

        if options["json"]:
            emit_json(report, self.stdout)
            return

        output_dir = ensure_output_dir(options.get("output_dir") or config.export_dir)
        json_path = write_source_yield_report(
            output_dir / "source_yield_report.json", report
        )
        csv_path, rows = export_source_yield_csv(
            report, output_dir / "source_yield.csv"
        )

        self.stdout.write(f"source_yield_report.json: {json_path}")
        self.stdout.write(f"source_yield.csv: {csv_path} rows={rows}")
        self.stdout.write("")
        for entry in report["sources"]:
            self.stdout.write(
                f"- {entry['source']} [{entry['verdict']}] "
                f"access={entry['access_status']}"
                + (
                    f" host={entry['access_host']}"
                    f" http={entry['access_http_status']}"
                    f" category={entry['access_failure_category']}"
                    if entry["access_host"]
                    else ""
                )
                + f" requests={entry['requests']} pages={entry['pages']} "
                f"valid_urls={entry['valid_linkedin_urls']} "
                f"unique={entry['unique_profiles']} named={entry['named_profiles']} "
                f"relevant={entry['relevant_roles']} "
                f"companies={entry['resolved_companies']} "
                f"sizes={entry['verified_company_sizes']} "
                f"eligible={entry['eligible_contacts']}"
            )
