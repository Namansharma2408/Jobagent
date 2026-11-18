"""Management command to validate candidate profile."""

from django.core.management.base import BaseCommand

from apps.candidate_intelligence.profile.loader import load_candidate_profile
from apps.candidate_intelligence.retrieval.retriever import create_evidence_repository


class Command(BaseCommand):
    help = "Validate candidate profile for completeness and consistency"

    def add_arguments(self, parser):
        parser.add_argument(
            "--profile",
            type=str,
            help="Path to profile JSON file (optional, uses default if not provided)",
        )

    def handle(self, *args, **options):
        profile_path = options.get("profile")

        if profile_path:
            import json
            from apps.candidate_intelligence.profile.schemas import CandidateProfile
            with open(profile_path) as f:
                data = json.load(f)
            profile = CandidateProfile(**data)
            self.stdout.write(f"Loaded profile from {profile_path}")
        else:
            profile = load_candidate_profile()
            self.stdout.write("Loaded default profile from config sources")

        # Validate
        self.stdout.write("\n=== Profile Validation ===")
        self.stdout.write(f"Name: {profile.identity.full_name}")
        self.stdout.write(f"Email: {profile.contact.email}")
        self.stdout.write(f"Phone: {profile.contact.phone}")
        self.stdout.write(f"LinkedIn: {profile.contact.linkedin}")
        self.stdout.write(f"GitHub: {profile.contact.github}")

        self.stdout.write(f"\nEducation: {len(profile.education)} entries")
        for edu in profile.education:
            self.stdout.write(f"  - {edu.institution}: {edu.degree} ({edu.completion_status})")

        self.stdout.write(f"\nEmployment: {len(profile.employment)} entries")
        for emp in profile.employment:
            status = "Current" if emp.is_current else "Ended"
            self.stdout.write(f"  - {emp.company}: {emp.role} ({status})")
            self.stdout.write(f"    Technologies: {', '.join(emp.technologies)}")
            self.stdout.write(f"    Bullets: {len(emp.responsibilities)} responsibilities, {len(emp.achievements)} achievements")

        self.stdout.write(f"\nProjects: {len(profile.projects)} entries")
        for proj in profile.projects:
            self.stdout.write(f"  - {proj.name} ({proj.domain})")
            self.stdout.write(f"    Technologies: {', '.join(proj.technologies)}")
            self.stdout.write(f"    Outcomes: {len(proj.outcomes)}")
            if proj.verified_metrics:
                self.stdout.write(f"    Metrics: {proj.verified_metrics}")

        self.stdout.write(f"\nSkills: {len(profile.skills)} entries")
        for skill in profile.skills[:10]:
            self.stdout.write(f"  - {skill.name} ({skill.category})")
        if len(profile.skills) > 10:
            self.stdout.write(f"  ... and {len(profile.skills) - 10} more")

        self.stdout.write(f"\nAchievements: {len(profile.achievements)} entries")
        for ach in profile.achievements:
            self.stdout.write(f"  - {ach.title} ({ach.category})")

        self.stdout.write(f"\nWork Authorization: {len(profile.work_authorization)} countries")
        for wa in profile.work_authorization:
            self.stdout.write(f"  - {wa.country}: {wa.authorization_status.value}")

        # Check evidence repo
        evidence_repo = create_evidence_repository(profile)
        self.stdout.write(f"\nEvidence Repository: {len(evidence_repo.evidence)} records")
        for etype, ids in evidence_repo.by_entity_type.items():
            self.stdout.write(f"  - {etype}: {len(ids)}")

        # Conflicts
        if profile.known_conflicts:
            self.stdout.write(f"\nKnown Conflicts: {len(profile.known_conflicts)}")
            for c in profile.known_conflicts:
                self.stdout.write(f"  - {c['field']}: {c['resolution']}")
        else:
            self.stdout.write("\nNo known conflicts")

        # Version history
        self.stdout.write(f"\nVersion History: {len(profile.version_history)} versions")
        for v in profile.version_history:
            self.stdout.write(f"  - {v.version_id}: {v.description} (by {v.generator})")

        self.stdout.write(self.style.SUCCESS("\nProfile validation complete"))
