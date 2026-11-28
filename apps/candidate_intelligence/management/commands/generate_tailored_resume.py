"""Management command to generate tailored resume for a job."""

from django.core.management.base import BaseCommand, CommandError

from apps.candidate_intelligence.profile.loader import load_candidate_profile
from apps.candidate_intelligence.retrieval.retriever import create_evidence_repository
from apps.application_intelligence.context.jd_intelligence import analyze_job_description
from apps.application_intelligence.resume.tailor import ResumeTailor
from apps.application_intelligence.resume.renderers import render_resume_to_pdf, render_resume_dry_run


class Command(BaseCommand):
    help = "Generate tailored resume for a specific job"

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
            help="Job description text (alternative to --jd-file)",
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
            default="/tmp/tailored_resume.pdf",
            help="Output PDF path",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Generate LaTeX only, don't compile to PDF",
        )
        parser.add_argument(
            "--no-validate",
            action="store_true",
            help="Skip PDF validation",
        )
        parser.add_argument(
            "--template",
            type=str,
            default=None,
            help="Path to the user LaTeX template (defaults to data/resume.tex)",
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
        template_path = options.get("template")

        # Get JD text
        if options["jd_file"]:
            with open(options["jd_file"], 'r') as f:
                jd_text = f.read()
        elif options["jd_text"]:
            jd_text = options["jd_text"]
        else:
            raise CommandError("Either --jd-file or --jd-text is required")

        self.stdout.write(f"Generating tailored resume for job: {job_id}")

        # Load profile
        profile = load_candidate_profile()
        evidence_repo = create_evidence_repository(profile)

        # Analyze JD
        self.stdout.write("Analyzing job description...")
        analysis = analyze_job_description(
            raw_text=jd_text,
            job_id=job_id,
            title=title,
            company_name=company,
        )

        # Generate the plan and TailoredResume exactly once. The returned plan is
        # the authoritative plan used to build the content passed to the renderer.
        self.stdout.write("Creating canonical resume plan and tailored content...")
        tailor = ResumeTailor(profile, evidence_repo)
        tailored, plan = tailor.tailor_with_intelligence(analysis)

        self.stdout.write(f"  Professional summary: {plan.professional_summary[:80]}...")
        self.stdout.write(f"  Selected experiences: {len(plan.selected_experiences)}")
        self.stdout.write(f"  Selected projects: {len(plan.selected_projects)}")
        self.stdout.write(f"  Rewritten bullets: {len(plan.rewritten_bullets)}")
        self.stdout.write(f"  Keyword coverage: {plan.keyword_coverage.get('required_coverage_pct', 0):.1f}%")

        # Render
        if dry_run:
            self.stdout.write("Generating LaTeX (dry run)...")
            success, msg = render_resume_dry_run(tailored, "/tmp")
            if success:
                self.stdout.write(self.style.SUCCESS(f"LaTeX generated: {msg}"))
            else:
                self.stdout.write(self.style.ERROR(f"Failed: {msg}"))
        else:
            self.stdout.write(f"Rendering PDF to {output_path}...")
            success, report, msg = render_resume_to_pdf(
                tailored,
                output_path,
                template_dir=template_path,
                validate=not no_validate,
                max_pages=2,
            )
            if success:
                self.stdout.write(self.style.SUCCESS(f"PDF generated: {msg}"))
                if report:
                    self.stdout.write(f"Validation: {'PASSED' if report.passed else 'FAILED'}")
                    self.stdout.write(f"  ATS score: {report.ats_score:.2f}")
                    self.stdout.write(f"  Fact score: {report.overall_fact_score:.2f}")
                    if report.issues:
                        self.stdout.write(f"  Issues: {report.issues}")
                    if report.warnings:
                        self.stdout.write(f"  Warnings: {report.warnings}")
            else:
                self.stdout.write(self.style.ERROR(f"Failed: {msg}"))
