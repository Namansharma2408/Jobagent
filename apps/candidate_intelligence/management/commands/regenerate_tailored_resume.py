"""Management command to regenerate tailored resume."""

from django.core.management.base import BaseCommand, CommandError

from apps.candidate_intelligence.profile.loader import load_candidate_profile
from apps.candidate_intelligence.retrieval.retriever import create_evidence_repository
from apps.application_intelligence.context.jd_intelligence import analyze_job_description
from apps.application_intelligence.resume.intelligence import create_resume_intelligence
from apps.application_intelligence.resume.tailor import ResumeTailor
from apps.application_intelligence.resume.renderers import render_resume_to_pdf, render_resume_dry_run


class Command(BaseCommand):
    help = "Regenerate tailored resume for a job (e.g., after profile update)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--job-id",
            type=str,
            required=True,
            help="Job ID",
        )
        parser.add_argument(
            "--jd-file",
            type=str,
            help="Path to job description text file",
        )
        parser.add_argument(
            "--jd-text",
            type=str,
            help="Job description text",
        )
        parser.add_argument(
            "--title",
            type=str,
            default="",
            help="Job title",
        )
        parser.add_argument(
            "--company",
            type=str,
            default="",
            help="Company name",
        )
        parser.add_argument(
            "--output",
            type=str,
            default="/tmp/tailored_resume_regen.pdf",
            help="Output PDF path",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Generate LaTeX only",
        )
        parser.add_argument(
            "--no-validate",
            action="store_true",
            help="Skip PDF validation",
        )
        parser.add_argument(
            "--max-pages",
            type=int,
            default=2,
            help="Maximum pages",
        )

    def handle(self, *args, **options):
        self.stderr.write(self.style.WARNING(
            "WARNING: this legacy pipeline rewrites bullets and has been observed appending "
            "JD technologies to unrelated bullets (KNOWN_ISSUES #K25). Do not upload its output. "
            "Use `python manage.py tailor_resume`, which only reorders data/resume.tex."
        ))
        job_id = options["job_id"]
        title = options["title"]
        company = options["company"]
        output_path = options["output"]
        dry_run = options["dry_run"]
        no_validate = options["no_validate"]
        max_pages = options["max_pages"]

        if options["jd_file"]:
            with open(options["jd_file"], 'r') as f:
                jd_text = f.read()
        elif options["jd_text"]:
            jd_text = options["jd_text"]
        else:
            raise CommandError("Either --jd-file or --jd-text is required")

        self.stdout.write(f"Regenerating tailored resume for job: {job_id}")

        # Load profile (may have been updated)
        profile = load_candidate_profile()
        evidence_repo = create_evidence_repository(profile)

        # Re-analyze JD
        self.stdout.write("Re-analyzing job description...")
        analysis = analyze_job_description(
            raw_text=jd_text,
            job_id=job_id,
            title=title,
            company_name=company,
        )

        # Regenerate
        self.stdout.write("Regenerating resume...")
        intelligence = create_resume_intelligence(profile, evidence_repo, analysis)
        plan = intelligence.create_resume_plan()

        tailor = ResumeTailor(profile, evidence_repo)
        tailored, _ = tailor.tailor_with_intelligence(analysis)

        if dry_run:
            success, msg = render_resume_dry_run(tailored, "/tmp")
            if success:
                self.stdout.write(self.style.SUCCESS(f"LaTeX regenerated: {msg}"))
            else:
                self.stdout.write(self.style.ERROR(f"Failed: {msg}"))
        else:
            success, report, msg = render_resume_to_pdf(
                tailored,
                output_path,
                validate=not no_validate,
                max_pages=max_pages,
            )
            if success:
                self.stdout.write(self.style.SUCCESS(f"PDF regenerated: {msg}"))
                if report:
                    self.stdout.write(f"Validation: {'PASSED' if report.passed else 'FAILED'}")
                    self.stdout.write(f"  ATS score: {report.ats_score:.2f}")
                    self.stdout.write(f"  Fact score: {report.overall_fact_score:.2f}")
            else:
                self.stdout.write(self.style.ERROR(f"Failed: {msg}"))
