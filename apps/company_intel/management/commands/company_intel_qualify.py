"""Score and qualify discovered companies.

Examples:

    python manage.py company_intel_qualify --all
    python manage.py company_intel_qualify --company finku
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from apps.company_intel.qualification import qualify_company
from apps.leadgen.models import Company


class Command(BaseCommand):
    help = "Score companies and persist qualification verdicts."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="Qualify every company.")
        parser.add_argument("--company", default=None, help="Normalized name or domain fragment.")
        parser.add_argument("--trigger", default="manual", help="Recorded on score history.")

    def handle(self, *args, **options):
        if options["company"]:
            needle = options["company"].casefold()
            companies = [
                company
                for company in Company.objects.all()
                if needle in (company.normalized_name or "").casefold()
                or needle in (company.domain or "").casefold()
            ]
            if not companies:
                raise CommandError(f"no company matches {options['company']!r}")
        elif options["all"]:
            companies = list(Company.objects.all())
        else:
            raise CommandError("pass --all or --company <name>")

        counts: dict[str, int] = {}
        for company in companies:
            result = qualify_company(company, trigger=options["trigger"])
            counts[result.status] = counts.get(result.status, 0) + 1
        self.stdout.write(json.dumps({"qualified": len(companies), "by_status": counts}, indent=2))
