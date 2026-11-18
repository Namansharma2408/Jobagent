"""Tests for consensus scoring."""

from __future__ import annotations


from apps.email_discovery.core.scoring import assess, score_signals


class TestAssess:
    """Test the v3 consensus assessment."""

    def test_groundtruth_exact_safe(self):
        """Ground truth email should be safe."""
        signals = {
            "mx_exists": True,
            "groundtruth_exact": True,
            "role_account": False,
        }
        result = assess(signals)
        assert result["tier"] == "safe"
        assert result["confidence"] == "verified"
        assert result["score"] >= 90
        assert "found publicly" in result["reasons"][0]

    def test_groundtruth_role_account_still_safe(self):
        """Role account with ground truth should still be safe."""
        signals = {
            "mx_exists": True,
            "groundtruth_exact": True,
            "role_account": True,
        }
        result = assess(signals)
        assert result["tier"] == "safe"
        assert "published team/role address" in result["reasons"]

    def test_smtp_verified_safe(self):
        """SMTP verified (non-catch-all) should be safe."""
        signals = {
            "mx_exists": True,
            "smtp_verified": True,
            "catch_all": False,
            "mx_agreement": True,
            "common_pattern": True,
        }
        result = assess(signals)
        assert result["tier"] == "safe"
        assert result["confidence"] == "verified"
        assert "SMTP-verified mailbox" in result["reasons"][0]

    def test_observed_pattern_safe(self):
        """Observed pattern (from real address) should be safe even without SMTP."""
        signals = {
            "mx_exists": True,
            "observed_pattern": True,
            "catch_all": False,
        }
        result = assess(signals)
        assert result["tier"] == "safe"
        assert result["confidence"] == "verified"
        assert "built from a pattern observed at this domain" in result["reasons"][0]

    def test_learned_pattern_with_gravatar_safe(self):
        """Learned pattern + Gravatar + healthy = safe."""
        signals = {
            "mx_exists": True,
            "learned_pattern_match": True,
            "gravatar": True,
            "mx_resolvers_ok": 2,
            "mx_agreement": True,
            "spf_present": True,
            "dmarc_present": True,
            "catch_all": False,
        }
        result = assess(signals)
        assert result["tier"] == "safe"

    def test_catch_all_risky(self):
        """Catch-all domains should be risky, capped at 50%."""
        signals = {
            "mx_exists": True,
            "catch_all": True,
            "common_pattern": True,
            "gravatar": True,
        }
        result = assess(signals)
        assert result["tier"] == "risky"
        assert result["confidence"] == "catch_all_guess"
        assert result["confidence_pct"] <= 50
        assert "catch-all domain" in " ".join(result["reasons"])

    def test_smtp_reachable_risky(self):
        """Server reachable but didn't confirm = risky."""
        signals = {
            "mx_exists": True,
            "smtp_reachable": True,
            "catch_all": False,
        }
        result = assess(signals)
        assert result["tier"] == "risky"
        assert result["confidence"] == "pattern_guess"

    def test_port25_blocked_risky(self):
        """Port 25 blocked = risky with pattern guess."""
        signals = {
            "mx_exists": True,
            "port25_blocked": True,
            "common_pattern": True,
            "mx_resolvers_ok": 2,
            "mx_agreement": True,
            "spf_present": True,
            "dmarc_present": True,
        }
        result = assess(signals)
        assert result["tier"] == "risky"
        assert result["confidence"] == "pattern_guess"

    def test_no_mx_bad(self):
        """No MX record = bad."""
        signals = {
            "mx_exists": False,
        }
        result = assess(signals)
        assert result["tier"] == "bad"
        assert result["confidence"] == "none"
        assert result["score"] == 0

    def test_disposable_bad(self):
        """Disposable domain = bad."""
        signals = {
            "mx_exists": True,
            "disposable": True,
        }
        result = assess(signals)
        assert result["tier"] == "bad"
        assert result["score"] == 0

    def test_free_provider_bad_without_gravatar(self):
        """Free provider without Gravatar = bad."""
        signals = {
            "mx_exists": True,
            "free_provider": True,
        }
        result = assess(signals)
        assert result["tier"] == "bad"

    def test_free_provider_safe_with_gravatar(self):
        """Free provider with Gravatar = safe."""
        signals = {
            "mx_exists": True,
            "free_provider": True,
            "gravatar": True,
        }
        result = assess(signals)
        assert result["tier"] == "safe"

    def test_dns_unknown_risky(self):
        """DNS lookup failed (mx_unknown) = risky, not bad."""
        signals = {
            "mx_unknown": True,
            "mx_exists": False,
        }
        result = assess(signals)
        assert result["tier"] == "risky"
        assert "couldn't check the mail server" in " ".join(result["reasons"])

    def test_role_account_penalty(self):
        """Role account should reduce score and tier."""
        signals = {
            "mx_exists": True,
            "observed_pattern": True,
            "catch_all": False,
            "role_account": True,
        }
        result = assess(signals)
        # Role account demotes safe to risky
        assert result["tier"] == "risky"
        assert "role/shared mailbox" in " ".join(result["reasons"])

    def test_common_pattern_on_pro_host_healthy(self):
        """Common pattern on professional host with healthy DNS = higher pct."""
        signals = {
            "mx_exists": True,
            "port25_blocked": True,
            "common_pattern": True,
            "mx_provider": "google",
            "mx_resolvers_ok": 2,
            "mx_agreement": True,
            "spf_present": True,
            "dmarc_present": True,
        }
        result = assess(signals)
        assert result["tier"] == "risky"
        assert result["confidence_pct"] >= 60
        assert "professionally-hosted" in " ".join(result["reasons"])


class TestScoreSignalsV2:
    """Test the v2 back-compat scorer."""

    def test_no_mx_zero(self):
        assert score_signals({"mx_exists": False}) == {"confidence": "none", "score": 0}

    def test_disposable_zero(self):
        assert score_signals({"mx_exists": True, "disposable": True}) == {"confidence": "none", "score": 0}

    def test_smtp_verified_high(self):
        result = score_signals({
            "mx_exists": True,
            "smtp_verified": True,
            "mx_resolvers_ok": 2,
            "mx_agreement": True,
            "common_pattern": True,
        })
        assert result["confidence"] == "verified"
        assert result["score"] >= 85

    def test_catch_all_medium(self):
        result = score_signals({
            "mx_exists": True,
            "catch_all": True,
            "mx_resolvers_ok": 2,
            "mx_agreement": True,
            "common_pattern": True,
        })
        assert result["confidence"] == "catch_all_guess"
        # Score: 45 + 8 (mx) + 7 (agreement) + 5 (pattern) = 65
        assert 60 <= result["score"] <= 70

    def test_role_penalty(self):
        result_with_role = score_signals({
            "mx_exists": True,
            "smtp_verified": True,
            "role_account": True,
        })
        result_without_role = score_signals({
            "mx_exists": True,
            "smtp_verified": True,
            "role_account": False,
        })
        assert result_with_role["score"] < result_without_role["score"]