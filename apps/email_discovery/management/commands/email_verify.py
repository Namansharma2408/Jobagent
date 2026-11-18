"""Management command for email verification."""

from __future__ import annotations

import asyncio
from django.core.management.base import BaseCommand, CommandError

from apps.email_discovery.config import get_email_discovery_config
from apps.email_discovery.models import EmailCandidate
from apps.email_discovery.core.verification import VerificationEngine, DomainMemory
from apps.email_discovery.providers import build_mcp_client


class Command(BaseCommand):
    help = "Verify email candidates"

    def add_arguments(self, parser):
        parser.add_argument(
            "--candidate-id",
            type=str,
            help="Verify a single candidate by UUID",
        )
        parser.add_argument(
            "--contact-id",
            type=str,
            help="Verify all candidates for a contact",
        )
        parser.add_argument(
            "--unverified",
            action="store_true",
            help="Verify all unverified candidates",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum candidates to verify",
        )
        parser.add_argument(
            "--deep",
            action="store_true",
            help="Run deep verification (SMTP if available)",
        )
        parser.add_argument(
            "--reverify",
            action="store_true",
            help="Re-verify already verified candidates",
        )

    def handle(self, *args, **options):
        config = get_email_discovery_config()

        if options["candidate_id"]:
            candidates = self._get_candidate_by_id(options["candidate_id"])
        elif options["contact_id"]:
            candidates = self._get_candidates_for_contact(options["contact_id"])
        elif options["unverified"]:
            candidates = self._get_unverified_candidates(options["limit"])
        else:
            raise CommandError(
                "Specify one of: --candidate-id, --contact-id, or --unverified"
            )

        if not candidates:
            self.stdout.write(self.style.WARNING("No candidates to verify"))
            return

        self.stdout.write(f"Verifying {len(candidates)} candidates...")

        # Build MCP client if needed
        mcp_client = build_mcp_client(config) if config.verification.smtp else None

        # Run verification
        stats = asyncio.run(self._verify_candidates(candidates, config, mcp_client, options["deep"]))

        self.stdout.write(self.style.SUCCESS(
            "\nVerification complete"
        ))
        self.stdout.write(f"  Verified: {stats['verified']}")
        self.stdout.write(f"  Safe: {stats['safe']}")
        self.stdout.write(f"  Risky: {stats['risky']}")
        self.stdout.write(f"  Bad: {stats['bad']}")
        self.stdout.write(f"  Errors: {stats['errors']}")

        if mcp_client:
            asyncio.run(mcp_client.close())

    def _get_candidate_by_id(self, candidate_id_str: str) -> list[EmailCandidate]:
        import uuid
        try:
            candidate_id = uuid.UUID(candidate_id_str)
        except ValueError:
            raise CommandError(f"Invalid candidate ID: {candidate_id_str}")
        candidate = EmailCandidate.objects.select_related("contact", "contact__company").filter(
            candidate_id=candidate_id
        ).first()
        if not candidate:
            raise CommandError(f"Candidate not found: {candidate_id}")
        return [candidate]

    def _get_candidates_for_contact(self, contact_id_str: str) -> list[EmailCandidate]:
        import uuid
        try:
            contact_id = uuid.UUID(contact_id_str)
        except ValueError:
            raise CommandError(f"Invalid contact ID: {contact_id_str}")
        return list(EmailCandidate.objects.select_related("contact", "contact__company").filter(
            contact_id=contact_id
        ))

    def _get_unverified_candidates(self, limit: int) -> list[EmailCandidate]:
        return list(EmailCandidate.objects.select_related("contact", "contact__company").filter(
            verification_status="unknown"
        )[:limit])

    async def _verify_candidates(
        self,
        candidates: list[EmailCandidate],
        config,
        mcp_client,
        deep: bool,
    ) -> dict:
        """Verify a list of candidates."""
        domain_memory = DomainMemory(
            ttl_seconds=config.verification.cache_ttl_days * 86400
        )
        engine = VerificationEngine(
            domain_memory=domain_memory,
            config=config,
            mcp_client=mcp_client,
        )

        stats = {"verified": 0, "safe": 0, "risky": 0, "bad": 0, "errors": 0}

        for candidate in candidates:
            try:
                contact = candidate.contact
                company = contact.company

                verification = engine.verify_candidate(candidate, contact, company, deep=deep)

                stats["verified"] += 1
                tier = verification.candidate.verification_status
                if tier in ["verified", "publicly_confirmed"]:
                    stats["safe"] += 1
                elif tier in ["pattern_guess", "catch_all_guess"]:
                    stats["risky"] += 1
                elif tier in ["none", "invalid", "bad"]:
                    stats["bad"] += 1

                self.stdout.write(
                    f"  {candidate.email}: {verification.candidate.verification_status} "
                    f"(tier: {candidate.evidence_json.get('tier', 'unknown')})"
                )

            except Exception as e:
                stats["errors"] += 1
                self.stdout.write(self.style.ERROR(f"  {candidate.email}: ERROR - {e}"))

        return stats