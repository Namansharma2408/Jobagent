"""Management command to import candidate profile from resume file."""

from django.core.management.base import BaseCommand, CommandError

from apps.candidate_intelligence.profile.loader import ProfileLoader


class Command(BaseCommand):
    help = "Import candidate profile from resume file (PDF, DOCX, or TXT)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            required=True,
            help="Path to resume file (PDF, DOCX, or TXT)",
        )
        parser.add_argument(
            "--output",
            type=str,
            default="imported_profile.json",
            help="Output file for imported profile (JSON)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only validate, don't save",
        )

    def handle(self, *args, **options):
        file_path = options["file"]
        output_path = options["output"]
        dry_run = options["dry_run"]

        if not file_path:
            raise CommandError("File path is required")

        self.stdout.write(f"Importing resume from {file_path}...")

        loader = ProfileLoader()

        try:
            profile, conflicts = loader.ingest_resume_file(file_path)
        except Exception as e:
            raise CommandError(f"Failed to ingest resume: {e}")

        self.stdout.write("Profile imported successfully")
        self.stdout.write(f"Name: {profile.identity.full_name}")
        self.stdout.write(f"Email: {profile.contact.email}")
        self.stdout.write(f"Education: {len(profile.education)}")
        self.stdout.write(f"Employment: {len(profile.employment)}")
        self.stdout.write(f"Projects: {len(profile.projects)}")
        self.stdout.write(f"Skills: {len(profile.skills)}")
        self.stdout.write(f"Version history: {len(profile.version_history)} versions")

        if conflicts:
            self.stdout.write(self.style.WARNING(f"Conflicts detected: {len(conflicts)}"))
            for c in conflicts:
                self.stdout.write(f"  - {c['field']}: {c['resolution']}")
        else:
            self.stdout.write(self.style.SUCCESS("No conflicts detected"))

        if not dry_run:
            import json
            with open(output_path, 'w') as f:
                json.dump(profile.model_dump(mode='json'), f, indent=2, default=str)
            self.stdout.write(f"Profile saved to {output_path}")
        else:
            self.stdout.write("Dry run - not saving")
