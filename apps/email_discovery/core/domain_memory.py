"""
Per-domain memory: MX hosts, learned pattern, catch-all flag, verified emails.

Adapted from OpenEnrich `src/core/domains.ts` for Django ORM persistence.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.leadgen.models import Company


@dataclass
class DomainFact:
    """What we know about a domain's email infrastructure."""
    domain: str
    mx_hosts: list[str] = field(default_factory=list)
    no_mx: bool = False
    catch_all: bool = False
    pattern: str | None = None
    verified_emails: list[str] = field(default_factory=list)
    mx_provider: str | None = None
    resolvers_ok: int = 0
    agreement: bool = False
    spf_present: bool = False
    dmarc_present: bool = False
    last_checked: float = 0.0
    ttl_seconds: int = 86400 * 7  # 7 days default

    def is_fresh(self, now: float | None = None) -> bool:
        now = now or time.time()
        return (now - self.last_checked) < self.ttl_seconds

    def to_signals(self) -> dict:
        """Convert to signals dict for scoring."""
        return {
            "mx_exists": bool(self.mx_hosts) and not self.no_mx,
            "mx_hosts": self.mx_hosts,
            "mx_resolvers_ok": self.resolvers_ok,
            "mx_agreement": self.agreement,
            "catch_all": self.catch_all,
            "mx_provider": self.mx_provider,
            "spf_present": self.spf_present,
            "dmarc_present": self.dmarc_present,
        }


class DomainMemory:
    """In-memory cache backed by Django ORM for domain intelligence."""

    def __init__(self, ttl_seconds: int = 86400 * 7):
        self._cache: dict[str, DomainFact] = {}
        self._ttl = ttl_seconds

    def get(self, domain: str) -> DomainFact:
        """Get domain fact, creating empty if not exists."""
        domain = domain.lower().strip()
        fact = self._cache.get(domain)
        if fact is None:
            fact = DomainFact(domain=domain, ttl_seconds=self._ttl)
            self._cache[domain] = fact
        return fact

    def patch(self, domain: str, updates: dict) -> None:
        """Update domain fact with new information."""
        fact = self.get(domain)
        for key, value in updates.items():
            if hasattr(fact, key):
                setattr(fact, key, value)
        fact.last_checked = time.time()

    def learn_from_email(self, company: "Company", email: str, source: str) -> str | None:
        """Learn pattern from a verified email and persist to DB."""
        domain = email.split("@", 1)[1].lower()
        # Extract name from email for pattern learning
        local = email.split("@", 1)[0]
        # We need the full name - this would come from the contact
        # For now, just update the domain fact
        fact = self.get(domain)
        if email not in fact.verified_emails:
            fact.verified_emails.append(email)
        return None  # Pattern learning happens via CompanyEmailPattern model

    def clear(self, domain: str | None = None) -> None:
        """Clear cache for a domain or all domains."""
        if domain:
            self._cache.pop(domain.lower(), None)
        else:
            self._cache.clear()


def build_domain_memory_from_company(company: "Company") -> DomainMemory:
    """Build DomainMemory from persisted company patterns and verification results."""
    from apps.email_discovery.models import CompanyEmailPattern, EmailVerificationResult

    mem = DomainMemory()
    # Load patterns
    for pattern_obj in CompanyEmailPattern.objects.filter(company=company):
        fact = mem.get(pattern_obj.domain)
        if not fact.pattern or pattern_obj.confidence > 0.5:
            fact.pattern = pattern_obj.pattern
    # Load verified emails
    for verification in EmailVerificationResult.objects.select_related("candidate").filter(
        candidate__contact__company=company,
        smtp_verified=True,
    ):
        email = verification.candidate.normalized_email
        domain = email.split("@", 1)[1].lower()
        fact = mem.get(domain)
        if email not in fact.verified_emails:
            fact.verified_emails.append(email)
    return mem