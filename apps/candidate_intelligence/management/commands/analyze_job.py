"""Management command to analyze a job description."""

from django.core.management.base import BaseCommand, CommandError

from apps.application_intelligence.context.jd_intelligence import analyze_job_description


class Command(BaseCommand):
    help = "Analyze a job description and output structured analysis"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            help="Path to job description text file",
        )
        parser.add_argument(
            "--text",
            type=str,
            help="Job description text (alternative to --file)",
        )
        parser.add_argument(
            "--job-id",
            type=str,
            default="manual_001",
            help="Job ID",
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
            help="Output file for analysis (JSON)",
        )

    def handle(self, *args, **options):
        job_id = options["job_id"]
        title = options["title"]
        company = options["company"]
        output_path = options.get("output")

        # Get JD text
        if options["file"]:
            with open(options["file"], 'r') as f:
                jd_text = f.read()
        elif options["text"]:
            jd_text = options["text"]
        else:
            raise CommandError("Either --file or --text is required")

        self.stdout.write(f"Analyzing job: {job_id} - {title} at {company}")

        analysis = analyze_job_description(
            raw_text=jd_text,
            job_id=job_id,
            title=title,
            company_name=company,
        )

        # Output summary
        self.stdout.write("\n=== Job Analysis ===")
        self.stdout.write(f"Job ID: {analysis.job_id}")
        self.stdout.write(f"Title: {analysis.title}")
        self.stdout.write(f"Company: {analysis.company}")
        self.stdout.write(f"Role Family: {analysis.role_family}")
        self.stdout.write(f"Seniority: {analysis.seniority}")

        self.stdout.write(f"\nPrimary Technologies: {', '.join(analysis.primary_technologies)}")
        self.stdout.write(f"Preferred Skills: {', '.join(analysis.preferred_skills)}")

        self.stdout.write(f"\nResponsibilities ({len(analysis.responsibilities)}):")
        for i, resp in enumerate(analysis.responsibilities[:5]):
            self.stdout.write(f"  {i+1}. {resp[:100]}...")

        self.stdout.write(f"\nRequirements ({len(analysis.requirements)}):")
        for req in analysis.requirements:
            self.stdout.write(f"  - [{req.classification}] {req.description}")

        self.stdout.write(f"\nBehavioral Requirements: {', '.join(analysis.behavioral_requirements)}")
        self.stdout.write(f"Domain Requirements: {', '.join(analysis.domain_requirements)}")
        self.stdout.write(f"JD Keywords: {', '.join(analysis.jd_keywords[:15])}...")

        if output_path:
            import json
            with open(output_path, 'w') as f:
                json.dump(analysis.model_dump(mode='json'), f, indent=2, default=str)
            self.stdout.write(f"\nFull analysis saved to {output_path}")

        self.stdout.write(self.style.SUCCESS("Job analysis complete"))
