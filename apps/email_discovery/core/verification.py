"""
Email Verification Engine — orchestrates the multi-stage verification pipeline.

Stages:
1. Syntax validation
2. DNS/MX checks (with multi-resolver agreement)
3. Gravatar existence check
4. Optional SMTP verification (via MCP or local)

Ported from OpenLeads `openleads/emails/resolve.py` and OpenEnrich verification logic.
"""

from __future__ import annotations

import hashlib
import re
import socket
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

import requests

from apps.email_discovery.core.candidates import (
    candidate_emails,
    is_common_pattern,
    is_disposable,
    is_free_provider,
    is_role_account,
)
from apps.email_discovery.core.domain_memory import DomainMemory
from apps.email_discovery.core.netcheck import port25_open
from apps.email_discovery.core.patterns import matches_learned
from apps.email_discovery.core.scoring import assess
from apps.email_discovery.models import EmailCandidate

if TYPE_CHECKING:
    from apps.email_discovery.config import EmailDiscoveryConfig
    from apps.leadgen.models import Company, Contact
    from apps.email_discovery.models import EmailCandidate, EmailVerificationResult


# DNS-over-HTTPS resolvers for multi-resolver agreement
_DOH_RESOLVERS = [
    "https://cloudflare-dns.com/dns-query",
    "https://dns.google/resolve",
]

_SMTP_TIMEOUT = 15
_SMTP_MIN_SECONDS = 3.0


@dataclass
class VerificationSignals:
    """Aggregated signals for scoring."""
    # Syntax
    syntax_valid: bool = False
    # DNS/MX
    mx_exists: bool = False
    mx_hosts: list[str] = None
    mx_resolvers_ok: int = 0
    mx_agreement: bool = False
    mx_provider: str | None = None
    spf_present: bool = False
    dmarc_present: bool = False
    # Classification
    disposable: bool = False
    free_provider: bool = False
    role_account: bool = False
    no_candidates: bool = False
    # Ground truth
    groundtruth_exact: bool = False
    # Gravatar
    gravatar: bool = False
    # Pattern signals
    common_pattern: bool = False
    learned_pattern_match: bool = False
    observed_pattern: bool = False
    # SMTP
    smtp_verified: bool = False
    smtp_reachable: bool = False
    catch_all: bool = False
    port25_blocked: bool = False
    # Metadata
    mx_unknown: bool = False

    def __post_init__(self):
        if self.mx_hosts is None:
            self.mx_hosts = []

    def to_dict(self) -> dict:
        return {
            "syntax_valid": self.syntax_valid,
            "mx_exists": self.mx_exists,
            "mx_hosts": self.mx_hosts,
            "mx_resolvers_ok": self.mx_resolvers_ok,
            "mx_agreement": self.mx_agreement,
            "mx_provider": self.mx_provider,
            "spf_present": self.spf_present,
            "dmarc_present": self.dmarc_present,
            "disposable": self.disposable,
            "free_provider": self.free_provider,
            "role_account": self.role_account,
            "no_candidates": self.no_candidates,
            "groundtruth_exact": self.groundtruth_exact,
            "gravatar": self.gravatar,
            "common_pattern": self.common_pattern,
            "learned_pattern_match": self.learned_pattern_match,
            "observed_pattern": self.observed_pattern,
            "smtp_verified": self.smtp_verified,
            "smtp_reachable": self.smtp_reachable,
            "catch_all": self.catch_all,
            "port25_blocked": self.port25_blocked,
            "mx_unknown": self.mx_unknown,
        }


