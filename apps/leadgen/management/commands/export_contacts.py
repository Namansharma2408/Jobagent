"""Export contacts (CSV + XLSX) with the supported filters.

    python manage.py export_contacts
    python manage.py export_contacts --country Germany --persona tier_a_direct_technical_hiring
    python manage.py export_contacts --min-lead-score 70 --min-employees 50 --max-employees 5000
    python manage.py export_contacts --companies --review-queue --report --output-dir data/leadgen_exports

By default the primary export contains only the **eligible** contacts:
the ones that pass every hard gate (persona, company size, no
opt-out).  Ineligible records are not silently mixed into the main
list; they are available through the candidate export
(``--candidates``) and the review queue (``--review-queue``).

Opt-out and do-not-contact records are never exported unless
``--include-suppressed`` is passed (compliance audit only).
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, ensure_output_dir, get_config
from apps.leadgen.exports import (
    export_companies_csv,
    export_contacts_csv,
    export_contacts_xlsx,
    export_review_queue_csv,
    filter_contacts,
    verify_export_files,
)
from apps.leadgen.models import Company, Contact, ReviewItem


class Command(BaseCommand):
    help = "Export the contact database to CSV and XLSX."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument("--output-dir", default=None)
        parser.add_argument("--csv-name", default="contacts.csv")
        parser.add_argument("--xlsx-name", default="contacts.xlsx")
        parser.add_argument("--min-employees", type=int, default=None)
        parser.add_argument("--max-employees", type=int, default=None)
        parser.add_argument("--country", default=None)
        parser.add_argument("--region", default=None)
        parser.add_argument("--persona", default=None)
        parser.add_argument("--industry", default=None)
        parser.add_argument("--min-lead-score", type=float, default=None)
        parser.add_argument("--max-lead-score", type=float, default=None)
        parser.add_argument("--verification-status", default=None)
        parser.add_argument(
            "--hiring-relevance",
            default=None,
            choices=[None, "with_evidence", "active_hiring"],
        )
        parser.add_argument("--outreach-status", default=None)
        parser.add_argument("--include-suppressed", action="store_true")
        parser.add_argument(
            "--all-contacts",
            action="store_true",
            help="Export every contact, not only the eligible ones.",
        )
        parser.add_argument(
            "--candidates",
            action="store_true",
            help="Also write candidates.csv (contacts that are not yet eligible).",
        )
        parser.add_argument(
            "--review-queue",
            action="store_true",
            help="Also write review_queue.csv.",
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Report what would be exported."
        )
        parser.add_argument("--companies", action="store_true", help="Also export companies.csv.")
        parser.add_argument("--report", action="store_true", help="Also export discovery_report.json.")
        parser.add_argument("--no-xlsx", action="store_true")

    def handle(self, *args, **options):
        config = get_config(options)
        output_dir = ensure_output_dir(options.get("output_dir") or config.export_dir)

        base = Contact.objects.all()
        if not options.get("all_contacts"):
            # The primary export holds the eligible contacts only.
            base = base.filter(
                pk__in=Contact.objects.eligible(
                    min_employees=config.min_employees,
                    max_employees=config.max_employees,
                ).values("pk")
            )

        queryset = filter_contacts(
            base,
            min_employees=options.get("min_employees"),
            max_employees=options.get("max_employees"),
            country=options.get("country"),
            region=options.get("region"),
            persona=options.get("persona"),
            industry=options.get("industry"),
            min_lead_score=options.get("min_lead_score"),
            max_lead_score=options.get("max_lead_score"),
            verification_status=options.get("verification_status"),
            hiring_relevance=options.get("hiring_relevance"),
            outreach_status=options.get("outreach_status"),
            include_suppressed=options.get("include_suppressed", False),
        ).order_by("-lead_score", "full_name")

        if options.get("dry_run"):
            self.stdout.write(
                f"dry-run: contacts={queryset.count()} "
                f"output_dir={output_dir} "
                f"eligible_only={not options.get('all_contacts')} "
                f"suppressed_included={bool(options.get('include_suppressed'))}"
            )
            return

        csv_path, csv_count = export_contacts_csv(queryset, output_dir / options["csv_name"])
        self.stdout.write(f"contacts.csv: {csv_path} rows={csv_count}")

        xlsx_path = None
        xlsx_count = csv_count
        if not options.get("no_xlsx"):
            xlsx_path, xlsx_count = export_contacts_xlsx(
                queryset, output_dir / options["xlsx_name"]
            )
            self.stdout.write(f"contacts.xlsx: {xlsx_path} rows={xlsx_count}")

        if options.get("candidates"):
            eligible_ids = set(
                Contact.objects.eligible(
                    min_employees=config.min_employees,
                    max_employees=config.max_employees,
                ).values_list("contact_id", flat=True)
            )
            candidates = [
                contact
                for contact in Contact.objects.all().order_by("-lead_score", "full_name")
                if contact.contact_id not in eligible_ids
                and not contact.opt_out
                and not contact.do_not_contact
            ]
            candidates_path, candidate_count = export_contacts_csv(
                candidates, output_dir / "candidates.csv"
            )
            self.stdout.write(f"candidates.csv: {candidates_path} rows={candidate_count}")

        if options.get("companies"):
            companies_path, company_count = export_companies_csv(
                Company.objects.all().order_by("name"), output_dir / "companies.csv"
            )
            self.stdout.write(f"companies.csv: {companies_path} rows={company_count}")

        if options.get("review_queue"):
            review_path, review_count = export_review_queue_csv(
                ReviewItem.objects.filter(status="open").order_by("created_at"),
                output_dir / "review_queue.csv",
            )
            self.stdout.write(f"review_queue.csv: {review_path} rows={review_count}")

        if options.get("report"):
            from apps.leadgen.exports import build_discovery_report, write_discovery_report

            report_path = write_discovery_report(
                output_dir / "discovery_report.json", build_discovery_report(config=config)
            )
            self.stdout.write(f"discovery_report.json: {report_path}")

        verification = verify_export_files(
            csv_path=csv_path, xlsx_path=xlsx_path, expected_rows=csv_count
        )
        if verification["ok"]:
            self.stdout.write("export verification: ok (files re-read, headers and rows match)")
        else:
            for error in verification["errors"]:
                self.stderr.write(f"export verification failed: {error}")
            raise SystemExit(1)
