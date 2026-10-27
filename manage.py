#!/usr/bin/env python
"""Django's command-line utility for administrative tasks.

Django command names use underscores.  For convenience the hyphenated
spelling of a command is accepted as well (``configure-sources`` runs
``configure_sources``).  The translation happens here, before Django
resolves the command, so no duplicate command modules are needed.
"""

import os
import sys


#: Hyphenated spellings that are accepted as aliases of the
#: underscore-named commands.  Kept explicit: a wildcard would silently
#: shadow a typo.
COMMAND_ALIASES = {
    "check-sources": "check_sources",
    "configure-sources": "configure_sources",
    "generate-search-plan": "generate_search_plan",
    "import-contacts": "import_contacts",
    "validate-contacts": "validate_contacts",
    "deduplicate-contacts": "deduplicate_contacts",
    "score-contacts": "score_contacts",
    "show-discovery-report": "show_discovery_report",
    "export-contacts": "export_contacts",
    "export-review-queue": "export_review_queue",
    "prepare-outreach": "prepare_outreach",
}


def normalize_argv(argv: list[str]) -> list[str]:
    """Translate a hyphenated command name into its underscore form."""
    if len(argv) < 2:
        return argv
    command = argv[1]
    return [argv[0], COMMAND_ALIASES.get(command, command), *argv[2:]]


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(normalize_argv(sys.argv))


if __name__ == "__main__":
    main()
