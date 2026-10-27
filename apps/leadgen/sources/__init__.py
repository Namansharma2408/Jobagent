"""Pluggable contact sources for the lead-discovery subsystem."""

from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RateLimitedError,
    RawContactRecord,
    RetryPolicy,
    SourceCapabilities,
    SourceError,
    SourceRestrictedError,
    UnauthorizedAccessError,
    unique_records,
)
from apps.leadgen.sources.csv_import import CsvImportAdapter, parse_csv_text
from apps.leadgen.sources.licensed_api import LicensedApiAdapter
from apps.leadgen.sources.registry import (
    ADAPTERS,
    adapter_types,
    build_adapter,
    build_adapters,
    register_adapter,
)
from apps.leadgen.sources.web_discovery import WebDiscoveryAdapter

__all__ = [
    "ADAPTERS",
    "ContactSourceAdapter",
    "CsvImportAdapter",
    "FetchResult",
    "LicensedApiAdapter",
    "RateLimitedError",
    "RawContactRecord",
    "RetryPolicy",
    "SourceCapabilities",
    "SourceError",
    "SourceRestrictedError",
    "UnauthorizedAccessError",
    "WebDiscoveryAdapter",
    "adapter_types",
    "build_adapter",
    "build_adapters",
    "parse_csv_text",
    "register_adapter",
    "unique_records",
]
