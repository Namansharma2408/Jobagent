"""Management command to display resume generation report."""

from django.core.management.base import BaseCommand, CommandError

from apps.candidate_intelligence.profile.loader import load_candidate_profile
from apps.candidate_intelligence.retrieval.retriever import create_evidence_repository
from apps.application_intelligence.context.jd_intelligence import analyze_job_description
from apps.application_intelligence.matching import match_candidate_to_job
from apps.application_intelligence.resume.intelligence import create_resume_intelligence


class Command(BaseCommand):
    help = "Display detailed resume generation report for a job"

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

    def handle(self, *args, **options):
        job_id = options["job_id"]
        title = options["title"]
        company = options["company"]

        if options["jd_file"]:
            with open(options["jd_file"], 'r') as f:
                jd_text = f.read()
        elif options["jd_text"]:
            jd_text = options["jd_text"]
        else:
            raise CommandError("Either --jd-file or --jd-text is required")

        self.stdout.write(f"Generating report for job: {job_id}")

        # Load profile
        profile = load_candidate_profile()
        evidence_repo = create_evidence_repository(profile)

        # Analyze JD
        analysis = analyze_job_description(
            raw_text=jd_text,
            job_id=job_id,
            title=title,
            company_name=company,
        )

        # Matching
        match_result = match_candidate_to_job(profile, evidence_repo, analysis)

        # Intelligence
        intelligence = create_resume_intelligence(profile, evidence_repo, analysis)
        plan = intelligence.create_resume_plan()

        # Output report
        self.stdout.write(f"\n{'='*60}")
        self.stdout.write("RESUME GENERATION REPORT")
        self.stdout.write(f"{'='*60}")

        self.stdout.write("\nJOB ANALYSIS")
        self.stdout.write(f"  Job ID: {analysis.job_id}")
        self.stdout.write(f"  Title: {analysis.title}")
        self.stdout.write(f"  Company: {analysis.company}")
        self.stdout.write(f"  Role Family: {analysis.role_family}")
        self.stdout.write(f"  Seniority: {analysis.seniority}")
        self.stdout.write(f"  Primary Tech: {', '.join(analysis.primary_technologies)}")
        self.stdout.write(f"  Preferred Skills: {', '.join(analysis.preferred_skills)}")
        self.stdout.write(f"  Requirements: {len(analysis.requirements)}")

        self.stdout.write("\nCANDIDATE-JD MATCHING")
        self.stdout.write(f"  Final Relevance Score: {match_result.final_relevance_score:.2%}")
        self.stdout.write(f"  Requirement Coverage: {match_result.requirement_coverage:.2%}")
        self.stdout.write(f"  Technical Skill Alignment: {match_result.technical_skill_alignment:.2%}")
        self.stdout.write(f"  Experience Relevance: {match_result.experience_relevance:.2%}")
        self.stdout.write(f"  Project Relevance: {match_result.project_relevance:.2%}")
        self.stdout.write(f"  Evidence Strength: {match_result.evidence_strength:.2%}")

        self.stdout.write("\nSELECTED FOR RESUME")
        self.stdout.write(f"  Experiences: {len(match_result.selected_experiences)}")
        for exp in match_result.selected_experiences:
            self.stdout.write(f"    - {exp.company}: {exp.role} ({exp.experience_type.value})")

        self.stdout.write(f"  Projects: {len(match_result.selected_projects)}")
        for proj in match_result.selected_projects:
            self.stdout.write(f"    - {proj.name} ({proj.domain})")

        self.stdout.write(f"  Skills: {len(match_result.selected_skills)}")

        self.stdout.write("\nRESUME PLAN")
        self.stdout.write(f"  Professional Summary: {plan.professional_summary[:100]}...")
        self.stdout.write(f"  Rewritten Bullets: {len(plan.rewritten_bullets)}")
        self.stdout.write(f"  Section Order: {[s.value for s in plan.reordered_sections]}")
        self.stdout.write(f"  Keyword Coverage: {plan.keyword_coverage.get('required_coverage_pct', 0):.1f}%")
        self.stdout.write(f"  Omitted Items: {len(plan.omitted_items)}")
        self.stdout.write(f"  Missing Requirements: {len(plan.missing_requirements)}")

        # Bullet details
        self.stdout.write("\nBULLET REWRITING DETAILS")
        for bullet in plan.rewritten_bullets[:5]:
            self.stdout.write(f"  - {bullet.source_entity_id}:")
            self.stdout.write(f"    Original: {bullet.original_text[:80]}...")
            self.stdout.write(f"    Tailored: {bullet.tailored_text[:80]}...")
            self.stdout.write(f"    Score: {bullet.relevance_score:.2f}, Status: {bullet.factual_validation_status}")

        self.stdout.write("\nTAILORING RATIONALE")
        self.stdout.write(f"  {plan.tailoring_rationale}")

        self.stdout.write(f"\n{'='*60}")
