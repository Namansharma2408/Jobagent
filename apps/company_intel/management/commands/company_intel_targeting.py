"""Run the company targeting orchestrator.

Examples:

    python manage.py company_intel_targeting --company finku
    python manage.py company_intel_targeting --all --dry-run
    python manage.py company_intel_targeting --status
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from apps.company_intel.orchestration import advance, run_summary
from apps.leadgen.models import Company


class Command(BaseCommand):
    help = "Advance companies through the targeting lifecycle."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--company", default=None)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument(
            "--status",
            action="store_true",
            help="Print the lifecycle table for all companies; never advances.",
        )

    def handle(self, *args, **options):
        if options["status"]:
            from apps.company_intel.models import CompanyTargetingRun

            rows = (
                CompanyTargetingRun.objects.select_related("company")
                .order_by("company__name")
                .values_list("company__name", "state", "status", "current_step")
            )
            for name, state, status, step in rows:
                self.stdout.write(f"{name:32} {state:26} {status:10} {step}")
            self.stdout.write(f"total={len(rows)}")
            return

        if options["company"]:
            needle = options["company"].casefold()
            companies = [
                c
                for c in Company.objects.all()
                if needle in (c.normalized_name or "").casefold()
                or needle in (c.domain or "").casefold()
            ]
            if not companies:
                raise CommandError(f"no company matches {options['company']!r}")
        elif options["all"]:
            companies = list(Company.objects.all())
        else:
            raise CommandError("pass --all, --company <name>, or --status")

        for company in companies:
            if options["dry_run"]:
                run = advance(company, dry_run=True)
            else:
                run = advance(company)
            self.stdout.write(json.dumps(run_summary(run)))