class VerificationEngine:
    """Orchestrates the email verification pipeline."""

    def __init__(
        self,
        domain_memory: DomainMemory | None = None,
        config: "EmailDiscoveryConfig" | None = None,
        mcp_client=None,
    ):
        self.domain_memory = domain_memory or DomainMemory()
        self.config = config
        self.mcp_client = mcp_client
        self._gravatar_cache: dict[str, bool] = {}

    def verify_candidate(
        self,
        candidate: "EmailCandidate",
        contact: "Contact",
        company: "Company",
        deep: bool = False,
    ) -> "EmailVerificationResult":
        """Run full verification pipeline for a candidate."""
        signals = self._collect_signals(candidate, contact, company, deep)
        assessment = assess(signals.to_dict())

        # Update candidate with assessment
        candidate.verification_status = assessment["confidence"]
        candidate.verification_confidence = assessment["confidence_pct"] / 100.0
        candidate.evidence_json = {
            "reasons": assessment["reasons"],
            "tier": assessment["tier"],
            "signals": signals.to_dict(),
        }
        from django.utils import timezone
        candidate.last_checked_at = timezone.now()
        candidate.save(update_fields=[
            "verification_status", "verification_confidence",
            "evidence_json", "last_checked_at"
        ])

        # Persist verification result
        result = self._save_verification_result(candidate, signals, assessment)
        return result

    def _collect_signals(
        self,
        candidate: "EmailCandidate",
        contact: "Contact",
        company: "Company",
        deep: bool,
    ) -> VerificationSignals:
        """Collect all verification signals."""
        signals = VerificationSignals()

        email = candidate.normalized_email
        local, _, domain = email.partition("@")

        # --- Stage 1: Syntax ---
        signals.syntax_valid = self._check_syntax(email)

        # --- Classification signals ---
        signals.disposable = is_disposable(domain)
        signals.free_provider = is_free_provider(domain)
        signals.role_account = is_role_account(email)
        signals.common_pattern = is_common_pattern(email, contact.full_name)

        # --- Stage 2: DNS/MX ---
        mx_info = self._lookup_mx(domain)
        signals.mx_exists = bool(mx_info.get("hosts")) and not mx_info.get("no_mx")
        signals.mx_hosts = mx_info.get("hosts", [])
        signals.mx_resolvers_ok = mx_info.get("resolvers_ok", 0)
        signals.mx_agreement = mx_info.get("agreement", False)
        signals.mx_provider = mx_info.get("provider")
        signals.mx_unknown = mx_info.get("unknown", False)

        if signals.mx_exists:
            # DNS health (SPF, DMARC)
            health = self._check_dns_health(domain)
            signals.spf_present = health.get("spf", False)
            signals.dmarc_present = health.get("dmarc", False)

        # If no MX and unknown, treat as "couldn't check"
        if not signals.mx_exists and signals.mx_unknown:
            signals.mx_unknown = True

        # --- Ground truth check ---
        # Check if we have a verified email for this contact
        if self._has_ground_truth(candidate, contact, company):
            signals.groundtruth_exact = True
            signals.mx_exists = True  # Ground truth implies domain accepts mail

        # --- Stage 3: Gravatar ---
        if self.config and self.config.verification.gravatar:
            signals.gravatar = self._check_gravatar(email)

        # --- Pattern signals ---
        signals.learned_pattern_match = self._check_learned_pattern(company, candidate, contact)
        signals.observed_pattern = signals.learned_pattern_match  # In our system, learned = observed

        # --- Stage 4: SMTP (optional) ---
        if self.config and self.config.verification.smtp and signals.mx_exists and not signals.disposable:
            smtp_result = self._verify_smtp(candidate, signals.mx_hosts, domain, contact.full_name)
            signals.smtp_verified = smtp_result.get("verified", False)
            signals.catch_all = smtp_result.get("catch_all", False)
            signals.smtp_reachable = smtp_result.get("reachable", False)
            if signals.smtp_verified:
                # Learn pattern from SMTP-verified email
                self._learn_pattern_from_verified(company, contact, candidate)
        else:
            # Check port 25
            if not port25_open():
                signals.port25_blocked = True

        # Check if we have any candidates at all
        if not candidate_emails(contact.full_name, domain):
            signals.no_candidates = True

        return signals

    def _check_syntax(self, email: str) -> bool:
        """Validate email syntax (RFC 5322 compliant-ish)."""
        if not email or "@" not in email:
            return False
        # Basic RFC 5322 regex
        pattern = r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$"
        return bool(re.match(pattern, email))

    def _lookup_mx(self, domain: str) -> dict:
        """Look up MX records with multi-resolver agreement."""
        # Check cache first
        fact = self.domain_memory.get(domain)
        if fact.is_fresh() and fact.mx_hosts:
            return fact.to_signals()

        # Query multiple DoH resolvers
        results = []
        for resolver in _DOH_RESOLVERS:
            try:
                resp = requests.get(
                    resolver,
                    params={"name": domain, "type": "MX"},
                    headers={"Accept": "application/dns-json"},
                    timeout=5,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    answers = data.get("Answer", [])
                    mx_hosts = []
                    for ans in answers:
                        if ans.get("type") == 15:  # MX record
                            mx_hosts.append(ans.get("data", "").split()[-1].rstrip("."))
                    results.append(sorted(set(mx_hosts)))
            except Exception:
                pass

        # Determine agreement
        agreement = False
        resolvers_ok = len(results)
        if len(results) >= 2:
            agreement = results[0] == results[1]

        # Classify provider
        provider = None
        if results:
            mx_hosts = results[0]
            provider = self._classify_provider(mx_hosts)

        # Update cache
        fact = self.domain_memory.get(domain)
        fact.mx_hosts = results[0] if results else []
        fact.no_mx = len(results) > 0 and not results[0]
        fact.mx_provider = provider
        fact.resolvers_ok = resolvers_ok
        fact.agreement = agreement
        fact.last_checked = time.time()

        return {
            "hosts": fact.mx_hosts,
            "no_mx": fact.no_mx,
            "resolvers_ok": resolvers_ok,
            "agreement": agreement,
            "provider": provider,
            "unknown": resolvers_ok == 0,
        }

    def _classify_provider(self, mx_hosts: list[str]) -> str | None:
        """Classify the mail provider from MX hosts."""
        for host in mx_hosts:
            host = host.lower()
            if "google" in host or "aspmx" in host:
                return "google"
            if "outlook" in host or "protection.outlook" in host:
                return "microsoft"
            if "zoho" in host:
                return "zoho"
            if "proton" in host:
                return "proton"
            if "proofpoint" in host or "pphosted" in host:
                return "proofpoint"
            if "mimecast" in host:
                return "mimecast"
        return None

    def _check_dns_health(self, domain: str) -> dict:
        """Check SPF and DMARC records."""
        spf_present = False
        dmarc_present = False

        for resolver in _DOH_RESOLVERS:
            try:
                # SPF (TXT record at domain)
                resp = requests.get(
                    resolver,
                    params={"name": domain, "type": "TXT"},
                    headers={"Accept": "application/dns-json"},
                    timeout=5,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    for ans in data.get("Answer", []):
                        if ans.get("type") == 16:  # TXT
                            txt = ans.get("data", "")
                            if "v=spf1" in txt:
                                spf_present = True
                            if "v=dmarc1" in txt:
                                dmarc_present = True
            except Exception:
                pass

        return {"spf": spf_present, "dmarc": dmarc_present}

    def _check_gravatar(self, email: str) -> bool:
        """Check if email has a Gravatar profile."""
        email_key = email.lower()
        if email_key in self._gravatar_cache:
            return self._gravatar_cache[email_key]

        # Compute MD5 of lowercase email
        email_hash = hashlib.md5(email_key.encode()).hexdigest()
        url = f"https://gravatar.com/avatar/{email_hash}?d=404"

        try:
            # Use HEAD request to avoid downloading image
            resp = requests.head(url, timeout=5, allow_redirects=True)
            exists = resp.status_code == 200
        except Exception:
            exists = False

        self._gravatar_cache[email_key] = exists
        return exists

    def _has_ground_truth(
        self,
        candidate: "EmailCandidate",
        contact: "Contact",
        company: "Company",
    ) -> bool:
        """Check if we have a ground-truth verified email for this contact."""
        # Check if this candidate was already SMTP-verified
        verification_result = getattr(candidate, "verification_result", None)
        if verification_result and getattr(verification_result, "smtp_verified", False):
            return True
        # Check if any other candidate for this contact is verified
        return EmailCandidate.objects.filter(
            contact=contact,
            verification_status__in=["verified", "publicly_confirmed"],
        ).exclude(candidate_id=candidate.candidate_id).exists()

    def _check_learned_pattern(
        self,
        company: "Company",
        candidate: "EmailCandidate",
        contact: "Contact",
    ) -> bool:
        """Check if candidate matches a learned pattern for the company."""
        return matches_learned(company, candidate.normalized_email, contact.full_name)

    def _verify_smtp(
        self,
        candidate: "EmailCandidate",
        mx_hosts: list[str],
        domain: str,
        full_name: str,
    ) -> dict:
        """Verify email via SMTP (via MCP client or local)."""
        if self.mcp_client:
            return self._verify_smtp_via_mcp(candidate, mx_hosts, domain, full_name)
        return self._verify_smtp_local(candidate, mx_hosts, domain, full_name)

    def _verify_smtp_via_mcp(
        self,
        candidate: "EmailCandidate",
        mx_hosts: list[str],
        domain: str,
        full_name: str,
    ) -> dict:
        """Verify via MCP server (OpenEnrich/OpenLeads)."""
        # TODO: Implement MCP call
        return {"verified": False, "catch_all": False, "reachable": False}

    def _verify_smtp_local(
        self,
        candidate: "EmailCandidate",
        mx_hosts: list[str],
        domain: str,
        full_name: str,
    ) -> dict:
        """Local SMTP verification (requires port 25)."""
        if not port25_open():
            return {"verified": False, "catch_all": False, "reachable": False}

        ordered = candidate_emails(full_name, domain)
        best = ordered[0] if ordered else candidate.normalized_email

        for host in mx_hosts[:2]:
            result = self._probe_smtp_host(host, domain, [best])
            if result.get("reachable"):
                return result

        return {"verified": False, "catch_all": False, "reachable": False}

    def _probe_smtp_host(
        self,
        host: str,
        domain: str,
        candidates: list[str],
    ) -> dict:
        """Probe a single MX host with RCPT TO."""
        import smtplib

        try:
            with smtplib.SMTP(host, 25, timeout=_SMTP_TIMEOUT) as smtp:
                smtp.ehlo_or_helo_if_needed()
                # Catch-all probe
                probe_addr = f"oe-probe-{int(time.time())}@{domain}"
                try:
                    smtp.mail("verify@openenrich.dev")
                    code, _ = smtp.rcpt(probe_addr)
                    if code == 250:
                        return {"verified": False, "catch_all": True, "reachable": True}
                except smtplib.SMTPRecipientsRefused:
                    pass  # Expected for probe

                # Test each candidate
                for email in candidates[:3]:  # Max 3 probes
                    try:
                        smtp.mail("verify@openenrich.dev")
                        code, _ = smtp.rcpt(email)
                        if code == 250:
                            return {"verified": True, "email": email, "catch_all": False, "reachable": True}
                    except smtplib.SMTPRecipientsRefused:
                        continue
                    except smtplib.SMTPServerDisconnected:
                        break

                return {"verified": False, "catch_all": False, "reachable": True}

        except (socket.timeout, ConnectionRefusedError, OSError, smtplib.SMTPException):
            return {"verified": False, "catch_all": False, "reachable": False}

    def _learn_pattern_from_verified(
        self,
        company: "Company",
        contact: "Contact",
        candidate: "EmailCandidate",
    ) -> None:
        """Learn pattern from SMTP-verified email."""
        from apps.email_discovery.core.patterns import learn_from_email
        learn_from_email(company, candidate.normalized_email.split("@")[1], candidate.normalized_email, contact.full_name)

    def _save_verification_result(
        self,
        candidate: "EmailCandidate",
        signals: VerificationSignals,
        assessment: dict,
    ) -> "EmailVerificationResult":
        """Persist verification result to database."""
        from apps.email_discovery.models import EmailVerificationResult

        result, _ = EmailVerificationResult.objects.update_or_create(
            candidate=candidate,
            defaults={
                "syntax_valid": signals.syntax_valid,
                "mx_exists": signals.mx_exists,
                "mx_hosts": signals.mx_hosts,
                "dns_health": {
                    "resolvers_ok": signals.mx_resolvers_ok,
                    "agreement": signals.mx_agreement,
                    "spf": signals.spf_present,
                    "dmarc": signals.dmarc_present,
                    "provider": signals.mx_provider,
                },
                "gravatar_exists": signals.gravatar,
                "smtp_verified": signals.smtp_verified,
                "catch_all": signals.catch_all,
                "port25_blocked": signals.port25_blocked,
                "disposable": signals.disposable,
                "free_provider": signals.free_provider,
                "role_account": signals.role_account,
                "verification_method": "local" if not self.mcp_client else "mcp",
            },
        )
        return result
