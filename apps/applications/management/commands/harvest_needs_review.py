"""Harvest unresolved questions from all needs_review applications.

Usage:
    NEEDS_REVIEW_HARVEST_ONLY=true python manage.py harvest_needs_review --limit 5
    NEEDS_REVIEW_HARVEST_ONLY=true python manage.py harvest_needs_review --no-browser
"""

from __future__ import annotations

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Read-only harvest of unresolved questions from needs_review applications."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None)
        parser.add_argument("--output-dir", default="data/harvested_questions")
        parser.add_argument("--no-browser", action="store_true", help="Telemetry-only pass (no browser).")
        parser.add_argument("--from-records", default=None, help="Rebuild aggregation from records_partial.jsonl without browser.")
        parser.add_argument("--headed", action="store_true", help="Show the browser.")

    def handle(self, *args, **options):
        from apps.applications.harvest import run_harvest

        run_harvest(
            limit=options.get("limit"),
            output_dir=options.get("output_dir"),
            use_browser=not options.get("no_browser"),
            headless=not options.get("headed"),
            records_path=options.get("from_records"),
        )
