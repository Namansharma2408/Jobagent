"""Runtime configuration for the lead-discovery subsystem.

Configuration lives in ``config/leadgen.yaml`` (override the path with
``LEADGEN_CONFIG``).  Secrets are never stored in the file: a source
only names the *environment variable* that holds its credential.

Every getter is cheap and the file is parsed once per process; unknown
keys are preserved in ``raw`` so an operator can extend the file without
the loader dropping them.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_PATH = Path("config/leadgen.yaml")
EXAMPLE_CONFIG_PATH = Path("config/leadgen.example.yaml")

#: Environment variables whose values must never reach a log line.
SECRET_ENV_PATTERN = re.compile(
    r"(TOKEN|SECRET|PASSWORD|API[_-]?KEY|CREDENTIAL)", re.IGNORECASE
)

DEFAULT_WEIGHTS: dict[str, int] = {
    "hiring_influence": 30,
    "company_size_eligible": 20,
    "hiring_evidence": 15,
    "industry_relevance": 10,
    "role_verification": 10,
    "hiring_responsibility": 10,
    "outreach_context": 5,
}

DEFAULT_RETRY: dict[str, Any] = {
    "max_attempts": 3,
    "backoff_base_seconds": 1.0,
    "backoff_multiplier": 2.0,
    "max_backoff_seconds": 30.0,
}

DEFAULT_LIMITS: dict[str, Any] = {
    "max_results_per_query": 200,
    "max_queries_per_run": 200,
    "max_pages_per_query": 20,
}

#: The size bands the discovery matrix is crossed with.
DEFAULT_SIZE_BANDS: list[str] = ["50-200", "201-500", "501-1000", "1001-5000"]

#: The eligible-contact target and its allowed range.
DEFAULT_TARGET: dict[str, Any] = {
    "minimum": 2000,
    "maximum": 10000,
    "default": 5000,
}

#: Per-run execution budget.  Every limit is a hard stop.  ``max_credits``
#: stays available for a metered provider, but no configured source is
#: metered, so it is not part of the default budget.
DEFAULT_BUDGET: dict[str, Any] = {
    "max_records": 5000,
    "max_requests": 600,
    "max_seconds": 3600,
}

DEFAULT_SOURCES: list[dict[str, Any]] = [
    {
        "name": "csv_import",
        "type": "csv_import",
        "enabled": True,
        "permission_basis": "user_provided_export",
        "description": "Manual import of a contact list the operator is "
        "authorized to process.",
    },
    {
        "name": "web_discovery",
        "type": "web_discovery",
        "enabled": False,
        "bulk_extraction_allowed": True,
        "permission_basis": "public_web",
        "description": "Public web discovery of professional profile URLs. "
        "Disabled until the operator enables it in config/leadgen.yaml.",
    },
]


def redact(value: Any) -> str:
    """Return a log-safe representation of ``value``."""
    text = "" if value is None else str(value)
    if len(text) <= 4:
        return "***"
    return f"{text[:2]}***{text[-2:]}"


def env_secret(env_name: str | None) -> str | None:
    """Read a secret from the environment (never from the config file)."""
    if not env_name:
        return None
    return os.environ.get(env_name) or None


@dataclass
class LeadgenConfig:
    path: Path | None = None
    raw: dict = field(default_factory=dict)

    # -- generic helpers -------------------------------------------------
    def get(self, *keys: str, default: Any = None) -> Any:
        node: Any = self.raw
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return node

    # -- sections --------------------------------------------------------
    @property
    def min_employees(self) -> int:
        return int(self.get("company_size", "min_employees", default=50))

    @property
    def max_employees(self) -> int:
        return int(self.get("company_size", "max_employees", default=5000))

    @property
    def weights(self) -> dict[str, int]:
        weights = dict(DEFAULT_WEIGHTS)
        weights.update(self.get("scoring", "weights", default={}) or {})
        return {key: int(value) for key, value in weights.items()}

    @property
    def score_thresholds(self) -> dict[str, float]:
        thresholds = {"high": 80.0, "medium": 55.0}
        thresholds.update(self.get("scoring", "thresholds", default={}) or {})
        return {key: float(value) for key, value in thresholds.items()}

    @property
    def retry(self) -> dict[str, Any]:
        retry = dict(DEFAULT_RETRY)
        retry.update(self.get("retry", default={}) or {})
        return retry

    @property
    def limits(self) -> dict[str, Any]:
        limits = dict(DEFAULT_LIMITS)
        limits.update(self.get("limits", default={}) or {})
        return limits

    @property
    def size_bands(self) -> list[str]:
        """The company-size bands the discovery matrix is crossed with."""
        configured = self.get("company_size", "bands", default=None)
        if configured:
            return [str(band) for band in configured]
        return list(DEFAULT_SIZE_BANDS)

    @property
    def target(self) -> dict[str, Any]:
        """The eligible-contact target and its allowed range."""
        target = dict(DEFAULT_TARGET)
        target.update(self.get("target", default={}) or {})
        return target

    @property
    def target_minimum(self) -> int:
        return int(self.target.get("minimum", 2000))

    @property
    def target_maximum(self) -> int:
        return int(self.target.get("maximum", 10000))

    @property
    def target_default(self) -> int:
        return int(self.target.get("default", 5000))

    @property
    def budget(self) -> dict[str, Any]:
        """The per-run execution budget (hard stops)."""
        budget = dict(DEFAULT_BUDGET)
        budget.update(self.get("budget", default={}) or {})
        return budget

    @property
    def sources(self) -> list[dict[str, Any]]:
        sources = self.get("sources", default=None)
        if not sources:
            return [dict(source) for source in DEFAULT_SOURCES]
        return [dict(source) for source in sources]

    def source(self, name: str) -> dict[str, Any] | None:
        for source in self.sources:
            if source.get("name") == name:
                return source
        return None

    @property
    def export_dir(self) -> Path:
        return Path(self.get("export", "directory", default="data/leadgen_exports"))

    @property
    def countries(self) -> list[str]:
        """Explicit country list from the config, or every known country."""
        configured = self.get("geography", "countries", default=None)
        if configured:
            return [str(name) for name in configured]
        from apps.leadgen.geo import country_names

        return country_names()

    @property
    def regions(self) -> list[str]:
        configured = self.get("geography", "regions", default=None)
        if configured:
            return [str(name) for name in configured]
        from apps.leadgen.geo import ALL_REGIONS

        return list(ALL_REGIONS)

    @property
    def personas(self) -> list[str]:
        configured = self.get("personas", default=None)
        if configured:
            return [str(item) for item in configured]
        from apps.leadgen.models import (
            PERSONA_TIER_A,
            PERSONA_TIER_B,
            PERSONA_TIER_C,
        )

        return [PERSONA_TIER_A, PERSONA_TIER_B, PERSONA_TIER_C]

    @property
    def industries(self) -> list[str]:
        configured = self.get("industries", default=None)
        if configured:
            return [str(item) for item in configured]
        from apps.leadgen.companies import TARGET_INDUSTRIES

        return list(TARGET_INDUSTRIES)

    def safe_source_summary(self) -> list[dict[str, Any]]:
        """Source list without any credential material."""
        summary = []
        for source in self.sources:
            entry = {
                "name": source.get("name"),
                "type": source.get("type"),
                "enabled": bool(source.get("enabled", True)),
                "permission_basis": source.get("permission_basis", "unspecified"),
                "bulk_extraction_allowed": bool(
                    source.get("bulk_extraction_allowed", False)
                ),
                "description": source.get("description", ""),
            }
            token_env = source.get("token_env")
            entry["credential_env"] = token_env
            entry["credential_present"] = bool(env_secret(token_env))
            summary.append(entry)
        return summary


def load_config(path: str | os.PathLike | None = None) -> LeadgenConfig:
    """Load the leadgen configuration.

    A missing file is not an error: the built-in defaults are used, which
    keeps the CLI usable before the operator has configured anything.
    """
    candidate = Path(path or os.environ.get("LEADGEN_CONFIG") or DEFAULT_CONFIG_PATH)
    if not candidate.exists() and EXAMPLE_CONFIG_PATH.exists():
        candidate = EXAMPLE_CONFIG_PATH
    if not candidate.exists():
        return LeadgenConfig(path=None, raw={})
    with candidate.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"leadgen config must be a mapping: {candidate}")
    return LeadgenConfig(path=candidate, raw=data)


def write_config(data: dict, path: str | os.PathLike | None = None) -> Path:
    """Write a configuration file (used by ``configure_sources``)."""
    target = Path(path or os.environ.get("LEADGEN_CONFIG") or DEFAULT_CONFIG_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, sort_keys=False, allow_unicode=True)
    return target
