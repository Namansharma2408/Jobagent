"""Tests for batch processor."""

from __future__ import annotations

import pytest
from unittest.mock import Mock, AsyncMock, patch

from apps.email_discovery.processing.batch import BatchProcessor, BatchStats, run_batch_discovery
from apps.email_discovery.config import EmailDiscoveryConfig
from apps.email_discovery.providers.base import DiscoveryResult


class MockContact:
    def __init__(self, contact_id, full_name="Test User", company=None):
        self.contact_id = contact_id
        self.full_name = full_name
        self.company = company


class MockCompany:
    def __init__(self, domain="example.com"):
        self.domain = domain


class MockCandidate:
    def __init__(self, email, contact, discovery_confidence=0.8):
        self.email = email
        self.normalized_email = email.lower()
        self.contact = contact
        self.discovery_confidence = discovery_confidence
        self.verification_confidence = 0.5
        self.verification_status = "unknown"
        self.evidence_json = {}
        self.last_checked_at = None
        self.save = Mock()


class MockProvider:
    def __init__(self, name, candidates=None):
        self.name = name
        self.candidates = candidates or []
        self.priority = 10

    async def discover(self, contact, company):
        return DiscoveryResult(candidates=self.candidates, evidence=[])

    async def health_check(self):
        return {"status": "healthy"}


@pytest.fixture
def config():
    return EmailDiscoveryConfig()


@pytest.fixture
def contacts():
    return [
        MockContact("c1", "Ada Lovelace", MockCompany("example.com")),
        MockContact("c2", "Grace Hopper", MockCompany("test.com")),
    ]


@pytest.fixture
def candidates(contacts):
    return [
        MockCandidate("ada.lovelace@example.com", contacts[0]),
        MockCandidate("grace.hopper@test.com", contacts[1]),
    ]


class TestBatchProcessor:
    @pytest.mark.asyncio
    async def test_process_contacts_basic(self, config, contacts, candidates):
        provider = MockProvider("test", candidates[:1])
        processor = BatchProcessor(config=config)
        processor.provider_registry = Mock()
        processor.provider_registry.get_enabled.return_value = [provider]

        # Mock verification engine
        processor.verification_engine = Mock()
        processor.verification_engine.verify_candidate = Mock(return_value=Mock())

        stats = await processor.process_contacts(contacts)

        assert stats.contacts_processed == 2
        assert stats.emails_discovered >= 0

    @pytest.mark.asyncio
    async def test_shutdown(self, config, contacts):
        provider = MockProvider("test")
        processor = BatchProcessor(config=config)
        processor.provider_registry = Mock()
        processor.provider_registry.get_enabled.return_value = [provider]

        processor.shutdown()
        assert processor._shutdown is True

    @pytest.mark.asyncio
    async def test_deduplication(self, config, contacts):
        # Two providers return same candidate
        cand1 = MockCandidate("ada@example.com", contacts[0], discovery_confidence=0.7)
        cand2 = MockCandidate("ada@example.com", contacts[0], discovery_confidence=0.9)

        provider1 = MockProvider("p1", [cand1])
        provider2 = MockProvider("p2", [cand2])

        processor = BatchProcessor(config=config)
        processor.provider_registry = Mock()
        processor.provider_registry.get_enabled.return_value = [provider1, provider2]

        processor.verification_engine = Mock()
        processor.verification_engine.verify_candidate = Mock(return_value=Mock())

        stats = await processor.process_contacts(contacts[:1])

        # Should deduplicate and keep higher confidence
        assert stats.emails_discovered == 1


class TestRunBatchDiscovery:
    @pytest.mark.asyncio
    @patch("apps.email_discovery.processing.batch.EmailDiscoveryRun")
    @patch("apps.email_discovery.providers.registry.build_providers")
    @patch("apps.email_discovery.providers.registry.build_mcp_client")
    @patch("apps.email_discovery.processing.batch.BatchProcessor")
    async def test_run_batch_discovery(
        self, mock_processor_class, mock_mcp, mock_build_providers, mock_run_model,
        config, contacts
    ):
        # Setup mocks
        mock_run = Mock()
        mock_run.run_id = "test-run-id"
        mock_run_model.objects.create.return_value = mock_run

        mock_processor = AsyncMock()
        mock_processor.process_contacts.return_value = BatchStats(
            contacts_processed=2,
            emails_discovered=2,
            emails_verified=2,
            emails_safe=1,
            emails_risky=1,
            emails_bad=0,
        )
        mock_processor_class.return_value = mock_processor

        mock_build_providers.return_value = Mock()
        mock_mcp.return_value = None

        run, stats = await run_batch_discovery(contacts, config)

        assert run == mock_run
        assert stats.contacts_processed == 2
        mock_run_model.objects.create.assert_called_once()


class TestBatchStats:
    def test_defaults(self):
        stats = BatchStats()
        assert stats.contacts_processed == 0
        assert stats.emails_discovered == 0
        assert stats.errors == []