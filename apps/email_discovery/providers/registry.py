"""Provider Registry — builds and manages email discovery providers."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.email_discovery.config import EmailDiscoveryConfig
    from apps.email_discovery.providers.mcp_client import MCPClient
    from apps.email_discovery.providers.base import ProviderRegistry


def build_providers(config: "EmailDiscoveryConfig") -> "ProviderRegistry":
    """Build and register all providers based on config."""
    from apps.email_discovery.providers.base import get_provider_registry
    from apps.email_discovery.discovery.database import DatabaseLookupProvider
    from apps.email_discovery.discovery.public_web import PublicWebsiteProvider
    from apps.email_discovery.discovery.company_resolver import CompanyResolverProvider
    from apps.email_discovery.discovery.pattern_inference import PatternInferenceProvider

    registry = get_provider_registry()

    # Always register core providers (they check config at runtime)
    registry.register(DatabaseLookupProvider())
    registry.register(PublicWebsiteProvider(config))
    registry.register(CompanyResolverProvider())
    registry.register(PatternInferenceProvider())

    return registry


def build_mcp_client(config: "EmailDiscoveryConfig") -> "MCPClient | None":
    """Build MCP client if external verification is enabled."""
    from apps.email_discovery.providers.mcp_client import MCPClient
    if config and (config.providers.mcp_smtp or config.providers.mcp_harvest):
        return MCPClient(config)
    return None
