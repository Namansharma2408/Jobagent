"""Run the background Google Forms application worker.

Usage:
    python manage.py run_google_forms_worker
    python manage.py run_google_forms_worker --once
    python manage.py run_google_forms_worker --workers 2
"""

from __future__ import annotations

import signal
import threading

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Process queued Google Forms applications in the background."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process all currently pending items once, then exit.",
        )
        parser.add_argument(
            "--workers",
            type=int,
            default=None,
            help="Override GOOGLE_FORMS_WORKERS.",
        )

    def handle(self, *args, **options):
        from apps.external_applications.google_forms.worker import (
            run,
            run_once,
        )

        if options.get("once"):
            count = run_once(workers=options.get("workers"))
            self.stdout.write(
                f"Processed {count} queued application(s)."
            )
            return

        stop = threading.Event()

        def _stop(signum, frame):
            stop.set()

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)

        self.stdout.write(
            "Google Forms worker started. Press Ctrl+C to stop."
        )
        run(stop, workers=options.get("workers"))
