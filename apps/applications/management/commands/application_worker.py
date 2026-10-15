from django.core.management.base import BaseCommand

from apps.applications.worker import ApplicationWorker
from apps.applications.providers.fake import FakeApplicationProvider


class Command(BaseCommand):
    help = "Process queued ready-to-apply jobs via application providers."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=1)
        parser.add_argument("--use-fake", action="store_true")

    def handle(self, *args, **options):
        providers = {}
        if options["use_fake"]:
            providers["fake"] = FakeApplicationProvider()
        worker = ApplicationWorker(providers)
        processed = worker.run_once(limit=options["limit"])
        self.stdout.write(f"processed={processed}")
