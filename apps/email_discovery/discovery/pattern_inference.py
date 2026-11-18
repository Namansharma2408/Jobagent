"""Pattern Inference Provider — generates candidates from learned company patterns."""

from __future__ import annotations

from typing import TYPE_CHECKING

from asgiref.sync import sync_to_async

from apps.email_discovery.core.candidates import candidate_emails, normalize_email
from apps.email_discovery.core.patterns import learned_candidates
from apps.email_discovery.models import EmailCandidate
from apps.email_discovery.providers.base import DiscoveryResult, EmailDiscoveryProvider

if TYPE_CHECKING:
    from apps.leadgen.models import Contact, Company


class PatternInferenceProvider(EmailDiscoveryProvider):
    """Generate email candidates using learned patterns or common conventions."""

    name = "pattern_inference"
    priority = 40  # After database, public website, company resolver

    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """Generate candidates from learned patterns or common patterns."""
        candidates = []
        evidence = []

        if not company:
            return DiscoveryResult(candidates=[], evidence=[])

        domain = self._get_company_domain(company)
        if not domain:
            return DiscoveryResult(candidates=[], evidence=[])

        # 1. Try learned patterns first (wrap sync ORM call)
        from asgiref.sync import sync_to_async
        learned = await sync_to_async(learned_candidates)(company, contact.full_name, domain)
        for email in learned:
            cand, created = await self._get_or_create_candidate(
                contact, email, "pattern_inference", 0.85, 0.9, 0.7,
                source_url=None,
                evidence={"pattern_source": "learned", "domain": domain},
            )
            candidates.append(cand)
            evidence.append({
                "source": "pattern_inference",
                "method": "learned_pattern",
                "email": email,
                "domain": domain,
                "pattern_learned": True,
            })

        # 2. Fall back to common patterns if no learned patterns
        if not learned:
            common = candidate_emails(contact.full_name, domain)
            for i, email in enumerate(common[:5]):  # Top 5 common patterns
                # Lower confidence for guessed patterns
                confidence = 0.6 - (i * 0.05)
                cand, created = await self._get_or_create_candidate(
                    contact, email, "pattern_inference", confidence, 0.5, 0.4,
                    source_url=None,
                    evidence={"pattern_source": "common", "domain": domain, "rank": i + 1},
                )
                candidates.append(cand)
                evidence.append({
                    "source": "pattern_inference",
                    "method": "common_pattern",
                    "email": email,
                    "domain": domain,
                    "pattern_learned": False,
                    "rank": i + 1,
                })

        return DiscoveryResult(candidates=candidates, evidence=evidence)

    def _get_company_domain(self, company: "Company") -> str | None:
        """Get the company's email domain."""
        if company.domain:
            return company.domain.lower()
        if company.website:
            from apps.email_discovery.core.candidates import domain_of
            return domain_of(company.website)
        return None

    async def _get_or_create_candidate(
        self,
        contact: "Contact",
        email: str,
        discovery_method: str,
        discovery_confidence: float,
        identity_confidence: float,
        verification_confidence: float,
        source_url: str | None,
        evidence: dict,
    ) -> tuple[EmailCandidate, bool]:
        """Get or create an email candidate (sync ORM wrapped)."""
        normalized = normalize_email(email)

        def _get_or_create():
            cand, created = EmailCandidate.objects.get_or_create(
                contact=contact,
                normalized_email=normalized,
                defaults={
                    "email": email,
                    "discovery_method": discovery_method,
                    "discovery_confidence": discovery_confidence,
                    "identity_confidence": identity_confidence,
                    "verification_confidence": verification_confidence,
                    "source_url": source_url,
                    "evidence_json": evidence,
                },
            )
            return cand, created

        cand, created = await sync_to_async(_get_or_create)()

        if not created:
            # Update with higher confidence if this discovery is better
            def _update():
                if discovery_confidence > cand.discovery_confidence:
                    cand.discovery_confidence = discovery_confidence
                    cand.identity_confidence = max(cand.identity_confidence, identity_confidence)
                    cand.verification_confidence = max(cand.verification_confidence, verification_confidence)
                    cand.evidence_json = {**cand.evidence_json, **evidence}
                    cand.save(update_fields=[
                        "discovery_confidence", "identity_confidence",
                        "verification_confidence", "evidence_json"
                    ])
            await sync_to_async(_update)()
        return cand, created

    async def health_check(self) -> dict:
        return {
            "provider": self.name,
            "status": "healthy",
            "enabled": True,
        }
