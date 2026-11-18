"""YC/Waas company discovery (Phase 1).

Examples:

    # Offline: parse a saved directory capture (no network, no browser)
    python manage.py company_intel_discover --from-file capture.html --dry-run

    # Live: fetch the Waas directory through the discovery browser profile.
    # Requires a one-time manual Waas sign-in inside the discovery profile.
    python manage.py company_intel_discover --limit 25

    # Live + hydrate each company from its detail page (jobs + founders)
    python manage.py company_intel_discover --company-details

    # Interactive login flow (NEW): guided manual authentication
    JOBAGENT_WAAS_AUTHORIZED_BROWSER=1 python manage.py company_intel_discover \
        --interactive-login --limit 25 --company-details --ingest-jobs
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.company_intel.discovery import (
    DiscoveryCollection,
    collect_in_thread,
    collect_sightings,
    persist_discovery_results,
    record_source_failure,
)
from apps.company_intel.models import CompanySource
from apps.company_intel.sources.base import SourceError
from apps.company_intel.sources.workatastartup import (
    DIRECTORY_URL,
    DiscoveryResult,
    WaasAdapterConfig,
    WaasAuthOutcome,
    WorkAtAStartupAdapter,
    run_interactive_discovery,
)


class Command(BaseCommand):
    help = "Discover YC companies from Work at a Startup (no applications)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--from-file",
            type=Path,
            default=None,
            help="Parse a saved directory capture instead of fetching live.",
        )
        parser.add_argument(
            "--from-detail-file",
            type=Path,
            default=None,
            help="Parse a saved company detail capture (offline hydration).",
        )
        parser.add_argument("--limit", type=int, default=None)
        parser.add_argument(
            "--company-details",
            action="store_true",
            help="Also fetch each company's detail page (jobs + founders).",
        )
        parser.add_argument(
            "--ingest-jobs",
            action="store_true",
            help="Create DiscoveredJob rows and canonical opportunities.",
        )
        parser.add_argument(
            "--enrich",
            action="store_true",
            help="Enrich synced companies with website/careers/ATS detection.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Resolve and count without writing.",
        )
        parser.add_argument(
            "--headful",
            action="store_true",
            help="Run the discovery browser with a visible window.",
        )
        parser.add_argument(
            "--validate-access",
            action="store_true",
            help="Only probe source access; never writes.",
        )
        # New interactive login options
        parser.add_argument(
            "--interactive-login",
            action="store_true",
            help=(
                "Run interactive authentication flow. Requires "
                "JOBAGENT_WAAS_AUTHORIZED_BROWSER=1. The operator logs in "
                "manually in the visible browser window; the agent then takes "
                "over for discovery."
            ),
        )
        parser.add_argument(
            "--auth-timeout",
            type=int,
            default=300,
            help="Timeout in seconds for interactive authentication (default: 300).",
        )
        parser.add_argument(
            "--cdp-url",
            type=str,
            default=None,
            help="Attach to an existing authenticated Chrome CDP endpoint.",
        )

    def handle(self, *args, **options):
        # Validate interactive login prerequisites.
        if options["interactive_login"]:
            if os.getenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "").strip().lower() not in {
                "1",
                "true",
                "yes",
                "on",
            }:
                raise CommandError(
                    "Interactive login requires JOBAGENT_WAAS_AUTHORIZED_BROWSER=1. "
                    "Set this environment variable to enable the authorized browser flow."
                )
            if options["from_file"] or options["from_detail_file"]:
                raise CommandError(
                    "--interactive-login cannot be used with --from-file or --from-detail-file"
                )

        if options["dry_run"]:
            # Dry-run is fully write-free, including the registry seed.
            source = CompanySource(
                provider="workatastartup",
                name="waas-directory",
                title="Work at a Startup — company directory",
                base_url=DIRECTORY_URL,
                requires_login=True,
                discovery_method=CompanySource.DiscoveryMethod.BROWSER,
            )
        else:
            source, _ = CompanySource.objects.get_or_create(
                provider="workatastartup",
                name="waas-directory",
                defaults={
                    "title": "Work at a Startup — company directory",
                    "base_url": DIRECTORY_URL,
                    "requires_login": True,
                    "discovery_method": CompanySource.DiscoveryMethod.BROWSER,
                },
            )

        if options["from_file"] is not None:
            payload = Path(options["from_file"]).read_text(encoding="utf-8")

            def fetch(_url: str) -> str:
                return payload

            adapter = WorkAtAStartupAdapter(fetch=fetch)
            self._run(
                lambda: collect_sightings(
                    adapter,
                    limit=options["limit"],
                    fetch_details=options["company_details"],
                ),
                source=source,
                options=options,
            )
            return

        if options["from_detail_file"] is not None:
            payload = Path(options["from_detail_file"]).read_text(encoding="utf-8")

            def fetch(_url: str) -> str:
                return payload

            adapter = WorkAtAStartupAdapter(fetch=fetch)
            try:
                sighting = adapter.get_company_details("finku")
            except SourceError as exc:
                raise CommandError(str(exc)) from exc
            self.stdout.write(
                json.dumps(self._sighting_dict(sighting), indent=2, default=str)
            )
            return

        if options["validate_access"]:
            # Probe with the configured mode (legacy or authenticated).
            ok = self._probe_source_access(
                headless=not options["headful"],
                use_authenticated=options["interactive_login"],
            )
            self.stdout.write(f"source_access={'ok' if ok else 'blocked'}")
            if not ok:
                raise CommandError(
                    "Work at a Startup access unavailable. "
                    "If using --interactive-login, ensure you are signed in. "
                    "Otherwise, sign into Waas once inside the discovery browser profile, then retry."
                )
            return

        # Interactive login flow (new primary path).
        if options["interactive_login"]:
            self._run_interactive(
                source=source,
                options=options,
            )
            return

        # Legacy live mode (backward compatible).
        self._run(
            lambda: collect_in_thread(
                lambda: self._collect_live(
                    headless=not options["headful"], options=options
                )
            ),
            source=source,
            options=options,
        )

    def _run_interactive(self, *, source, options) -> None:
        """Run the interactive discovery flow with manual authentication."""

        headless = False
        auth_timeout = options["auth_timeout"]

        self.stdout.write(
            f"Starting interactive Waas discovery (headless={headless}, "
            f"auth_timeout={auth_timeout}s)..."
        )

        result = run_interactive_discovery(
            limit=options["limit"],
            company_details=options["company_details"],
            ingest_jobs=options["ingest_jobs"],
            dry_run=options["dry_run"],
            headless=headless,
            auth_timeout_s=auth_timeout,
            cdp_url=options.get("cdp_url"),
        )

        # Display results.
        self._display_result(result)

        # Exit with appropriate code.
        if result.outcome not in (
            WaasAuthOutcome.SUCCESS,
            WaasAuthOutcome.EMPTY_SUCCESS,
            WaasAuthOutcome.PARTIAL,
        ):
            raise CommandError(f"Discovery failed: {result.message}")

    def _display_result(self, result: DiscoveryResult) -> None:
        """Display the discovery result in a human-readable format."""
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("WORK AT A STARTUP DISCOVERY RESULT")
        self.stdout.write("=" * 60)
        self.stdout.write(f"Outcome:      {result.outcome.value}")
        self.stdout.write(f"Message:      {result.message}")
        if result.session:
            self.stdout.write(f"Session:      {result.session.state}")
            if result.session.reason:
                self.stdout.write(f"  Reason:     {result.session.reason}")
        if result.stats:
            self.stdout.write("\nPersistence stats:")
            for key, value in result.stats.items():
                self.stdout.write(f"  {key}: {value}")
        self.stdout.write("=" * 60 + "\n")

    def _probe_source_access(self, *, headless: bool, use_authenticated: bool) -> bool:
        """Probe source access using the specified mode."""
        from apps.company_intel.sources.waas_site import waas_browser_fetcher
        from apps.company_intel.sources.waas_browser import waas_authenticated_browser

        if use_authenticated:
            try:
                with waas_authenticated_browser(headless=headless) as browser:
                    _, session = browser.fetch_directory()
                return session.is_usable
            except Exception:
                return False
        else:
            with waas_browser_fetcher(headless=headless) as fetch:
                adapter = WorkAtAStartupAdapter(fetch=fetch)
                return adapter.validate_source_access()

    @staticmethod
    def _collect_live(*, headless: bool, options) -> DiscoveryCollection:
        """Collect Waas data using the selected browser mode."""

        cdp_url = options.get("cdp_url")

        if cdp_url:
            if os.getenv("JOBAGENT_WAAS_AUTHORIZED_BROWSER", "").strip().lower() not in {
                "1", "true", "yes", "on",
            }:
                raise SourceError(
                    "authorization_required",
                    "CDP discovery requires JOBAGENT_WAAS_AUTHORIZED_BROWSER=1.",
                )

            adapter = WorkAtAStartupAdapter(
                config=WaasAdapterConfig(
                    use_authenticated_browser=True,
                    cdp_url=cdp_url,
                )
            )

            try:
                return collect_sightings(
                    adapter,
                    limit=options["limit"],
                    fetch_details=options["company_details"],
                )
            finally:
                adapter.close()

        from apps.company_intel.sources.waas_site import waas_browser_fetcher

        with waas_browser_fetcher(headless=headless) as fetch:
            adapter = WorkAtAStartupAdapter(fetch=fetch)

            return collect_sightings(
                adapter,
                limit=options["limit"],
                fetch_details=options["company_details"],
            )

    def _run(self, collect, *, source, options) -> None:
        """Run the collection phase, then persist in this (ORM-clean) thread."""
        try:
            collection = collect()
            stats = persist_discovery_results(
                source=source,
                collection=collection,
                dry_run=options["dry_run"],
                ingest_jobs=options["ingest_jobs"],
            )
        except SourceError as exc:
            if not options["dry_run"]:
                record_source_failure(source, exc)
            raise CommandError(str(exc)) from exc
        if options["enrich"] and not options["dry_run"]:
            from apps.company_intel.enrichment import enrich_company

            enriched = 0
            companies = (
                source.records.select_related("company")
                .filter(company__website__isnull=False)
                .exclude(company__website="")
            )
            for record in companies[: options["limit"]]:
                company = record.company
                try:
                    enrich_company(company)
                    enriched += 1
                except Exception as exc:  # one company must never stop the batch
                    self.stderr.write(f"enrich {company.name}: {exc}")
            self.stdout.write(f"enriched={enriched}")
        suffix = " (dry-run)" if options["dry_run"] else ""
        self.stdout.write(json.dumps(stats.to_dict(), indent=2) + suffix)

    @staticmethod
    def _sighting_dict(sighting) -> dict:
        return {
            "source_record_id": sighting.source_record_id,
            "name": sighting.name,
            "slug": sighting.slug,
            "batch": sighting.batch,
            "website": sighting.website,
            "location": sighting.location,
            "team_size": sighting.team_size,
            "sectors": sighting.sectors,
            "is_hiring": sighting.is_hiring,
            "founders": [
                {"name": f.name, "linkedin_url": f.linkedin_url}
                for f in sighting.founders
            ],
            "jobs": [
                {
                    "source_job_id": j.source_job_id,
                    "title": j.title,
                    "url": j.url,
                    "location": j.location,
                    "employment_type": j.employment_type,
                }
                for j in sighting.jobs
            ],
        }
