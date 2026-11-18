"""Tests for candidate generation and email permutation logic."""

from __future__ import annotations


from apps.email_discovery.core.candidates import (
    ascii_fold,
    name_parts,
    fill,
    candidate_emails,
    is_role_account,
    is_disposable,
    is_free_provider,
    is_common_pattern,
    domain_of,
    is_probable_domain,
    local_tokens,
    normalize_email,
)


class TestAsciiFold:
    def test_basic_ascii(self):
        assert ascii_fold("John") == "john"
        assert ascii_fold("JOHN") == "john"

    def test_unicode_characters(self):
        assert ascii_fold("Müller") == "muller"
        assert ascii_fold("Łukasz") == "lukasz"
        assert ascii_fold("Jakubův") == "jakubuv"
        assert ascii_fold("José") == "jose"
        assert ascii_fold("São Paulo") == "sao paulo"

    def test_empty_and_none(self):
        assert ascii_fold("") == ""
        assert ascii_fold(None) == ""


class TestNameParts:
    def test_simple_names(self):
        assert name_parts("Ada Lovelace") == ("ada", "lovelace")
        assert name_parts("Grace Hopper") == ("grace", "hopper")

    def test_single_name(self):
        assert name_parts("Cher") == ("cher", "")
        assert name_parts("Madonna") == ("madonna", "")

    def test_compound_names(self):
        assert name_parts("Mary Jane Watson") == ("mary", "watson")
        assert name_parts("Jean-Luc Picard") == ("jeanluc", "picard")

    def test_unicode_names(self):
        assert name_parts("José María") == ("jose", "maria")
        assert name_parts("Łukasz Nowak") == ("lukasz", "nowak")

    def test_empty(self):
        assert name_parts("") == (None, None)
        assert name_parts("   ") == (None, None)


class TestFill:
    def test_valid_templates(self):
        assert fill("{first}.{last}", "ada", "lovelace") == "ada.lovelace"
        assert fill("{first}", "ada", "lovelace") == "ada"
        assert fill("{first}{last}", "ada", "lovelace") == "adalovelace"
        assert fill("{f}{last}", "ada", "lovelace") == "alovelace"
        assert fill("{first}_{last}", "ada", "lovelace") == "ada_lovelace"
        assert fill("{f}.{last}", "ada", "lovelace") == "a.lovelace"
        assert fill("{last}", "ada", "lovelace") == "lovelace"
        assert fill("{last}.{first}", "ada", "lovelace") == "lovelace.ada"
        assert fill("{first}.{f}", "ada", "lovelace") == "ada.a"
        assert fill("{last}{f}", "ada", "lovelace") == "lovelacea"

    def test_missing_last(self):
        assert fill("{first}.{last}", "ada", "") is None
        assert fill("{f}{last}", "ada", "") is None
        assert fill("{first}", "ada", "") == "ada"

    def test_missing_first(self):
        assert fill("{first}.{last}", None, "lovelace") is None
        assert fill("{first}", None, "lovelace") is None


class TestCandidateEmails:
    def test_basic_generation(self):
        emails = candidate_emails("Ada Lovelace", "example.com")
        assert "ada.lovelace@example.com" in emails
        assert "adalovelace@example.com" in emails
        assert "alovelace@example.com" in emails
        assert "ada@example.com" in emails

    def test_single_name(self):
        emails = candidate_emails("Cher", "example.com")
        assert emails == ["cher@example.com"]

    def test_ordering(self):
        """Most common patterns first."""
        emails = candidate_emails("Ada Lovelace", "example.com")
        # First two should be first.last and first
        assert emails[0] == "ada.lovelace@example.com"
        assert emails[1] == "ada@example.com"

    def test_unicode(self):
        emails = candidate_emails("José María", "example.com")
        assert "jose.maria@example.com" in emails
        assert "jmaria@example.com" in emails

    def test_deduplication(self):
        """Same pattern shouldn't produce duplicates."""
        emails = candidate_emails("A B", "example.com")
        assert len(emails) == len(set(emails))


class TestRoleAccount:
    def test_known_roles(self):
        for role in ["info", "admin", "support", "sales", "hello", "team"]:
            assert is_role_account(f"{role}@example.com") is True

    def test_not_roles(self):
        for name in ["ada", "john", "alovelace", "ada.lovelace"]:
            assert is_role_account(f"{name}@example.com") is False

    def test_case_insensitive(self):
        assert is_role_account("INFO@example.com") is True
        assert is_role_account("Sales@EXAMPLE.COM") is True


class TestDisposable:
    def test_known_disposable(self):
        for domain in ["mailinator.com", "10minutemail.com", "tempmail.com", "guerrillamail.com"]:
            assert is_disposable(domain) is True

    def test_not_disposable(self):
        for domain in ["gmail.com", "example.com", "company.com", "proton.me"]:
            assert is_disposable(domain) is False


class TestFreeProvider:
    def test_known_free(self):
        for domain in ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "proton.me", "icloud.com"]:
            assert is_free_provider(domain) is True

    def test_not_free(self):
        for domain in ["company.com", "example.org", "university.edu"]:
            assert is_free_provider(domain) is False


class TestCommonPattern:
    def test_first_last(self):
        assert is_common_pattern("ada.lovelace@example.com", "Ada Lovelace") is True

    def test_first_only(self):
        assert is_common_pattern("ada@example.com", "Ada Lovelace") is True

    def test_not_common(self):
        assert is_common_pattern("alovelace@example.com", "Ada Lovelace") is False
        assert is_common_pattern("ada_lovelace@example.com", "Ada Lovelace") is False


class TestDomainOf:
    def test_urls(self):
        assert domain_of("https://www.example.com") == "example.com"
        assert domain_of("http://example.com/path") == "example.com"
        assert domain_of("www.example.com") == "example.com"
        assert domain_of("example.com") == "example.com"
        assert domain_of("sub.example.com") == "sub.example.com"

    def test_edge_cases(self):
        assert domain_of("") is None
        assert domain_of(None) is None
        assert domain_of("not a url") == "not a url"


class TestIsProbableDomain:
    def test_valid_domains(self):
        assert is_probable_domain("example.com") is True
        assert is_probable_domain("company.org") is True
        assert is_probable_domain("sub.domain.co.uk") is True

    def test_invalid_domains(self):
        assert is_probable_domain("") is False
        assert is_probable_domain("react.js") is False
        assert is_probable_domain("config.yaml") is False
        assert is_probable_domain("app.py") is False
        assert is_probable_domain("notadomain") is False
        assert is_probable_domain("example.c") is False  # TLD too short


class TestLocalTokens:
    def test_structured(self):
        assert local_tokens("ada.lovelace") == ["ada", "lovelace"]
        assert local_tokens("a_lovelace") == ["a", "lovelace"]
        assert local_tokens("ada-lovelace") == ["ada", "lovelace"]
        assert local_tokens("adalovelace") == ["adalovelace"]

    def test_with_numbers(self):
        # Numbers are filtered out - only alphabetic tokens kept
        assert local_tokens("ada2.lovelace") == ["lovelace"]
        assert local_tokens("ada.lovelace2") == ["ada"]


class TestNormalizeEmail:
    def test_lowercase(self):
        assert normalize_email("ADA@EXAMPLE.COM") == "ada@example.com"
        assert normalize_email("Ada.Lovelace@Example.Com") == "ada.lovelace@example.com"

    def test_whitespace(self):
        assert normalize_email("  ada@example.com  ") == "ada@example.com"