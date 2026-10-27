"""Score contacts (0-100 lead score).

    python manage.py score_contacts
    python manage.py score_contacts --limit 1000
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, add_limit_argument, get_config
from apps.leadgen.models import Contact
from apps.leadgen.service import score_contacts


class Command(BaseCommand):
    help = "Compute the configurable 0-100 lead score for contacts."

    def add_arguments(self, parser):
        add_config_argument(parser)
        add_limit_argument(parser)

    def handle(self, *args, **options):
        config = get_config(options)
        limit = options.get("limit")
        contacts = list(Contact.objects.all())
        if limit:
            contacts = contacts[:limit]
        stats = score_contacts(contacts, config=config)
        self.stdout.write(
            f"scored={stats['scored']} eligible={stats['eligible']} "
            f"weights={config.weights}"
        )
