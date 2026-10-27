"""Source registry: name -> adapter factory.

A source is configured in ``config/leadgen.yaml``; the registry maps its
``type`` to an adapter class.  The registry is the only place that
knows about concrete providers, so adding a licensed provider is a
configuration change plus (optionally) one adapter class.
"""

from __future__ import annotations

from typing import Callable

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    RetryPolicy,
    SourceError,
)
from apps.leadgen.sources.csv_import import CsvImportAdapter
from apps.leadgen.sources.licensed_api import LicensedApiAdapter
from apps.leadgen.sources.operator_store import OperatorStoreAdapter
from apps.leadgen.sources.public_indexes import (
    DuckDuckGoHtmlIndexAdapter,
    DuckDuckGoLiteIndexAdapter,
    MwmblIndexAdapter,
    SearxNgIndexAdapter,
)
from apps.leadgen.sources.web_discovery import WebDiscoveryAdapter
from apps.leadgen.sources.wikipedia_directory import WikipediaDirectoryAdapter


ADAPTERS: dict[str, Callable[..., ContactSourceAdapter]] = {
    "csv_import": CsvImportAdapter,
    "linkedin_export": CsvImportAdapter,
    "licensed_api": LicensedApiAdapter,
    "operator_store": OperatorStoreAdapter,
    "web_discovery": WebDiscoveryAdapter,
    # Every public search index is an *independent* source: it has its
    # own capability check, its own request rate and its own report.
    # One index that refuses automated access never stops the others.
    "index_duckduckgo_html": DuckDuckGoHtmlIndexAdapter,
    "index_duckduckgo_lite": DuckDuckGoLiteIndexAdapter,
    "index_mwmbl": MwmblIndexAdapter,
    "index_searxng": SearxNgIndexAdapter,
    # The employer directory (permitted public category listings).
    "wikipedia_directory": WikipediaDirectoryAdapter,
}


def register_adapter(type_name: str, factory: Callable[..., ContactSourceAdapter]) -> None:
    """Register an adapter factory under a source ``type``."""
    ADAPTERS[type_name] = factory


def adapter_types() -> list[str]:
    return sorted(ADAPTERS)


def build_adapter(
    source_config: dict,
    *,
    policy: RetryPolicy | None = None,
) -> ContactSourceAdapter:
    """Instantiate the adapter for a configured source."""
    type_name = str(source_config.get("type") or "")
    factory = ADAPTERS.get(type_name)
    if factory is None:
        raise SourceError(
            f"unknown source type '{type_name}' (known: {', '.join(adapter_types())})"
        )
    adapter = factory(source_config, policy=policy)
    if type_name == "linkedin_export":
        adapter.name = str(source_config.get("name") or "linkedin_export")
        adapter.source_config.setdefault("permission_basis", "user_provided_export")
    else:
        adapter.name = str(source_config.get("name") or adapter.name)
    return adapter


def build_adapters(
    configs: list[dict],
    *,
    policy: RetryPolicy | None = None,
) -> dict[str, ContactSourceAdapter]:
    """Instantiate every configured source, keyed by name."""
    adapters: dict[str, ContactSourceAdapter] = {}
    for source_config in configs:
        adapter = build_adapter(source_config, policy=policy)
        adapters[adapter.name] = adapter
    return adapters
