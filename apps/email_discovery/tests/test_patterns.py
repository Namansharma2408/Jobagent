"""Tests for email pattern learning."""

from __future__ import annotations

import pytest
from unittest.mock import Mock

from apps.email_discovery.core.patterns import (
    derive_pattern,
    learn_from_email,
    learned_candidates,
    matches_learned,
)


class TestDerivePattern:
    def test_first_last(self):
        assert derive_pattern("ada.lovelace", "Ada Lovelace") == "{first}.{last}"

    def test_first_only(self):
        assert derive_pattern("ada", "Ada Lovelace") == "{first}"

    def test_firstlast(self):
        assert derive_pattern("adalovelace", "Ada Lovelace") == "{first}{last}"

    def test_flast(self):
        assert derive_pattern("alovelace", "Ada Lovelace") == "{f}{last}"

    def test_first_underscore_last(self):
        assert derive_pattern("ada_lovelace", "Ada Lovelace") == "{first}_{last}"

    def test_f_dot_last(self):
        assert derive_pattern("a.lovelace", "Ada Lovelace") == "{f}.{last}"

    def test_last_first(self):
        assert derive_pattern("lovelace.ada", "Ada Lovelace") == "{last}.{first}"

    def test_no_match(self):
        assert derive_pattern("random123", "Ada Lovelace") is None
        assert derive_pattern("xyz", "Ada Lovelace") is None

    def test_missing_name(self):
        assert derive_pattern("ada.lovelace", "") is None
        assert derive_pattern("ada.lovelace", None) is None

    def test_prefers_most_specific(self):
        """When multiple templates match, prefer the most specific (longest rendered)."""
        # "ada" could match {first} or {first}.{last} if last is empty
        # But with full name, {first}.{last} is more specific
        pattern = derive_pattern("ada.lovelace", "Ada Lovelace")
        # Should prefer {first}.{last} over {first} because it's more informative
        assert pattern == "{first}.{last}"


@pytest.mark.django_db
class TestLearnFromEmail:
    def test_learns_pattern(self):
        from apps.email_discovery.models import Company
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )

        result = learn_from_email(company, "example.com", "ada.lovelace@example.com", "Ada Lovelace")
        assert result == "{first}.{last}"

        # Verify pattern was created
        from apps.email_discovery.models import CompanyEmailPattern
        pattern = CompanyEmailPattern.objects.filter(company=company).first()
        assert pattern is not None
        assert pattern.pattern == "{first}.{last}"
        assert len(pattern.supporting_examples) == 1

    def test_skips_free_provider(self):
        from apps.email_discovery.models import Company
        company = Company.objects.create(
            key="domain:gmail.com",
            name="Gmail",
            normalized_name="gmail",
            domain="gmail.com",
        )
        result = learn_from_email(company, "gmail.com", "ada@gmail.com", "Ada Lovelace")
        assert result is None

    def test_skips_different_domain(self):
        from apps.email_discovery.models import Company
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        result = learn_from_email(company, "example.com", "ada@gmail.com", "Ada Lovelace")
        assert result is None

    def test_skips_none_inputs(self):
        from apps.email_discovery.models import Company
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        assert learn_from_email(None, "example.com", "ada@example.com", "Ada") is None
        assert learn_from_email(company, None, "ada@example.com", "Ada") is None
        assert learn_from_email(company, "example.com", None, "Ada") is None
        assert learn_from_email(company, "example.com", "ada@example.com", None) is None


@pytest.mark.django_db
class TestLearnedCandidates:
    def test_returns_learned_patterns(self):
        from apps.email_discovery.models import Company, CompanyEmailPattern
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        CompanyEmailPattern.objects.create(
            company=company,
            domain="example.com",
            pattern="{first}.{last}",
            confidence=0.9,
        )
        CompanyEmailPattern.objects.create(
            company=company,
            domain="example.com",
            pattern="{first}",
            confidence=0.8,
        )

        emails = learned_candidates(company, "Ada Lovelace", "example.com")
        assert "ada.lovelace@example.com" in emails
        assert "ada@example.com" in emails

    def test_deduplicates(self):
        from apps.email_discovery.models import Company, CompanyEmailPattern
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        CompanyEmailPattern.objects.create(
            company=company,
            domain="example.com",
            pattern="{first}.{last}",
            confidence=0.9,
        )
        # Test that duplicate pattern raises IntegrityError (unique constraint)
        import pytest
        with pytest.raises(Exception):
            CompanyEmailPattern.objects.create(
                company=company,
                domain="example.com",
                pattern="{first}.{last}",  # Same pattern
                confidence=0.7,
            )

    def test_empty_without_company(self):
        assert learned_candidates(None, "Ada", "example.com") == []

    def test_empty_without_domain(self):
        from apps.email_discovery.models import Company
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        assert learned_candidates(company, "Ada", "") == []

    def test_empty_without_first_name(self):
        from apps.email_discovery.models import Company, CompanyEmailPattern
        company = Company.objects.create(
            key="domain:example.com",
            name="Example Corp",
            normalized_name="example corp",
            domain="example.com",
        )
        CompanyEmailPattern.objects.create(
            company=company,
            domain="example.com",
            pattern="{last}",
            confidence=0.9,
        )
        emails = learned_candidates(company, "", "example.com")
        assert emails == []


class TestMatchesLearned:
    def test_matches(self):
        company = Mock()
        pattern = Mock(pattern="{first}.{last}")
        company.email_patterns.filter.return_value.exists.return_value = True

        # Mock learned_candidates to return the email
        import apps.email_discovery.core.patterns as patterns_module
        original = patterns_module.learned_candidates
        patterns_module.learned_candidates = lambda c, n, d: ["ada.lovelace@example.com"]

        try:
            result = matches_learned(company, "ada.lovelace@example.com", "Ada Lovelace")
            assert result is True
        finally:
            patterns_module.learned_candidates = original

    def test_no_match(self):
        company = Mock()
        import apps.email_discovery.core.patterns as patterns_module
        original = patterns_module.learned_candidates
        patterns_module.learned_candidates = lambda c, n, d: ["other@example.com"]

        try:
            result = matches_learned(company, "ada.lovelace@example.com", "Ada Lovelace")
            assert result is False
        finally:
            patterns_module.learned_candidates = original