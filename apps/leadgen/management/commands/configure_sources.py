"""Configure the data sources used by the discovery system.

Examples::

    python manage.py configure_sources list
    python manage.py configure_sources add --name linkedin_export --type linkedin_export \\
        --permission-basis user_provided_export
    python manage.py configure_sources enable --name licensed_api
    python manage.py configure_sources disable --name csv_import
    python manage.py configure_sources set-bulk-extraction --name licensed_api --allow

Credentials are never written into the configuration file: a source only
names the environment variable that holds its token.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.leadgen.cli import add_config_argument, emit_json, get_config
from apps.leadgen.config import write_config
from apps.leadgen.sources.registry import adapter_types


class Command(BaseCommand):
    help = "Configure and inspect the authorized contact sources."

    def add_arguments(self, parser):
        add_config_argument(parser)
        parser.add_argument(
            "action",
            nargs="?",
            default="list",
            choices=["list", "add", "enable", "disable", "set-bulk-extraction"],
        )
        parser.add_argument("--name", default=None)
        parser.add_argument("--type", default=None, help="Adapter type for a new source.")
        parser.add_argument("--permission-basis", default=None)
        parser.add_argument("--endpoint", default=None)
        parser.add_argument("--token-env", default=None)
        parser.add_argument("--description", default=None)
        parser.add_argument("--allow", action="store_true", help="Allow bulk extraction.")
        parser.add_argument("--deny", action="store_true", help="Deny bulk extraction.")
        parser.add_argument("--json", action="store_true")

    def handle(self, *args, **options):
        config = get_config(options)
        action = options["action"]

        if action == "list":
            summary = config.safe_source_summary()
            if options["json"]:
                emit_json({"sources": summary}, self.stdout)
                return
            self.stdout.write(f"config: {config.path or '(defaults)'}")
            for source in summary:
                state = "enabled" if source["enabled"] else "disabled"
                self.stdout.write(
                    f"- {source['name']} [{source['type']}] {state} "
                    f"basis={source['permission_basis']} "
                    f"bulk_extraction={'yes' if source['bulk_extraction_allowed'] else 'no'} "
                    f"credential={'present' if source['credential_present'] else 'absent'}"
                )
            return

        if action == "add":
            name = options["name"]
            source_type = options["type"]
            if not name or not source_type:
                raise CommandError("--name and --type are required to add a source")
            if source_type not in adapter_types():
                raise CommandError(
                    f"unknown source type '{source_type}' (known: {', '.join(adapter_types())})"
                )
            data = dict(config.raw)
            sources = list(data.get("sources") or [])
            sources = [source for source in sources if source.get("name") != name]
            entry = {
                "name": name,
                "type": source_type,
                "enabled": True,
                "permission_basis": options["permission_basis"] or "unspecified",
                "bulk_extraction_allowed": False,
            }
            if options["endpoint"]:
                entry["endpoint"] = options["endpoint"]
            if options["token_env"]:
                entry["token_env"] = options["token_env"]
            if options["description"]:
                entry["description"] = options["description"]
            sources.append(entry)
            data["sources"] = sources
            path = write_config(data, config.path)
            self.stdout.write(f"source '{name}' added to {path}")
            return

        name = options["name"]
        if not name:
            raise CommandError("--name is required")
        data = dict(config.raw)
        sources = list(data.get("sources") or [])
        found = None
        for source in sources:
            if source.get("name") == name:
                found = source
                break
        if found is None:
            raise CommandError(f"unknown source '{name}'")
        if action == "enable":
            found["enabled"] = True
        elif action == "disable":
            found["enabled"] = False
        elif action == "set-bulk-extraction":
            if options["allow"] and options["deny"]:
                raise CommandError("use either --allow or --deny")
            found["bulk_extraction_allowed"] = bool(options["allow"])
        data["sources"] = sources
        path = write_config(data, config.path)
        self.stdout.write(f"source '{name}' updated in {path}")
