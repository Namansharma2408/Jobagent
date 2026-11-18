"""Base interface for email discovery providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.email_discovery.config import EmailDiscoveryConfig
    from apps.leadgen.models import Contact, Company
    from apps.email_discovery.models import EmailCandidate


@dataclass
class DiscoveryResult:
    """Result of a discovery attempt."""
    candidates: list["EmailCandidate"]
    evidence: list[dict]
    errors: list[str] = None

    def __post_init__(self):
        if self.evidence is None:
            self.evidence = []
        if self.errors is None:
            self.errors = []


class EmailDiscoveryProvider(ABC):
    """Abstract base class for email discovery providers."""

    name: str = "base"
    priority: int = 0  # Lower = higher priority

    @abstractmethod
    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """Discover email candidates for a contact at a company."""
        pass

    @abstractmethod
    async def health_check(self) -> dict:
        """Return provider health status."""
        pass

    async def close(self):
        """Cleanup resources."""
        pass


class ProviderRegistry:
    """Registry for email discovery providers."""

    def __init__(self):
        self._providers: list[EmailDiscoveryProvider] = []

    def register(self, provider: EmailDiscoveryProvider) -> None:
        """Register a provider."""
        self._providers.append(provider)
        self._providers.sort(key=lambda p: p.priority)

    def get_all(self) -> list[EmailDiscoveryProvider]:
        """Get all registered providers."""
        return self._providers

    def get_enabled(self, config: "EmailDiscoveryConfig") -> list[EmailDiscoveryProvider]:
        """Get providers enabled in config."""
        enabled = []
        for provider in self._providers:
            if self._is_enabled(provider, config):
                enabled.append(provider)
        return enabled

    def _is_enabled(self, provider: EmailDiscoveryProvider, config: "EmailDiscoveryConfig") -> bool:
        """Check if provider is enabled in config."""
        provider_config_map = {
            "database_lookup": config.providers.database_lookup,
            "public_website": config.providers.public_website,
            "pattern_inference": config.providers.pattern_inference,
            "company_resolver": config.providers.company_resolver,
        }
        return provider_config_map.get(provider.name, True)


# Global registry instance
_registry = ProviderRegistry()


def get_provider_registry() -> ProviderRegistry:
    return _registry
