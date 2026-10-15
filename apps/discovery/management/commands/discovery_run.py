from django.core.management.base import BaseCommand, CommandError

from apps.discovery.planner import build_search_plan
from apps.discovery.providers.fake import FakeDiscoveryProvider
from apps.discovery.service import run_discovery
from apps.configs.models import JobAgentConfig


class Command(BaseCommand):
    help = "Run the discovery pipeline (search -> normalize -> dedup -> score)."

    def add_arguments(self, parser):
        parser.add_argument("--provider", default=None)
        parser.add_argument("--use-fake", action="store_true")

    def handle(self, *args, **options):
        config = JobAgentConfig.get_config()
        search_config = {
            "keywords": config.keywords,
            "locations": config.locations or [],
            "location": config.location,
            "remote_only": config.remote_only,
            "job_types": config.job_types,
            "experience_levels": config.experience_levels,
        }
        if options["provider"]:
            search_config["providers"] = [options["provider"]]
        plan = build_search_plan(search_config)
        providers = {}
        if options["use_fake"]:
            providers["fake"] = FakeDiscoveryProvider()
        else:
            raise CommandError(
                "Real providers are adapters to existing boards; pass --use-fake for the built-in demo provider."
            )
        run = run_discovery(plan=[q for q in plan if q.provider in providers], providers=providers)
        self.stdout.write(
            f"run={run.run_id} status={run.status} candidates={run.candidates} "
            f"unique={run.unique_jobs} duplicates={run.duplicates} filtered={run.filtered} ready={run.ready} failures={run.failures}"
        )
