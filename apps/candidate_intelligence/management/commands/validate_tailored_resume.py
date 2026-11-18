"""Management command to validate tailored resume."""

from django.core.management.base import BaseCommand, CommandError

from apps.application_intelligence.resume.renderers import PDFValidator
from apps.application_intelligence.resume.schemas import TailoredResume


class Command(BaseCommand):
    help = "Validate a generated tailored resume PDF"

    def add_arguments(self, parser):
        parser.add_argument(
            "--pdf",
            type=str,
            required=True,
            help="Path to tailored resume PDF",
        )
        parser.add_argument(
            "--max-pages",
            type=int,
            default=2,
            help="Maximum allowed pages",
        )

    def handle(self, *args, **options):
        pdf_path = options["pdf"]
        max_pages = options["max_pages"]

        import os
        if not os.path.exists(pdf_path):
            raise CommandError(f"PDF file not found: {pdf_path}")

        self.stdout.write(f"Validating resume: {pdf_path}")

        # Create a dummy tailored resume for validation
        from apps.candidate_intelligence.profile.loader import load_candidate_profile
        from apps.candidate_intelligence.retrieval.retriever import create_evidence_repository

        profile = load_candidate_profile()
        evidence_repo = create_evidence_repository(profile)

        # We need the tailored resume object for validation
        # For now, create a minimal one
        from apps.application_intelligence.resume.schemas import ResumeSection, SectionTailoring, TailoringAction

        # Extract text to check
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            full_text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    full_text += page_text + "\n"

        # Validate
        validator = PDFValidator(max_pages=max_pages)

        # Create minimal tailored resume for validation
        tailored = TailoredResume(
            resume_id="validation_check",
            master_resume_id="master",
            job_id="validation",
            job_title="Validation",
            company_name="Validation",
            full_text=full_text,
            sections={
                ResumeSection.SUMMARY: SectionTailoring(
                    section=ResumeSection.SUMMARY,
                    original_content="",
                    tailored_content=full_text,
                    actions=[TailoringAction.KEEP],
                ),
            },
            evidence_ids_used=[],
        )

        report = validator.validate(pdf_path, tailored)

        self.stdout.write("\n=== Validation Report ===")
        self.stdout.write(f"Passed: {'YES' if report.passed else 'NO'}")
        self.stdout.write(f"ATS Score: {report.ats_score:.2f}")
        self.stdout.write(f"Fact Score: {report.overall_fact_score:.2f}")

        if report.issues:
            self.stdout.write(f"\nIssues ({len(report.issues)}):")
            for issue in report.issues:
                self.stdout.write(f"  - {issue}")

        if report.warnings:
            self.stdout.write(f"\nWarnings ({len(report.warnings)}):")
            for warning in report.warnings:
                self.stdout.write(f"  - {warning}")

        # Page count
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            page_count = len(pdf.pages)
            self.stdout.write(f"\nPage Count: {page_count} (max: {max_pages})")
            if page_count > max_pages:
                self.stdout.write(self.style.ERROR(f"  EXCEEDS MAXIMUM by {page_count - max_pages} page(s)"))
            else:
                self.stdout.write(self.style.SUCCESS("  Within limit"))

        if report.passed:
            self.stdout.write(self.style.SUCCESS("\nValidation PASSED"))
        else:
            self.stdout.write(self.style.ERROR("\nValidation FAILED"))
