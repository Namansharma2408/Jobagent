"""Configuration of the hiring decision-maker discovery worker.

The configuration lives in ``config/discovery.yaml`` (an example ships in
``config/discovery.example.yaml``).  Every value has a safe default, so
the worker also runs without a configuration file.

Precedence: explicit CLI options > environment variables > configuration
file > built-in defaults.

No secret is ever stored here: a source names the *environment variable*
that holds its credential.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from apps.outreach.discovery.roles import DEFAULT_RULES, RoleRule, rules_from_config


DEFAULT_CONFIG_PATH = Path("config/discovery.yaml")
EXAMPLE_CONFIG_PATH = Path("config/discovery.example.yaml")

#: The default target of the discovery run.
DEFAULT_TARGET = 2000


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class QuerySpec:
    """One planned search."""

    text: str
    role_category: str = ""
    source: str = ""
    industry: str = ""
    country: str = ""
    limit: int = 0
    metadata: dict = field(default_factory=dict)

    def key(self) -> str:
        return "|".join(
            [
                self.source,
                self.role_category,
                self.country,
                self.industry,
                self.text.strip().lower(),
            ]
        )


@dataclass
class SourceSpec:
    """One configured source."""

    name: str
    type: str = ""
    enabled: bool = True
    permission_basis: str = "unspecified"
    options: dict = field(default_factory=dict)


@dataclass
class DiscoveryConfig:
    """The effective configuration of a discovery run."""

    target: int = DEFAULT_TARGET
    batch_size: int = 25
    max_retries: int = 3
    concurrency: int = 1
    limit_per_query: int = 25
    request_timeout: float = 30.0
    sleep_between_queries: float = 2.0
    headless: bool = True
    dry_run: bool = False
    resume: bool = True
    rules: tuple[RoleRule, ...] = DEFAULT_RULES
    weights: dict[str, int] = field(default_factory=dict)
    sources: list[SourceSpec] = field(default_factory=list)
    queries: list[QuerySpec] = field(default_factory=list)
    company_context_industries: tuple[str, ...] = (
        "software",
        "saas",
        "technology",
        "tech",
        "cloud",
        "fintech",
        "e-commerce",
        "ecommerce",
        "data",
        "ai",
        "cybersecurity",
        "enterprise",
        "internet",
        "platform",
        "developer",
        "it services",
        "telecom",
    )
    config_path: str = ""

    # -- helpers ----------------------------------------------------------
    def enabled_sources(self) -> list[SourceSpec]:
        return [source for source in self.sources if source.enabled]

    def source(self, name: str) -> SourceSpec | None:
        for source in self.sources:
            if source.name == name:
                return source
        return None

    def is_company_context(self, industry: str | None, company: str | None = None) -> bool:
        """Whether the employer looks like a relevant technology company.

        The company name is only a *fallback*: an explicit industry wins.
        """
        text = (industry or "").strip().lower()
        if text:
            return any(token in text for token in self.company_context_industries)
        name = (company or "").strip().lower()
        if not name:
            return False
        return any(token in name for token in ("software", "tech", "saas", "cloud", "data", "ai"))


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return [str(part).strip() for part in value if str(part).strip()]


def _build_queries(payload: dict, default_source: str = "") -> list[QuerySpec]:
    queries: list[QuerySpec] = []
    for entry in payload.get("queries") or []:
        if isinstance(entry, str):
            text = entry.strip()
            if text:
                queries.append(QuerySpec(text=text, source=default_source))
            continue
        if not isinstance(entry, dict):
            continue
        text = str(entry.get("text") or entry.get("query") or "").strip()
        if not text:
            continue
        queries.append(
            QuerySpec(
                text=text,
                role_category=str(entry.get("role_category") or ""),
                source=str(entry.get("source") or default_source),
                industry=str(entry.get("industry") or ""),
                country=str(entry.get("country") or ""),
                limit=int(entry.get("limit") or 0),
                metadata={
                    key: value
                    for key, value in entry.items()
                    if key
                    not in {
                        "text",
                        "query",
                        "role_category",
                        "source",
                        "industry",
                        "country",
                        "limit",
                    }
                },
            )
        )
    return queries


def _build_sources(payload: dict) -> list[SourceSpec]:
    sources: list[SourceSpec] = []
    entries = payload.get("sources") or []
    if isinstance(entries, dict):
        entries = [{"name": name, **(value or {})} for name, value in entries.items()]
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or "").strip()
        if not name:
            continue
        options = {
            key: value
            for key, value in entry.items()
            if key not in {"name", "type", "enabled", "permission_basis"}
        }
        sources.append(
            SourceSpec(
                name=name,
                type=str(entry.get("type") or ""),
                enabled=bool(entry.get("enabled", True)),
                permission_basis=str(entry.get("permission_basis") or "unspecified"),
                options=options,
            )
        )
    return sources


def load_config(path: str | os.PathLike | None = None) -> DiscoveryConfig:
    """Load the discovery configuration.

    A missing file is not an error: the built-in defaults apply.
    """
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    payload: dict = {}
    if config_path.exists():
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            payload = loaded

    worker = payload.get("worker") or {}
    scoring = payload.get("scoring") or {}
    roles = payload.get("roles") or {}

    config = DiscoveryConfig(
        target=int(worker.get("target", _env_int("JOBAGENT_DISCOVERY_TARGET", DEFAULT_TARGET))),
        batch_size=int(worker.get("batch_size", _env_int("JOBAGENT_DISCOVERY_BATCH_SIZE", 25))),
        max_retries=int(worker.get("max_retries", _env_int("JOBAGENT_DISCOVERY_MAX_RETRIES", 3))),
        concurrency=int(worker.get("concurrency", _env_int("JOBAGENT_DISCOVERY_CONCURRENCY", 1))),
        limit_per_query=int(
            worker.get("limit_per_query", _env_int("JOBAGENT_DISCOVERY_LIMIT_PER_QUERY", 25))
        ),
        request_timeout=float(worker.get("request_timeout", 30.0)),
        sleep_between_queries=float(
            worker.get("sleep_between_queries", _env_int("JOBAGENT_DISCOVERY_SLEEP", 2))
        ),
        headless=bool(worker.get("headless", _env_bool("JOBAGENT_DISCOVERY_HEADLESS", True))),
        rules=rules_from_config(roles.get("rules")),
        weights={
            str(key): int(value)
            for key, value in (scoring.get("weights") or {}).items()
        },
        sources=_build_sources(payload),
        queries=_build_queries(payload),
        config_path=str(config_path) if config_path.exists() else "",
    )
    industries = roles.get("company_context_industries")
    if industries:
        config.company_context_industries = tuple(_as_list(industries))
    return config
