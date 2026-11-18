"""Batch Processor — async, paced, resumable email discovery for multiple contacts."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

from asgiref.sync import sync_to_async

from apps.email_discovery.config import get_email_discovery_config
from apps.email_discovery.models import EmailDiscoveryRun
from apps.email_discovery.providers import get_provider_registry
from apps.email_discovery.core.verification import VerificationEngine, DomainMemory
from apps.pacing.controller import get_pacing_controller

if TYPE_CHECKING:
    from apps.leadgen.models import Contact
    from apps.email_discovery.config import EmailDiscoveryConfig
    from apps.email_discovery.providers import EmailDiscoveryProvider, MCPClient


@dataclass
class BatchStats:
    contacts_processed: int = 0
    emails_discovered: int = 0
    emails_verified: int = 0
    emails_safe: int = 0
    emails_risky: int = 0
    emails_bad: int = 0
    errors: list[str] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    checkpoint: dict = field(default_factory=dict)


class BatchProcessor:
    """Process multiple contacts for email discovery with pacing and checkpointing."""

    def __init__(
        self,
        config: "EmailDiscoveryConfig" | None = None,
        mcp_client: "MCPClient" | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
    ):
        self.config = config or get_email_discovery_config()
        self.mcp_client = mcp_client
        self.progress_callback = progress_callback
        self.pacing = get_pacing_controller()
        self.provider_registry = get_provider_registry()
        self.domain_memory = DomainMemory(
            ttl_seconds=self.config.verification.cache_ttl_days * 86400
        )
        self.verification_engine = VerificationEngine(
            domain_memory=self.domain_memory,
            config=self.config,
            mcp_client=mcp_client,
        )
        self._running = False
        self._shutdown = False

    async def process_contacts(
        self,
        contacts: list["Contact"],
        run: EmailDiscoveryRun | None = None,
        resume_from: int = 0,
    ) -> BatchStats:
        """Process a list of contacts for email discovery."""
        self._running = True
        self._shutdown = False

        stats = BatchStats()
        providers = self.provider_registry.get_enabled(self.config)

        # Limit contacts per run
        max_contacts = min(len(contacts), self.config.limits.max_contacts_per_run)
        contacts = contacts[resume_from:resume_from + max_contacts]

        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.config.batch.max_concurrency)

        # Create per-domain semaphores
        domain_semaphores: dict[str, asyncio.Semaphore] = {}

        async def process_one(contact: "Contact", index: int) -> bool:
            """Process a single contact."""
            if self._shutdown:
                return False

            async with semaphore:
                # Per-domain rate limiting
                company = contact.company
                domain = company.domain if company else "unknown"
                if domain not in domain_semaphores:
                    domain_semaphores[domain] = asyncio.Semaphore(2)  # Max 2 per domain

                async with domain_semaphores[domain]:
                    try:
                        return await self._process_contact(contact, providers, stats)
                    except Exception as e:
                        stats.errors.append(f"Contact {contact.contact_id}: {e}")
                        return False
                    finally:
                        stats.contacts_processed += 1
                        if self.progress_callback:
                            self.progress_callback(stats.contacts_processed, max_contacts)

        # Process in batches
        for i in range(0, len(contacts), self.config.batch.size):
            if self._shutdown:
                break

            batch = contacts[i:i + self.config.batch.size]
            tasks = [process_one(contact, i + j) for j, contact in enumerate(batch)]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Handle exceptions
            for j, result in enumerate(results):
                if isinstance(result, Exception):
                    stats.errors.append(f"Batch {i//self.config.batch.size}, item {j}: {result}")

            # Checkpoint
            if run:
                run.checkpoint = {
                    "last_processed_index": i + len(batch) + resume_from,
                    "contacts_processed": stats.contacts_processed,
                }
                run.contacts_processed = stats.contacts_processed
                run.emails_discovered = stats.emails_discovered
                run.emails_verified = stats.emails_verified
                run.emails_safe = stats.emails_safe
                run.emails_risky = stats.emails_risky
                run.emails_bad = stats.emails_bad
                run.errors = stats.errors
                await sync_to_async(run.save)(update_fields=[
                    "checkpoint", "contacts_processed", "emails_discovered",
                    "emails_verified", "emails_safe", "emails_risky",
                    "emails_bad", "errors"
                ])

            # Pacing delay between batches
            if i + self.config.batch.size < len(contacts):
                await asyncio.sleep(1.0)

        self._running = False
        return stats

    async def _process_contact(
        self,
        contact: "Contact",
        providers: list["EmailDiscoveryProvider"],
        stats: BatchStats,
    ) -> bool:
        """Process a single contact through all providers."""
        company = contact.company

        # Collect candidates from all providers
        all_candidates = []
        all_evidence = []

        for provider in providers:
            try:
                result = await provider.discover(contact, company)
                all_candidates.extend(result.candidates)
                all_evidence.extend(result.evidence)
            except Exception as e:
                import traceback
                stats.errors.append(f"Provider {provider.name} failed for {contact.contact_id}: {e}\n{traceback.format_exc()}")

        # Deduplicate candidates
        unique_candidates = self._deduplicate_candidates(all_candidates)
        stats.emails_discovered += len(unique_candidates)

        if not unique_candidates:
            return False

        # Verify each candidate
        for candidate in unique_candidates:
            try:
                # Wrap sync verification engine call in sync_to_async
                verification = await sync_to_async(self.verification_engine.verify_candidate)(
                    candidate, contact, company, deep=False
                )
                stats.emails_verified += 1

                # Update stats based on tier (use candidate directly to avoid reverse FK query)
                tier = candidate.verification_status
                if tier in ["verified", "publicly_confirmed"]:
                    stats.emails_safe += 1
                elif tier in ["pattern_guess", "catch_all_guess", "risky"]:
                    stats.emails_risky += 1
                elif tier in ["none", "invalid", "bad"]:
                    stats.emails_bad += 1

            except Exception as e:
                import traceback
                stats.errors.append(f"Verification failed for {candidate.email}: {e}\n{traceback.format_exc()}")

        return len(unique_candidates) > 0

    def _deduplicate_candidates(self, candidates: list) -> list:
        """Deduplicate candidates by normalized email, keeping highest confidence."""
        seen = {}
        for cand in candidates:
            key = cand.normalized_email
            if key not in seen or cand.discovery_confidence > seen[key].discovery_confidence:
                seen[key] = cand
        return list(seen.values())

    def shutdown(self):
        """Request graceful shutdown."""
        self._shutdown = True

    @property
    def is_running(self) -> bool:
        return self._running


async def run_batch_discovery(
    contacts: list["Contact"],
    config: "EmailDiscoveryConfig" | None = None,
    mcp_client: "MCPClient" | None = None,
    run_id: str | None = None,
) -> tuple[EmailDiscoveryRun, BatchStats]:
    """High-level function to run batch discovery."""
    from django.utils import timezone
    config = config or get_email_discovery_config()

    # Create or get run (sync ORM calls wrapped)
    if run_id:
        run = await sync_to_async(EmailDiscoveryRun.objects.get)(run_id=run_id)
    else:
        run = await sync_to_async(EmailDiscoveryRun.objects.create)(
            status=EmailDiscoveryRun.STATUS_RUNNING,
            config_snapshot={
                "batch_size": config.batch.size,
                "max_concurrency": config.batch.max_concurrency,
                "verification": {
                    "smtp": config.verification.smtp,
                    "gravatar": config.verification.gravatar,
                },
            },
        )

    run.status = EmailDiscoveryRun.STATUS_RUNNING
    run.started_at = timezone.now()
    await sync_to_async(run.save)()

    processor = BatchProcessor(config, mcp_client)
    stats = await processor.process_contacts(contacts, run)

    # Finalize run
    run.status = EmailDiscoveryRun.STATUS_COMPLETED
    run.completed_at = timezone.now()
    run.contacts_processed = stats.contacts_processed
    run.emails_discovered = stats.emails_discovered
    run.emails_verified = stats.emails_verified
    run.emails_safe = stats.emails_safe
    run.emails_risky = stats.emails_risky
    run.emails_bad = stats.emails_bad
    run.errors = stats.errors
    await sync_to_async(run.save)()

    return run, stats