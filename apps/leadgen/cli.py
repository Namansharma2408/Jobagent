"""Shared helpers for the leadgen management commands."""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import CommandError

from apps.leadgen.config import LeadgenConfig, load_config


def add_config_argument(parser) -> None:
    parser.add_argument(
        "--config",
        default=None,
        help="Path to the leadgen configuration file (default: config/leadgen.yaml).",
    )


def add_limit_argument(parser, default: int | None = None) -> None:
    parser.add_argument(
        "--limit",
        type=int,
        default=default,
        help="Maximum number of records to process.",
    )


def add_dry_run_argument(parser) -> None:
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute everything but do not write to the database.",
    )


def get_config(options) -> LeadgenConfig:
    try:
        return load_config(options.get("config"))
    except (OSError, ValueError) as exc:
        raise CommandError(f"could not read the leadgen configuration: {exc}") from exc


def split_list(value: str | None) -> list[str]:
    """Split a comma separated option into a list of clean strings."""
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def ensure_output_dir(path: str | Path) -> Path:
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def emit_json(payload: dict, stream) -> None:
    stream.write(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    stream.write("\n")
