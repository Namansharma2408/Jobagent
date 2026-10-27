"""Show the discovery report (coverage, counts, errors, data quality).

    python manage.py show_discovery_report
    python manage.py show_discovery_report --json
    python manage.py show_discovery_report --out data/leadgen_exports/discovery_report.json
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, emit_json, get_config
from apps.leadgen.exports import build_discovery_report, write_discovery_report


class Command(BaseCommand):
    help = "Print the discovery report and (optionally) write discovery_report.json."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument("--json", action="store_true")
        parser.add_argument("--out", default=None, help="Write the report to this path.")

    def handle(self, *args, **options):
        config = get_config(options)
        report = build_discovery_report(config=config)

        if options.get("out"):
            path = write_discovery_report(options["out"], report)
            self.stdout.write(f"report written: {path}")

        if options["json"]:
            emit_json(report, self.stdout)
            return

        quality = report["quality"]
        coverage = report["coverage"]
        self.stdout.write("== discovery report ==")
        self.stdout.write(
            f"contacts={quality['contacts_total']} eligible={quality['eligible']} "
            f"verified={quality['verified']} review={quality['needs_review']} "
            f"rejected={quality['rejected']} duplicates={quality['duplicates']}"
        )
        self.stdout.write(
            f"companies={quality['companies_total']} "
            f"with_size_evidence={quality['companies_with_verified_size']} "
            f"open_review_items={quality['open_review_items']}"
        )
        self.stdout.write(
            f"queries total={report['queries']['total']} "
            f"completed={report['queries']['completed']} "
            f"failed={report['queries']['failed']} "
            f"blocked={report['queries']['blocked']}"
        )
        self.stdout.write("-- by source --")
        for key, value in sorted(coverage["by_source"].items()):
            self.stdout.write(f"  {key}: {value}")
        self.stdout.write("-- by persona --")
        for key, value in sorted(coverage["by_persona"].items()):
            self.stdout.write(f"  {key}: {value}")
        self.stdout.write("-- by verification status --")
        for key, value in sorted(coverage["by_verification_status"].items()):
            self.stdout.write(f"  {key}: {value}")
        target = report["target"]
        self.stdout.write(
            f"target {target['target_minimum']}-{target['target_maximum']}: "
            f"eligible={target['eligible_contacts']} "
            f"meets_minimum={target['meets_minimum']}"
        )
