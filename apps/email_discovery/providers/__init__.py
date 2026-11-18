"""Email Discovery Providers."""

from __future__ import annotations

from apps.email_discovery.providers.base import (
    DiscoveryResult,
    EmailDiscoveryProvider,
    ProviderRegistry,
    get_provider_registry,
)
from apps.email_discovery.providers.mcp_client import MCPClient
from apps.email_discovery.providers.registry import build_providers, build_mcp_client

__all__ = [
    "DiscoveryResult",
    "EmailDiscoveryProvider",
    "ProviderRegistry",
    "get_provider_registry",
    "MCPClient",
    "build_providers",
    "build_mcp_client",
]