"""Export the manual review queue.

    python manage.py export_review_queue
    python manage.py export_review_queue --output-dir data/leadgen_exports
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.leadgen.cli import add_config_argument, ensure_output_dir, get_config
from apps.leadgen.exports import export_review_queue_csv
from apps.leadgen.models import ReviewItem


class Command(BaseCommand):
    help = "Export the records that need manual validation."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument("--output-dir", default=None)
        parser.add_argument("--name", default="review_queue.csv")
        parser.add_argument("--status", default="open")
        parser.add_argument("--include-resolved", action="store_true")
        parser.add_argument(
            "--dry-run", action="store_true", help="Report what would be exported."
        )

    def handle(self, *args, **options):
        config = get_config(options)
        output_dir = ensure_output_dir(options.get("output_dir") or config.export_dir)
        queryset = ReviewItem.objects.all()
        if not options.get("include_resolved"):
            queryset = queryset.filter(status=options.get("status") or "open")
        if options.get("dry_run"):
            self.stdout.write(
                f"dry-run: review_items={queryset.count()} output_dir={output_dir}"
            )
            return
        path, count = export_review_queue_csv(
            queryset.order_by("subject_type", "reason"), output_dir / options["name"]
        )
        self.stdout.write(f"review_queue.csv: {path} rows={count}")