"""People orchestration for discovered companies (offline steps only).

Examples:

    python manage.py company_intel_people --all --dry-run
    python manage.py company_intel_people --company finku --founders
    python manage.py company_intel_people --company finku --promote-store

Live LinkedIn discovery is NOT part of this command — run it with the
existing ``main.py --people-outreach`` infrastructure, then promote the
ranked candidates with ``--promote-store``.
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from apps.company_intel.people import (
    associate_founders,
    candidates_from_people_store,
    promote_candidates,
)
from apps.leadgen.models import Company


class Command(BaseCommand):
    help = "Associate people (founders/ranked candidates) with companies."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--company", default=None)
        parser.add_argument("--founders", action="store_true", default=True)
        parser.add_argument("--promote-store", action="store_true")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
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
            raise CommandError("pass --all or --company <name>")

        totals = {"contacts_created": 0, "contacts_updated": 0, "employments_created": 0}
        for company in companies:
            stats = associate_founders(company, dry_run=options["dry_run"])
            self.stdout.write(f"{company.name}: founders {json.dumps(stats.to_dict())}")
            totals["contacts_created"] += stats.contacts_created
            totals["contacts_updated"] += stats.contacts_updated
            totals["employments_created"] += stats.employments_created
            if options["promote_store"]:
                from apps.outreach.people_store import PeopleCandidateStore

                store = PeopleCandidateStore()
                candidates = candidates_from_people_store(store, company.name)
                promoted = promote_candidates(company, candidates, dry_run=options["dry_run"])
                self.stdout.write(f"{company.name}: promote {json.dumps(promoted.to_dict())}")
                totals["contacts_created"] += promoted.contacts_created
                totals["contacts_updated"] += promoted.contacts_updated
                totals["employments_created"] += promoted.employments_created
        self.stdout.write(json.dumps({"totals": totals, "dry_run": options["dry_run"]}, indent=2))
