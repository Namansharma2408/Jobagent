"""Company Resolver Provider — resolves company name to domain."""

from __future__ import annotations

import requests
from typing import TYPE_CHECKING
from urllib.parse import urlparse

from asgiref.sync import sync_to_async

from apps.email_discovery.core.candidates import domain_of, is_probable_domain
from apps.email_discovery.providers.base import DiscoveryResult, EmailDiscoveryProvider

if TYPE_CHECKING:
    from apps.leadgen.models import Contact, Company


class CompanyResolverProvider(EmailDiscoveryProvider):
    """Resolve company name to email domain using public sources."""

    name = "company_resolver"
    priority = 30  # After database and public website

    # Wikipedia/Wikidata endpoints
    WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/"
    WIKIDATA_URL = "https://www.wikidata.org/wiki/"

    def __init__(self):
        super().__init__()
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "JobAgent-email-discovery/1.0 (+https://github.com/jobagent/email-discovery)"
        })
        self._domain_cache: dict[str, str] = {}

    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """This provider doesn't discover emails directly, but resolves domains.

        It updates the company's domain which other providers use.
        Returns empty candidates but evidence with resolved domain.
        """
        evidence = []

        if not company:
            return DiscoveryResult(candidates=[], evidence=evidence)

        # If company already has a domain, use it
        if company.domain:
            evidence.append({
                "source": "company_resolver",
                "method": "existing_domain",
                "domain": company.domain,
            })
            return DiscoveryResult(candidates=[], evidence=evidence)

        # Try to resolve domain from company name
        domain = await self._resolve_domain(company.name)
        if domain:
            company.domain = domain
            await sync_to_async(company.save)(update_fields=["domain", "updated_at"])
            evidence.append({
                "source": "company_resolver",
                "method": "resolved",
                "domain": domain,
                "company_name": company.name,
            })
        else:
            evidence.append({
                "source": "company_resolver",
                "method": "failed",
                "company_name": company.name,
                "reason": "Could not resolve domain from public sources",
            })

        return DiscoveryResult(candidates=[], evidence=evidence)

    async def _resolve_domain(self, company_name: str) -> str | None:
        """Resolve company name to domain using Wikipedia/Wikidata."""
        if not company_name or not self._is_proper_company_name(company_name):
            return None

        # Check cache
        if company_name in self._domain_cache:
            return self._domain_cache[company_name]

        # Try Wikipedia
        domain = self._resolve_via_wikipedia(company_name)
        if domain:
            self._domain_cache[company_name] = domain
            return domain

        return None

    def _is_proper_company_name(self, name: str) -> bool:
        """Whether a name may be looked up in the public article index."""
        text = (name or "").strip()
        if len(text) < 2 or len(text) > 80:
            return False
        if not any(character.isupper() for character in text):
            return False
        return True

    def _resolve_via_wikipedia(self, company_name: str) -> str | None:
        """Find the company's website through its Wikipedia article."""
        title = company_name.strip().replace(" ", "_")
        url = f"{self.WIKIPEDIA_URL}{title}"

        try:
            resp = self._session.get(url, timeout=10)
            if resp.status_code != 200:
                return None

            # Parse infobox for website
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            box = soup.select_one("table.infobox")
            if not box:
                return None

            for row in box.find_all("tr"):
                header = row.find("th")
                cell = row.find("td")
                if header is None or cell is None:
                    continue
                label = header.get_text(" ", strip=True).lower()
                if label in ("website", "website url"):
                    anchor = cell.find("a", href=True)
                    raw = anchor.get("href") if anchor else cell.get_text(" ", strip=True)
                    if raw:
                        website = self._make_absolute(raw, resp.url)
                        domain = domain_of(website)
                        if domain and is_probable_domain(domain):
                            return domain
        except Exception:
            pass
        return None

    def _make_absolute(self, url: str, base_url: str) -> str:
        """Make a URL absolute."""
        raw = (url or "").strip()
        if not raw:
            return ""
        if raw.startswith("//"):
            return f"https:{raw}"
        if "://" in raw:
            return raw
        if raw.startswith("/") and base_url:
            parsed = urlparse(base_url)
            return f"{parsed.scheme}://{parsed.netloc}{raw}"
        return raw

    async def health_check(self) -> dict:
        return {
            "provider": self.name,
            "status": "healthy",
            "enabled": True,
            "cache_size": len(self._domain_cache),
        }
