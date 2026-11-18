"""Management command for email discovery statistics."""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db.models import Count, Avg

from apps.leadgen.models import Contact
from apps.email_discovery.models import (
    EmailCandidate,
    EmailDiscoveryRun,
    CompanyEmailPattern,
    EmailVerificationResult,
)


class Command(BaseCommand):
    help = "Show email discovery statistics"

    def add_arguments(self, parser):
        parser.add_argument(
            "--detailed",
            action="store_true",
            help="Show detailed breakdown",
        )
        parser.add_argument(
            "--export",
            type=str,
            help="Export statistics to CSV file",
        )

    def handle(self, *args, **options):
        self.show_overview()

        if options["detailed"]:
            self.show_detailed_breakdown()

        if options["export"]:
            self.export_stats(options["export"])

    def show_overview(self):
        """Show high-level statistics."""
        total_contacts = Contact.objects.count()
        total_candidates = EmailCandidate.objects.count()

        # Verification status breakdown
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
        unknown = EmailCandidate.objects.filter(
            verification_status="unknown"
        ).count()

        # Discovery method breakdown
        method_stats = EmailCandidate.objects.values("discovery_method").annotate(
            count=Count("candidate_id")
        ).order_by("-count")

        # Average confidence scores
        avg_scores = EmailCandidate.objects.aggregate(
            avg_discovery=Avg("discovery_confidence"),
            avg_identity=Avg("identity_confidence"),
            avg_verification=Avg("verification_confidence"),
        )

        self.stdout.write(self.style.HTTP_INFO("=== Email Discovery Overview ==="))
        self.stdout.write(f"Total contacts in system: {total_contacts}")
        self.stdout.write(f"Total email candidates: {total_candidates}")
        self.stdout.write("")
        self.stdout.write(self.style.HTTP_INFO("Verification Status:"))
        self.stdout.write(f"  Verified (safe): {verified}")
        self.stdout.write(f"    SMTP-verified: {safe}")
        self.stdout.write(f"  Risky (pattern/catch-all): {risky}")
        self.stdout.write(f"  Bad (invalid/disposable): {bad}")
        self.stdout.write(f"  Unknown: {unknown}")

        self.stdout.write(self.style.HTTP_INFO("\nBy Discovery Method:"))
        for m in method_stats:
            self.stdout.write(f"  {m['discovery_method']}: {m['count']}")

        self.stdout.write(self.style.HTTP_INFO("\nAverage Confidence Scores:"))
        self.stdout.write(f"  Discovery: {avg_scores['avg_discovery']:.2f}")
        self.stdout.write(f"  Identity: {avg_scores['avg_identity']:.2f}")
        self.stdout.write(f"  Verification: {avg_scores['avg_verification']:.2f}")

        # Recent runs
        recent_runs = EmailDiscoveryRun.objects.order_by("-started_at")[:5]
        if recent_runs:
            self.stdout.write(self.style.HTTP_INFO("\nRecent Runs:"))
            for run in recent_runs:
                self.stdout.write(
                    f"  {run.run_id}: {run.status} - "
                    f"{run.emails_discovered} discovered, "
                    f"{run.emails_verified} verified "
                    f"({run.emails_safe} safe, {run.emails_risky} risky, {run.emails_bad} bad)"
                )

    def show_detailed_breakdown(self):
        """Show detailed statistics."""
        # Company pattern stats
        pattern_count = CompanyEmailPattern.objects.count()
        patterns_with_examples = CompanyEmailPattern.objects.exclude(
            supporting_examples=[]
        ).count()

        self.stdout.write(self.style.HTTP_INFO("\n=== Company Email Patterns ==="))
        self.stdout.write(f"Total learned patterns: {pattern_count}")
        self.stdout.write(f"Patterns with supporting examples: {patterns_with_examples}")

        top_patterns = CompanyEmailPattern.objects.order_by("-confidence")[:10]
        for p in top_patterns:
            examples = len(p.supporting_examples or [])
            self.stdout.write(
                f"  {p.pattern} @ {p.domain} (confidence: {p.confidence:.2f}, examples: {examples})"
            )

        # Verification result details
        self.stdout.write(self.style.HTTP_INFO("\n=== Verification Details ==="))
        mx_results = EmailVerificationResult.objects.values("mx_exists").annotate(
            count=Count("result_id")
        )
        for r in mx_results:
            self.stdout.write(f"  MX exists: {r['mx_exists']} - {r['count']}")

        catch_all = EmailVerificationResult.objects.filter(catch_all=True).count()
        smtp_verified = EmailVerificationResult.objects.filter(smtp_verified=True).count()
        gravatar = EmailVerificationResult.objects.filter(gravatar_exists=True).count()
        disposable = EmailVerificationResult.objects.filter(disposable=True).count()

        self.stdout.write(f"  Catch-all domains: {catch_all}")
        self.stdout.write(f"  SMTP verified: {smtp_verified}")
        self.stdout.write(f"  Gravatar confirmed: {gravatar}")
        self.stdout.write(f"  Disposable domains: {disposable}")

        # Contacts without any candidates
        contacts_without_emails = Contact.objects.exclude(
            email_candidates__isnull=False
        ).count()
        self.stdout.write(f"\nContacts without email candidates: {contacts_without_emails}")

    def export_stats(self, filepath: str):
        """Export statistics to CSV."""
        import csv

        with open(filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Metric", "Value"])

            # Overview
            total_contacts = Contact.objects.count()
            total_candidates = EmailCandidate.objects.count()
            writer.writerow(["Total Contacts", total_contacts])
            writer.writerow(["Total Email Candidates", total_candidates])

            # Verification status
            for status, label in [
                ("verified", "Verified (SMTP)"),
                ("publicly_confirmed", "Publicly Confirmed"),
                ("pattern_guess", "Pattern Guess"),
                ("catch_all_guess", "Catch-all Guess"),
                ("mx_valid", "MX Valid"),
                ("syntax_valid", "Syntax Valid"),
                ("unknown", "Unknown"),
                ("invalid", "Invalid"),
                ("bad", "Bad"),
            ]:
                count = EmailCandidate.objects.filter(verification_status=status).count()
                writer.writerow([label, count])

            # Discovery methods
            writer.writerow([])
            writer.writerow(["Discovery Method", "Count"])
            for m in EmailCandidate.objects.values("discovery_method").annotate(
                count=Count("candidate_id")
            ).order_by("-count"):
                writer.writerow([m["discovery_method"], m["count"]])

            # Company patterns
            writer.writerow([])
            writer.writerow(["Company Domain", "Pattern", "Confidence", "Examples"])
            for p in CompanyEmailPattern.objects.order_by("-confidence"):
                examples = len(p.supporting_examples or [])
                writer.writerow([p.domain, p.pattern, f"{p.confidence:.2f}", examples])

        self.stdout.write(self.style.SUCCESS(f"Statistics exported to {filepath}"))