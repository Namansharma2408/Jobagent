"""Email Discovery Configuration.

Loads ``config/email_discovery.yaml`` (overridable via the
``EMAIL_DISCOVERY_CONFIG_PATH`` environment variable) and overlays
environment variable overrides.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


_DEFAULT_PATH = Path("config") / "email_discovery.yaml"


@dataclass(frozen=True)
class BatchConfig:
    size: int = 100
    max_concurrency: int = 10
    retry_limit: int = 3


@dataclass(frozen=True)
class CrawlingConfig:
    max_pages_per_domain: int = 20
    request_timeout: float = 15.0
    respect_robots_txt: bool = True


@dataclass(frozen=True)
class VerificationConfig:
    syntax: bool = True
    dns: bool = True
    smtp: bool = False
    gravatar: bool = True
    cache_ttl_days: int = 30


@dataclass(frozen=True)
class ScoringConfig:
    high_confidence: float = 0.85
    medium_confidence: float = 0.60


@dataclass(frozen=True)
class StorageConfig:
    persist_evidence: bool = True
    deduplicate: bool = True


@dataclass(frozen=True)
class ProvidersConfig:
    database_lookup: bool = True
    public_website: bool = True
    pattern_inference: bool = True
    company_resolver: bool = True
    mcp_smtp: bool = False
    mcp_harvest: bool = False
    paid_apis: bool = False


@dataclass(frozen=True)
class LimitsConfig:
    max_contacts_per_run: int = 500
    max_requests_per_domain: int = 20
    max_seconds_per_run: int = 3600


@dataclass(frozen=True)
class EmailDiscoveryConfig:
    enabled: bool = True
    batch: BatchConfig = field(default_factory=BatchConfig)
    crawling: CrawlingConfig = field(default_factory=CrawlingConfig)
    verification: VerificationConfig = field(default_factory=VerificationConfig)
    scoring: ScoringConfig = field(default_factory=ScoringConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    providers: ProvidersConfig = field(default_factory=ProvidersConfig)
    limits: LimitsConfig = field(default_factory=LimitsConfig)
    extra: dict[str, Any] = field(default_factory=dict)


def _load_yaml(path: Path) -> dict[str, Any]:
    if path.exists():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {}


def load_email_discovery_config(
    path: str | os.PathLike[str] | None = None,
) -> EmailDiscoveryConfig:
    env_path = os.getenv("EMAIL_DISCOVERY_CONFIG_PATH")
    resolved = Path(path or env_path or _DEFAULT_PATH)
    raw = _load_yaml(resolved)

    email_discovery_raw = raw.get("email_discovery", {}) or {}

    batch_raw = email_discovery_raw.get("batch", {}) or {}
    batch = BatchConfig(
        size=int(batch_raw.get("size", 100)),
        max_concurrency=int(batch_raw.get("max_concurrency", 10)),
        retry_limit=int(batch_raw.get("retry_limit", 3)),
    )

    crawling_raw = email_discovery_raw.get("crawling", {}) or {}
    crawling = CrawlingConfig(
        max_pages_per_domain=int(crawling_raw.get("max_pages_per_domain", 20)),
        request_timeout=float(crawling_raw.get("request_timeout", 15.0)),
        respect_robots_txt=bool(crawling_raw.get("respect_robots_txt", True)),
    )

    verification_raw = email_discovery_raw.get("verification", {}) or {}
    verification = VerificationConfig(
        syntax=bool(verification_raw.get("syntax", True)),
        dns=bool(verification_raw.get("dns", True)),
        smtp=bool(verification_raw.get("smtp", False)),
        gravatar=bool(verification_raw.get("gravatar", True)),
        cache_ttl_days=int(verification_raw.get("cache_ttl_days", 30)),
    )

    scoring_raw = email_discovery_raw.get("scoring", {}) or {}
    scoring = ScoringConfig(
        high_confidence=float(scoring_raw.get("high_confidence", 0.85)),
        medium_confidence=float(scoring_raw.get("medium_confidence", 0.60)),
    )

    storage_raw = email_discovery_raw.get("storage", {}) or {}
    storage = StorageConfig(
        persist_evidence=bool(storage_raw.get("persist_evidence", True)),
        deduplicate=bool(storage_raw.get("deduplicate", True)),
    )

    providers_raw = email_discovery_raw.get("providers", {}) or {}
    providers = ProvidersConfig(
        database_lookup=bool(providers_raw.get("database_lookup", True)),
        public_website=bool(providers_raw.get("public_website", True)),
        pattern_inference=bool(providers_raw.get("pattern_inference", True)),
        company_resolver=bool(providers_raw.get("company_resolver", True)),
        mcp_smtp=bool(providers_raw.get("mcp_smtp", False)),
        mcp_harvest=bool(providers_raw.get("mcp_harvest", False)),
        paid_apis=bool(providers_raw.get("paid_apis", False)),
    )

    limits_raw = email_discovery_raw.get("limits", {}) or {}
    limits = LimitsConfig(
        max_contacts_per_run=int(limits_raw.get("max_contacts_per_run", 500)),
        max_requests_per_domain=int(limits_raw.get("max_requests_per_domain", 20)),
        max_seconds_per_run=int(limits_raw.get("max_seconds_per_run", 3600)),
    )

    extra = {
        k: v for k, v in raw.items() if k != "email_discovery"
    }

    return EmailDiscoveryConfig(
        enabled=bool(email_discovery_raw.get("enabled", True)),
        batch=batch,
        crawling=crawling,
        verification=verification,
        scoring=scoring,
        storage=storage,
        providers=providers,
        limits=limits,
        extra=extra,
    )


_cache: EmailDiscoveryConfig | None = None


def get_email_discovery_config(refresh: bool = False) -> EmailDiscoveryConfig:
    global _cache
    if _cache is None or refresh:
        _cache = load_email_discovery_config()
    return _cache


def override_email_discovery_config(config: EmailDiscoveryConfig) -> None:
    """Test hook: replace the cached configuration."""
    global _cache
    _cache = config