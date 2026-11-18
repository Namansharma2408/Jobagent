"""Public Website Email Extraction Provider — extracts emails from company websites."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from asgiref.sync import sync_to_async

from apps.email_discovery.core.candidates import normalize_email
from apps.email_discovery.models import EmailCandidate
from apps.email_discovery.providers.base import DiscoveryResult, EmailDiscoveryProvider
from apps.leadgen.sources.web_toolkit import (
    CONVENTIONAL_TEAM_PATHS,
    DEFAULT_MAX_PAGES,
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    DomainThrottle,
    HttpFetcher,
    RobotsGuard,
    registrable_domain,
    domain_of,
)

if TYPE_CHECKING:
    from apps.leadgen.models import Contact, Company


# Email regex for extraction
_EMAIL_RE = re.compile(
    r"\b[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+\b"
)

# Common email page paths
EMAIL_PAGE_PATHS = (
    "/contact",
    "/contact-us",
    "/about",
    "/about-us",
    "/team",
    "/our-team",
    "/leadership",
    "/people",
    "/staff",
    "/directory",
)


class PublicWebsiteProvider(EmailDiscoveryProvider):
    """Extract email addresses from company's public website."""

    name = "public_website"
    priority = 20  # After database, before company resolver

    def __init__(self, config=None):
        super().__init__()
        self.config = config
        self.user_agent = DEFAULT_USER_AGENT
        self.timeout = DEFAULT_TIMEOUT
        self.max_pages = DEFAULT_MAX_PAGES
        self.min_interval = 2.0  # Respectful rate limit for company sites
        self.throttle = DomainThrottle(min_interval=self.min_interval)
        self.robots = RobotsGuard(user_agent=self.user_agent, timeout=self.timeout)
        self.fetcher = HttpFetcher(
            user_agent=self.user_agent,
            timeout=self.timeout,
            throttle=self.throttle,
            robots=self.robots,
        )
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": self.user_agent})

    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """Extract emails from company website pages."""
        candidates = []
        evidence = []

        if not company:
            return DiscoveryResult(candidates=[], evidence=evidence)

        website = company.website
        if not website:
            evidence.append({
                "source": "public_website",
                "method": "no_website",
                "reason": "Company has no website recorded",
            })
            return DiscoveryResult(candidates=[], evidence=evidence)

        # Get candidate pages to crawl
        pages = self._get_candidate_pages(website, company.name)
        if not pages:
            evidence.append({
                "source": "public_website",
                "method": "no_pages",
                "reason": "No candidate pages found to crawl",
            })
            return DiscoveryResult(candidates=[], evidence=evidence)

        found_emails = set()
        for page_url in pages[:self.max_pages]:
            try:
                page_emails = self._extract_emails_from_page(page_url, company, contact)
                for email_data in page_emails:
                    normalized = email_data["email"]
                    if normalized not in found_emails:
                        found_emails.add(normalized)
                        cand, created = await self._get_or_create_candidate(
                            contact, normalized, email_data
                        )
                        candidates.append(cand)
                        evidence.append({
                            "source": "public_website",
                            "method": "page_extraction",
                            "email": normalized,
                            "source_url": page_url,
                            "context": email_data.get("context", ""),
                            "selector": email_data.get("selector", ""),
                        })
            except Exception as e:
                evidence.append({
                    "source": "public_website",
                    "method": "error",
                    "url": page_url,
                    "error": str(e),
                })

        if not candidates:
            evidence.append({
                "source": "public_website",
                "method": "no_emails_found",
                "pages_crawled": len(pages),
            })

        return DiscoveryResult(candidates=candidates, evidence=evidence)

    def _get_candidate_pages(self, website: str, company_name: str) -> list[str]:
        """Get list of pages to crawl for emails."""
        root = website if "://" in website else "https://website"
        if not root.endswith("/"):
            root += "/"

        pages = set()

        # Add conventional email/contact pages
        for path in EMAIL_PAGE_PATHS:
            pages.add(urljoin(root, path))

        # Try to find team/contact links from homepage
        try:
            outcome = self.fetcher.get(root)
            if outcome and outcome.ok:
                soup = BeautifulSoup(outcome.text, "html.parser")
                base_domain = registrable_domain(domain_of(root))
                for anchor in soup.find_all("a", href=True):
                    href = anchor.get("href", "").strip()
                    if not href:
                        continue
                    absolute = urljoin(outcome.final_url or root, href)
                    if registrable_domain(domain_of(absolute)) != base_domain:
                        continue
                    text = anchor.get_text(" ", strip=True).lower()
                    if any(kw in text for kw in ("contact", "team", "about", "staff", "directory", "people")):
                        pages.add(absolute)
        except Exception:
            pass

        # Add conventional team paths (they often have emails)
        for path in CONVENTIONAL_TEAM_PATHS:
            pages.add(urljoin(root, path))

        return list(pages)[:self.max_pages]

    def _extract_emails_from_page(
        self,
        url: str,
        company: "Company",
        contact: "Contact",
    ) -> list[dict]:
        """Extract email addresses from a page."""
        emails = []

        try:
            outcome = self.fetcher.get(url)
            if not outcome or not outcome.ok:
                return emails

            soup = BeautifulSoup(outcome.text, "html.parser")

            # 1. Extract from mailto: links
            for anchor in soup.find_all("a", href=True):
                href = anchor.get("href", "")
                if href.startswith("mailto:"):
                    email = href[7:].split("?")[0].strip()
                    normalized = normalize_email(email)
                    if normalized and "@" in normalized:
                        emails.append({
                            "email": normalized,
                            "context": anchor.get_text(" ", strip=True)[:200],
                            "selector": "mailto_link",
                            "source_url": url,
                        })

            # 2. Extract from visible text
            text = soup.get_text(" ", strip=True)
            for match in _EMAIL_RE.finditer(text):
                email = match.group(0)
                normalized = normalize_email(email)
                if normalized and "@" in normalized:
                    # Verify it's from the company domain
                    _, _, domain = normalized.partition("@")
                    company_domain = domain_of(company.website) if company.website else ""
                    if company_domain and domain.lower() == company_domain.lower():
                        emails.append({
                            "email": normalized,
                            "context": text[max(0, match.start()-50):match.end()+50],
                            "selector": "text_extraction",
                            "source_url": url,
                        })

            # 3. Check JSON-LD structured data
            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    import json
                    data = json.loads(script.string or "{}")
                    if isinstance(data, dict):
                        self._extract_emails_from_jsonld(data, emails, url)
                except Exception:
                    pass

        except Exception:
            pass

        return emails

    def _extract_emails_from_jsonld(self, data: dict, emails: list, url: str) -> None:
        """Recursively extract emails from JSON-LD."""
        if isinstance(data, dict):
            for key, value in data.items():
                if key in ("email", "contactPoint") and isinstance(value, str):
                    normalized = normalize_email(value)
                    if normalized and "@" in normalized:
                        emails.append({
                            "email": normalized,
                            "context": f"JSON-LD {key}",
                            "selector": "jsonld",
                            "source_url": url,
                        })
                elif isinstance(value, (dict, list)):
                    self._extract_emails_from_jsonld(value, emails, url)
        elif isinstance(data, list):
            for item in data:
                self._extract_emails_from_jsonld(item, emails, url)

    async def _get_or_create_candidate(
        self,
        contact: "Contact",
        email: str,
        email_data: dict,
    ) -> tuple[EmailCandidate, bool]:
        """Get or create an email candidate (sync ORM wrapped)."""
        normalized = normalize_email(email)

        def _get_or_create():
            cand, created = EmailCandidate.objects.get_or_create(
                contact=contact,
                normalized_email=normalized,
                defaults={
                    "email": email,
                    "discovery_method": "public_website",
                    "discovery_confidence": 0.9,
                    "identity_confidence": 0.8,
                    "verification_confidence": 0.6,
                    "source_url": email_data.get("source_url"),
                    "evidence_json": {
                        "context": email_data.get("context", ""),
                        "selector": email_data.get("selector", ""),
                        "source": "public_website",
                    },
                },
            )
            return cand, created

        cand, created = await sync_to_async(_get_or_create)()

        if not created:
            # Update with higher confidence if this discovery is better
            def _update():
                if 0.9 > cand.discovery_confidence:
                    cand.discovery_confidence = 0.9
                    cand.identity_confidence = max(cand.identity_confidence, 0.8)
                    cand.verification_confidence = max(cand.verification_confidence, 0.6)
                    cand.evidence_json = {**cand.evidence_json, **email_data.get("evidence", {})}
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

    async def close(self):
        """Close connections."""
        if hasattr(self.fetcher, 'close'):
            self.fetcher.close()
