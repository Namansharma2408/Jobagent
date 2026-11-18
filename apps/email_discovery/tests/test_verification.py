"""Tests for email verification engine."""

from __future__ import annotations

import pytest
from unittest.mock import Mock, patch

from apps.email_discovery.core.verification import (
    VerificationEngine,
    VerificationSignals,
)
from apps.email_discovery.core.domain_memory import DomainMemory
from apps.email_discovery.models import EmailCandidate
from apps.leadgen.models import Contact, Company


class TestVerificationSignals:
    def test_defaults(self):
        signals = VerificationSignals()
        assert signals.mx_hosts == []
        assert signals.syntax_valid is False
        assert signals.mx_exists is False

    def test_to_dict(self):
        signals = VerificationSignals(mx_exists=True, mx_hosts=["mx.example.com"])
        d = signals.to_dict()
        assert d["mx_exists"] is True
        assert d["mx_hosts"] == ["mx.example.com"]


@pytest.mark.django_db
class TestVerificationEngine:
    @pytest.fixture
    def engine(self):
        config = Mock()
        config.verification.smtp = False
        config.verification.gravatar = True
        config.verification.cache_ttl_days = 30
        return VerificationEngine(
            domain_memory=DomainMemory(),
            config=config,
            mcp_client=None,
        )

    @pytest.fixture
    def company(self):
        return Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
            website="https://example.com",
        )

    @pytest.fixture
    def contact(self, company):
        return Contact.objects.create(
            full_name="Ada Lovelace",
            normalized_name="ada lovelace",
            current_job_title="Engineering Manager",
            persona_category="tier_a_direct_technical_hiring",
            company=company,
            linkedin_profile_url="https://linkedin.com/in/ada",
        )

    @pytest.fixture
    def candidate(self, contact):
        return EmailCandidate.objects.create(
            contact=contact,
            email="ada.lovelace@example.com",
            normalized_email="ada.lovelace@example.com",
            discovery_method="pattern_inference",
        )

    def test_syntax_validation(self, engine, contact, company, candidate):
        # Valid email
        candidate.normalized_email = "ada.lovelace@example.com"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)
        assert signals.syntax_valid is True

        # Invalid email
        candidate.normalized_email = "not-an-email"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)
        assert signals.syntax_valid is False

    def test_classification_signals(self, engine, contact, company, candidate):
        candidate.normalized_email = "ada.lovelace@example.com"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)

        assert signals.disposable is False
        assert signals.free_provider is False
        assert signals.role_account is False
        assert signals.common_pattern is True

    def test_disposable_detection(self, engine, contact, company, candidate):
        candidate.normalized_email = "test@mailinator.com"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)
        assert signals.disposable is True

    def test_free_provider_detection(self, engine, contact, company, candidate):
        candidate.normalized_email = "test@gmail.com"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)
        assert signals.free_provider is True

    def test_role_account_detection(self, engine, contact, company, candidate):
        candidate.normalized_email = "info@example.com"
        candidate.save()
        signals = engine._collect_signals(candidate, contact, company, deep=False)
        assert signals.role_account is True

    @patch("apps.email_discovery.core.verification.requests.get")
    def test_dns_lookup(self, mock_get, engine, contact, company, candidate):
        candidate.normalized_email = "ada@example.com"
        candidate.save()

        # Mock successful DNS response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "Answer": [
                {"type": 15, "data": "10 aspmx.l.google.com"},
                {"type": 15, "data": "20 alt1.aspmx.l.google.com"},
            ]
        }
        mock_get.return_value = mock_response

        mx_info = engine._lookup_mx("example.com")
        hosts = mx_info["hosts"]
        assert "aspmx.l.google.com" in hosts
        assert "alt1.aspmx.l.google.com" in hosts
        assert len(hosts) == 2

    @patch("apps.email_discovery.core.verification.requests.get")
    def test_dns_agreement(self, mock_get, engine, contact, company, candidate):
        candidate.normalized_email = "ada@example.com"
        candidate.save()

        # Both resolvers return same MX hosts
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "Answer": [{"type": 15, "data": "10 mx.example.com"}]
        }
        mock_get.return_value = mock_response

        mx_info = engine._lookup_mx("example.com")
        assert mx_info["agreement"] is True

    @patch("apps.email_discovery.core.verification.requests.get")
    def test_dns_no_agreement(self, mock_get, engine, contact, company, candidate):
        candidate.normalized_email = "ada@example.com"
        candidate.save()

        # Resolvers return different hosts
        call_count = [0]

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            mock_resp = Mock()
            mock_resp.status_code = 200
            if call_count[0] == 1:
                mock_resp.json.return_value = {
                    "Answer": [{"type": 15, "data": "10 mx1.example.com"}]
                }
            else:
                mock_resp.json.return_value = {
                    "Answer": [{"type": 15, "data": "10 mx2.example.com"}]
                }
            return mock_resp

        mock_get.side_effect = side_effect

        mx_info = engine._lookup_mx("example.com")
        assert mx_info["agreement"] is False

    def test_provider_classification(self, engine):
        assert engine._classify_provider(["aspmx.l.google.com"]) == "google"
        assert engine._classify_provider(["mx1.outlook.com"]) == "microsoft"
        assert engine._classify_provider(["mx.zoho.com"]) == "zoho"
        assert engine._classify_provider(["mx.protonmail.ch"]) == "proton"
        assert engine._classify_provider(["unknown.host"]) is None

    @patch("apps.email_discovery.core.verification.requests.head")
    def test_gravatar_check(self, mock_head, engine, contact, company, candidate):
        candidate.normalized_email = "ada@example.com"
        candidate.save()

        # Gravatar exists
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_head.return_value = mock_resp

        assert engine._check_gravatar("ada@example.com") is True

        # Gravatar doesn't exist - new email
        mock_resp.status_code = 404
        assert engine._check_gravatar("ada2@example.com") is False

    def test_learned_pattern_check(self, engine, contact, company, candidate):
        candidate.normalized_email = "ada.lovelace@example.com"
        candidate.save()

        # Mock the matches_learned function (imported in verification module)
        with patch("apps.email_discovery.core.verification.matches_learned") as mock_learned:
            mock_learned.return_value = True
            signals = VerificationSignals()
            signals.learned_pattern_match = engine._check_learned_pattern(company, candidate, contact)
            assert signals.learned_pattern_match is True

            mock_learned.return_value = False
            signals = VerificationSignals()
            signals.learned_pattern_match = engine._check_learned_pattern(company, candidate, contact)
            assert signals.learned_pattern_match is False