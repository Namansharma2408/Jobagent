"""Validate stored contacts (profile, employment, company, hiring evidence).

    python manage.py validate_contacts --limit 500
    python manage.py validate_contacts --all
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, add_limit_argument, get_config
from apps.leadgen.models import Company, Contact
from apps.leadgen.service import (
    propagate_company_facts,
    queue_company_reviews,
    revalidate_contacts,
)


class Command(BaseCommand):
    help = "Run the validation pipeline over stored contacts and companies."

    def add_arguments(self, parser):
        add_config_argument(parser)
        add_limit_argument(parser)
        parser.add_argument("--all", action="store_true", help="Validate every contact.")
        parser.add_argument(
            "--status",
            default=None,
            help="Only validate contacts with this verification status.",
        )

    def handle(self, *args, **options):
        config = get_config(options)
        queryset = Contact.objects.all()
        if options.get("status"):
            queryset = queryset.filter(verification_status=options["status"])
        limit = options.get("limit")
        if not options.get("all") and limit is None:
            limit = 200
        contacts = list(queryset[:limit] if limit else queryset)

        counts = revalidate_contacts(contacts, config=config)
        companies = list(Company.objects.all())
        queued = queue_company_reviews(companies, config=config)

        # The verified facts of an employer (its size and the country it
        # is headquartered in) are copied onto its contacts: they decide
        # the eligibility of the contact.
        propagated = 0
        for company in companies:
            if company.employee_count_exact is None and company.employee_count_min is None:
                continue
            propagated += propagate_company_facts(company)

        self.stdout.write(
            f"validated={counts['validated']} verified={counts['verified']} "
            f"partial={counts['partial']} review={counts['review']} "
            f"rejected={counts['rejected']} companies_checked={len(companies)} "
            f"companies_queued_for_review={queued} facts_propagated={propagated}"
        )
