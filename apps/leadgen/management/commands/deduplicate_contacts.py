"""Deduplicate contacts.

    python manage.py deduplicate_contacts
    python manage.py deduplicate_contacts --limit 5000
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_limit_argument
from apps.leadgen.models import Contact
from apps.leadgen.service import deduplicate_contacts


class Command(BaseCommand):
    help = "Group duplicate contacts and mark the non-primary records."

    def add_arguments(self, parser):
        add_limit_argument(parser)

    def handle(self, *args, **options):
        limit = options.get("limit")
        contacts = list(Contact.objects.all())
        if limit:
            contacts = contacts[:limit]
        stats = deduplicate_contacts(contacts)
        self.stdout.write(
            f"total={stats['total']} unique={stats['unique']} groups={stats['groups']} "
            f"duplicates={stats['duplicates']} methods={stats['by_method']}"
        )
