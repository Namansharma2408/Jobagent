import importlib.util
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import connection

from apps.core.config import settings


class Command(BaseCommand):
    help = "Lightweight health check: DB, profiles, Playwright, config."

    def handle(self, *args, **options):
        ok = True

        try:
            with connection.cursor() as cur:
                cur.execute("SELECT 1")
            self.stdout.write("Database:                OK")
        except Exception as exc:
            ok = False
            self.stdout.write(f"Database:                FAIL ({exc})")

        for role, path in (
            ("Application profile", settings.application_profile_dir),
            ("Discovery profile", settings.discovery_profile_dir),
        ):
            try:
                Path(path).expanduser().mkdir(parents=True, exist_ok=True)
                self.stdout.write(f"{role}: OK ({path})")
            except Exception as exc:
                ok = False
                self.stdout.write(f"{role}: FAIL ({exc})")

        try:
            spec = importlib.util.find_spec("playwright")
            self.stdout.write(
                "Playwright:              OK" if spec else "Playwright: FAIL"
            )
            ok = ok and spec is not None
        except Exception:
            ok = False

        knowledge = Path("data/knowledge")
        self.stdout.write(
            "Knowledge artifacts:    OK"
            if knowledge.exists()
            else "Knowledge artifacts:    MISSING (data/knowledge)"
        )
        raise SystemExit(0 if ok else 1)
