"""Check that the configured sources can actually be used.

    python manage.py check_sources
    python manage.py check_sources --source web_discovery
    python manage.py check_sources --json

The check runs **before** a discovery run, never during it.  It
verifies, for every configured source:

* the source exists in the configuration and is enabled;
* the permission basis allows the intended collection mode (bulk
  extraction vs. operator-provided export);
* the credential is present in the environment (the *name* of the
  variable is reported, never its value);
* for a web source: the public index is reachable, its robots
  directives allow the endpoint, and it answers a minimal query.  A
  source that refuses automated access is reported as **blocked** with
  the reason - it is never worked around.

The command exits with a non-zero status when a source that is
configured for automatic collection cannot be used, so a run can never
start against an unusable source.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.leadgen.cli import add_config_argument, emit_json, get_config
from apps.leadgen.sources.base import (
    SourceBlockedError,
    SourceError,
    SourceProtocolError,
    UnauthorizedAccessError,
)
from apps.leadgen.sources.registry import build_adapter


#: Statuses that make the command fail.  A manual-only or a disabled
#: source is a valid configuration, not a failure.  A source that
#: refuses automated access **is** a failure: a run must never start
#: against a source that will not answer.
FAILURE_STATUSES = {"unauthorized", "unavailable", "misconfigured", "error", "blocked"}


class Command(BaseCommand):
    help = "Verify that the configured contact sources are usable."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument(
            "--source",
            default=None,
            help="Only check this source (default: every configured source).",
        )
        parser.add_argument(
            "--offline",
            action="store_true",
            help="Only run the local checks (no provider call).",
        )
        parser.add_argument("--json", action="store_true")

    def handle(self, *args, **options):
        config = get_config(options)
        wanted = options.get("source")
        sources = [
            source
            for source in config.sources
            if not wanted or source.get("name") == wanted
        ]
        if not sources:
            raise CommandError(
                f"no source named '{wanted}' is configured "
                "(run `manage.py configure_sources list`)"
            )

        reports = []
        failures = 0
        for source_config in sources:
            report = self._check_source(source_config, offline=options["offline"])
            reports.append(report)
            if report["status"] in FAILURE_STATUSES:
                failures += 1

        if options["json"]:
            emit_json({"sources": reports, "failures": failures}, self.stdout)
        else:
            self.stdout.write(f"config: {config.path or '(defaults)'}")
            for report in reports:
                self.stdout.write(
                    f"- {report['name']} [{report['type']}]: {report['status'].upper()}"
                )
                for key, value in report.get("checks", {}).items():
                    self.stdout.write(f"    {key}: {value}")
                for message in report.get("messages", []):
                    self.stdout.write(f"    ! {message}")

        if failures:
            raise CommandError(
                f"{failures} of {len(reports)} source(s) cannot be used"
            )

    # -- internals -------------------------------------------------------
    def _check_source(self, source_config: dict, *, offline: bool) -> dict:
        name = str(source_config.get("name") or "(unnamed)")
        report: dict = {
            "name": name,
            "type": str(source_config.get("type") or ""),
            "status": "ok",
            "checks": {},
            "messages": [],
        }
        checks = report["checks"]

        enabled = source_config.get("enabled", True) is not False
        checks["enabled"] = enabled
        if not enabled:
            report["status"] = "disabled"
            report["messages"].append("the source is disabled in the configuration")
            return report

        bulk = bool(source_config.get("bulk_extraction_allowed", False))
        basis = str(source_config.get("permission_basis", "unspecified"))
        checks["permission_basis"] = basis
        checks["bulk_extraction_allowed"] = bulk
        if not bulk:
            report["status"] = "manual_only"
            report["messages"].append(
                "the source authorizes manual imports only; use "
                f"`manage.py import_contacts --source {name}`"
            )
            return report

        try:
            adapter = build_adapter(dict(source_config))
        except SourceError as exc:
            report["status"] = "misconfigured"
            report["messages"].append(str(exc))
            return report

        try:
            if offline:
                # No provider call: only the local checks.
                details = adapter.check_access_local()
            else:
                details = adapter.check_access()
        except SourceBlockedError as exc:
            report["status"] = "blocked"
            report["messages"].append(str(exc))
            return report
        except UnauthorizedAccessError as exc:
            report["status"] = "unauthorized"
            report["messages"].append(str(exc))
            return report
        except SourceProtocolError as exc:
            report["status"] = "unavailable"
            report["messages"].append(str(exc))
            return report
        except SourceError as exc:
            report["status"] = "error"
            report["messages"].append(str(exc))
            return report

        checks.update({k: v for k, v in details.items() if k != "source"})
        if details.get("authenticated") is False:
            report["status"] = "unauthorized"
            report["messages"].append("the credential was rejected")
        return report
