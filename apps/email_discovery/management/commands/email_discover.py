"""Management command for email discovery."""

from __future__ import annotations

import asyncio
import csv
import uuid
from typing import TYPE_CHECKING

from django.core.management.base import BaseCommand, CommandError

from apps.email_discovery.config import get_email_discovery_config
from apps.email_discovery.models import EmailDiscoveryRun, EmailCandidate
from apps.email_discovery.processing import run_batch_discovery
from apps.email_discovery.providers import build_providers, build_mcp_client
from apps.leadgen.models import Contact

if TYPE_CHECKING:
    pass


class Command(BaseCommand):
    help = "Discover email addresses for contacts"

    def add_arguments(self, parser):
        parser.add_argument(
            "--contact-id",
            type=str,
            help="Discover emails for a single contact by UUID",
        )
        parser.add_argument(
            "--batch-size",
            type=int,
            default=100,
            help="Number of contacts per batch",
        )
        parser.add_argument(
            "--limit",
            type=int,
            help="Maximum number of contacts to process",
        )
        parser.add_argument(
            "--all-unresolved",
            action="store_true",
            help="Process all contacts without verified emails",
        )
        parser.add_argument(
            "--input",
            type=str,
            help="CSV file with contact IDs or LinkedIn URLs",
        )
        parser.add_argument(
            "--run-id",
            type=str,
            help="Resume a previous run by run ID",
        )
        parser.add_argument(
            "--stats",
            action="store_true",
            help="Show discovery statistics",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be processed without running",
        )

    def handle(self, *args, **options):
        config = get_email_discovery_config()

        if options["stats"]:
            self.show_stats()
            return

        if options["contact_id"]:
            contacts = self._get_contact_by_id(options["contact_id"])
        elif options["input"]:
            contacts = self._get_contacts_from_file(options["input"])
        elif options["all_unresolved"]:
            contacts = self._get_unresolved_contacts(options.get("limit"))
        else:
            raise CommandError(
                "Specify one of: --contact-id, --input, --all-unresolved, or --stats"
            )

        if not contacts:
            self.stdout.write(self.style.WARNING("No contacts to process"))
            return

        self.stdout.write(f"Found {len(contacts)} contacts to process")

        if options["dry_run"]:
            for c in contacts[:10]:
                self.stdout.write(f"  - {c.full_name} ({c.contact_id})")
            if len(contacts) > 10:
                self.stdout.write(f"  ... and {len(contacts) - 10} more")
            return

        # Build providers and MCP client
        providers = build_providers(config)
        mcp_client = build_mcp_client(config)

        # Run discovery
        run_id = options.get("run_id")
        run, stats = asyncio.run(run_batch_discovery(
            contacts=contacts,
            config=config,
            mcp_client=mcp_client,
            run_id=run_id,
        ))

        self.stdout.write(self.style.SUCCESS(
            f"\nDiscovery complete (Run: {run.run_id})"
        ))
        self.stdout.write(f"  Contacts processed: {stats.contacts_processed}")
        self.stdout.write(f"  Emails discovered: {stats.emails_discovered}")
        self.stdout.write(f"  Emails verified: {stats.emails_verified}")
        self.stdout.write(f"  Safe: {stats.emails_safe}")
        self.stdout.write(f"  Risky: {stats.emails_risky}")
        self.stdout.write(f"  Bad: {stats.emails_bad}")

        if stats.errors:
            self.stdout.write(self.style.WARNING(f"  Errors: {len(stats.errors)}"))
            for err in stats.errors[:5]:
                self.stdout.write(f"    - {err}")

        if mcp_client:
            asyncio.run(mcp_client.close())

    def _get_contact_by_id(self, contact_id_str: str) -> list[Contact]:
        try:
            contact_id = uuid.UUID(contact_id_str)
        except ValueError:
            raise CommandError(f"Invalid contact ID: {contact_id_str}")
        contact = Contact.objects.select_related("company").filter(contact_id=contact_id).first()
        if not contact:
            raise CommandError(f"Contact not found: {contact_id}")
        return [contact]

    def _get_contacts_from_file(self, filepath: str) -> list[Contact]:
        contacts = []
        try:
            with open(filepath, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Try contact_id first, then LinkedIn URL
                    contact_id = row.get("contact_id") or row.get("id")
                    linkedin_url = row.get("linkedin_url") or row.get("profile_url")

                    if contact_id:
                        try:
                            c = Contact.objects.select_related("company").filter(contact_id=uuid.UUID(contact_id)).first()
                            if c:
                                contacts.append(c)
                        except ValueError:
                            self.stdout.write(self.style.WARNING(f"Invalid UUID: {contact_id}"))
                    elif linkedin_url:
                        c = Contact.objects.select_related("company").filter(linkedin_profile_url=linkedin_url).first()
                        if c:
                            contacts.append(c)
        except FileNotFoundError:
            raise CommandError(f"File not found: {filepath}")
        except Exception as e:
            raise CommandError(f"Error reading file: {e}")

        return contacts

    def _get_unresolved_contacts(self, limit: int | None) -> list[Contact]:
        """Get contacts without any verified email candidates."""
        queryset = Contact.objects.select_related("company").exclude(
            email_candidates__verification_status__in=[
                "verified", "publicly_confirmed"
            ]
        ).distinct()

        if limit:
            queryset = queryset[:limit]

        return list(queryset)

    def show_stats(self):
        """Display email discovery statistics."""
        from django.db.models import Count

        total_contacts = Contact.objects.count()
        total_candidates = EmailCandidate.objects.count()

        verified = EmailCandidate.objects.filter(
            verification_status__in=["verified", "publicly_confirmed"]
        ).count()

        safe = EmailCandidate.objects.filter(verification_status="verified").count()
        risky = EmailCandidate.objects.filter(
            verification_status__in=["pattern_guess", "catch_all_guess"]
        ).count()
        bad = EmailCandidate.objects.filter(
            verification_status__in=["none", "invalid", "bad"]
        ).count()

        # Discovery method breakdown
        method_stats = EmailCandidate.objects.values("discovery_method").annotate(
            count=Count("candidate_id")
        ).order_by("-count")

        # Recent runs
        recent_runs = EmailDiscoveryRun.objects.order_by("-started_at")[:5]

        self.stdout.write(self.style.HTTP_INFO("=== Email Discovery Statistics ==="))
        self.stdout.write(f"Total contacts: {total_contacts}")
        self.stdout.write(f"Total email candidates: {total_candidates}")
        self.stdout.write(f"Verified emails: {verified}")
        self.stdout.write(f"  Safe: {safe}")
        self.stdout.write(f"  Risky: {risky}")
        self.stdout.write(f"  Bad: {bad}")

        self.stdout.write(self.style.HTTP_INFO("\nBy discovery method:"))
        for m in method_stats:
            self.stdout.write(f"  {m['discovery_method']}: {m['count']}")

        self.stdout.write(self.style.HTTP_INFO("\nRecent runs:"))
        for run in recent_runs:
            self.stdout.write(
                f"  {run.run_id}: {run.status} - "
                f"{run.emails_discovered} discovered, "
                f"{run.emails_verified} verified"
            )