"""Database Lookup Provider — checks existing JobAgent database for emails."""

from __future__ import annotations

from typing import TYPE_CHECKING

from asgiref.sync import sync_to_async

from apps.email_discovery.providers.base import (
    DiscoveryResult,
    EmailDiscoveryProvider,
)
from apps.email_discovery.models import EmailCandidate

if TYPE_CHECKING:
    from apps.leadgen.models import Contact, Company


class DatabaseLookupProvider(EmailDiscoveryProvider):
    """Check existing JobAgent database for previously discovered emails."""

    name = "database_lookup"
    priority = 10  # Highest priority - check database first

    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """Search existing EmailCandidate records for this contact."""
        candidates = []
        evidence = []

        # Check for existing candidates for this contact (sync ORM wrapped)
        existing_qs = EmailCandidate.objects.filter(contact=contact).order_by(
            "-verification_confidence", "-discovery_confidence"
        )
        existing = await sync_to_async(list)(existing_qs)

        for cand in existing:
            candidates.append(cand)
            evidence.append({
                "source": "database_lookup",
                "candidate_id": str(cand.candidate_id),
                "verification_status": cand.verification_status,
                "discovery_method": cand.discovery_method,
                "source_url": cand.source_url,
                "first_discovered": cand.first_discovered_at.isoformat() if cand.first_discovered_at else None,
            })

        return DiscoveryResult(
            candidates=candidates,
            evidence=evidence,
        )

    async def health_check(self) -> dict:
        return {
            "provider": self.name,
            "status": "healthy",
            "enabled": True,
        }