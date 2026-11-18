# Email Discovery Provider Guide

## Overview

The email discovery system uses a **provider-based architecture** where each discovery method is an independent, pluggable component implementing the `EmailDiscoveryProvider` interface. Providers run in priority order and failure of one doesn't stop others.

## Provider Interface

All providers must implement `apps/email_discovery/providers/base.py`:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.leadgen.models import Contact, Company

@dataclass
class DiscoveryResult:
    """Result from a discovery provider."""
    candidates: list["EmailCandidate"]  # Discovered email candidates
    evidence: list[dict]                # Provenance evidence for each candidate

class EmailDiscoveryProvider(ABC):
    """Abstract base class for email discovery providers."""

    name: str  # Unique provider identifier

    @abstractmethod
    async def discover(
        self,
        contact: "Contact",
        company: "Company",
    ) -> DiscoveryResult:
        """Return discovered email candidates for a contact."""
        pass

    async def health_check(self) -> dict:
        """Return provider health status."""
        return {"status": "healthy", "provider": self.name}

    async def close(self):
        """Cleanup resources (connections, sessions, etc.)."""
        pass
```

## Built-in Providers

### 1. Database Lookup Provider (`discovery/database.py`)

**Name**: `database_lookup`

**Purpose**: Search existing JobAgent database for contact's email.

**Sources checked**:
- `Contact.email` field
- `EmailCandidate` table (previous discoveries)
- `EmailVerificationResult` table (verified emails)
- `Company` contacts with matching name/domain

**Algorithm**:
```
1. Direct match: Contact.email exists → return as database_match
2. LinkedIn URL match: Find Contact with same linkedin_profile_url
3. Name + Company match: Find Contact with same full_name + company
4. Normalized name match: ASCII-folded name comparison
5. Return cached EmailVerificationResult if within TTL
```

**Config**: `providers.database_lookup: true`

**Output**: Candidates with `discovery_method: "database_lookup"`, `discovery_confidence: 0.9-1.0`

### 2. Public Website Provider (`discovery/public_web.py`)

**Name**: `public_website`

**Purpose**: Crawl company website to find email addresses on team/about/leadership pages.

**Extends**: JobAgent's existing `web_discovery` adapter (robots.txt compliant)

**Algorithm**:
```
1. Resolve company domain (via Company.domain or CompanyResolver)
2. Crawl priority paths: /team, /about, /leadership, /people, /contact, /careers
3. Extract emails from:
   - mailto: links
   - Visible text (regex)
   - JSON-LD structured data (Person, Organization)
   - Microdata (schema.org)
4. Associate emails with contact via name matching
5. Score by page relevance (team page > contact page)
```

**Config**: `providers.public_website: true`, `crawling.max_pages_per_domain: 20`

**Output**: Candidates with `discovery_method: "public_website"`, `discovery_confidence: 0.6-0.9`, `source_url` set

### 3. Company Resolver Provider (`discovery/company_resolver.py`)

**Name**: `company_resolver`

**Purpose**: Resolve company name → domain using public sources.

**Sources**:
- Wikipedia/Wikidata (via existing `web_discovery` enrichment)
- Company website sitemap crawl
- Existing `Company.domain` field

**Algorithm**:
```
1. If Company.domain exists → return
2. Query Wikidata for company official website (P856)
3. Query Wikipedia infobox for website
4. Crawl company homepage for domain confirmation
5. Cache resolved domain in Company model
```

**Config**: `providers.company_resolver: true`

**Output**: Sets `company.domain` used by other providers; no direct email candidates

### 4. Pattern Inference Provider (`discovery/pattern_inference.py`)

**Name**: `pattern_inference`

**Purpose**: Generate email candidates using learned company patterns or common templates.

**Algorithm**:
```
1. Get CompanyEmailPattern records for contact's company domain
2. If patterns exist:
   - Use learned_candidates() to generate from each pattern
   - Weight by pattern.confidence
3. If no patterns:
   - Fall back to candidate_emails() (common templates)
   - Use first.last, first, first.last@domain
4. Filter: remove role accounts, disposable, free providers
```

**Config**: `providers.pattern_inference: true`

**Output**: Candidates with `discovery_method: "pattern_inference"`, `discovery_confidence: 0.3-0.7`

## Provider Registry

Providers are managed by `apps/email_discovery/providers/registry.py`:

```python
class ProviderRegistry:
    def __init__(self):
        self._providers: dict[str, EmailDiscoveryProvider] = {}

    def register(self, provider: EmailDiscoveryProvider):
        self._providers[provider.name] = provider

    def get_enabled(self, config: EmailDiscoveryConfig) -> list[EmailDiscoveryProvider]:
        """Return enabled providers in priority order."""
        priority = [
            "database_lookup",
            "public_website",
            "company_resolver",
            "pattern_inference",
        ]
        enabled = []
        for name in priority:
            if getattr(config.providers, name, False):
                provider = self._providers.get(name)
                if provider:
                    enabled.append(provider)
        return enabled
```

## Adding a New Provider

### Step 1: Create Provider Class

Create `apps/email_discovery/discovery/my_provider.py`:

```python
"""My Custom Discovery Provider."""

from apps.email_discovery.providers.base import EmailDiscoveryProvider, DiscoveryResult
from apps.email_discovery.models import EmailCandidate
from apps.leadgen.models import Contact, Company


class MyProvider(EmailDiscoveryProvider):
    name = "my_provider"

    async def discover(self, contact: Contact, company: Company) -> DiscoveryResult:
        candidates = []
        evidence = []

        # Your discovery logic here
        # Example: query external API, parse documents, etc.

        for email in discovered_emails:
            candidate = EmailCandidate(
                contact=contact,
                email=email,
                normalized_email=email.lower(),
                discovery_method="my_provider",
                discovery_confidence=0.8,
                source_url=source_url,
                evidence_json={"source": "my_provider", "details": "..."},
            )
            candidates.append(candidate)
            evidence.append({
                "source_type": "my_provider",
                "source_url": source_url,
                "evidence": {"email": email, "confidence": 0.8},
            })

        return DiscoveryResult(candidates=candidates, evidence=evidence)

    async def health_check(self) -> dict:
        # Check API connectivity, rate limits, etc.
        return {"status": "healthy", "provider": self.name}

    async def close(self):
        # Close HTTP sessions, DB connections, etc.
        pass
```

### Step 2: Register Provider

In `apps/email_discovery/providers/registry.py`:

```python
# Add import
from apps.email_discovery.discovery.my_provider import MyProvider

# In ProviderRegistry.__init__():
self.register(MyProvider())
```

### Step 3: Add Configuration

In `config/email_discovery.yaml`:

```yaml
email_discovery:
  providers:
    my_provider: true  # Add your provider flag
```

In `apps/email_discovery/config.py`, add to `ProviderConfig` dataclass:

```python
@dataclass
class ProviderConfig:
    database_lookup: bool = True
    public_website: bool = True
    pattern_inference: bool = True
    company_resolver: bool = True
    mcp_smtp: bool = False
    mcp_harvest: bool = False
    paid_apis: bool = False
    my_provider: bool = False  # Add this line
```

### Step 4: Add to Priority Order

In `ProviderRegistry.get_enabled()`, add to priority list:

```python
priority = [
    "database_lookup",
    "public_website",
    "company_resolver",
    "pattern_inference",
    "my_provider",  # Add here (runs after pattern_inference)
]
```

## Provider Best Practices

### 1. Error Handling

```python
async def discover(self, contact: Contact, company: Company) -> DiscoveryResult:
    try:
        # Your logic
    except Exception as e:
        # Log but don't raise - let other providers continue
        logger.warning(f"{self.name} failed for {contact.contact_id}: {e}")
        return DiscoveryResult(candidates=[], evidence=[])
```

### 2. Rate Limiting

Use JobAgent's pacing infrastructure:

```python
from apps.pacing.controller import get_pacing_controller

pacing = get_pacing_controller()

async def discover(self, contact: Contact, company: Company) -> DiscoveryResult:
    await pacing.wait("my_provider")  # Respects token bucket
    try:
        # Your logic
    finally:
        pacing.record("my_provider", success=True)
```

### 3. Caching

Cache expensive lookups in `DomainMemory` or Django cache:

```python
from django.core.cache import cache

async def discover(self, contact: Contact, company: Company) -> DiscoveryResult:
    cache_key = f"my_provider:{company.domain}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    result = await self._do_discovery(contact, company)
    cache.set(cache_key, result, timeout=3600)
    return result
```

### 4. Evidence Collection

Always return evidence for audit trail:

```python
evidence.append({
    "source_type": "my_provider",
    "source_url": "https://api.example.com/lookup",
    "evidence": {
        "query": {"name": contact.full_name, "domain": company.domain},
        "response": {"email": email, "confidence": 0.9},
        "timestamp": timezone.now().isoformat(),
    }
})
```

### 5. Async Support

All providers are async; use `aiohttp` for HTTP, `asyncpg` for DB:

```python
import aiohttp

async def discover(self, contact: Contact, company: Company) -> DiscoveryResult:
    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params) as resp:
            data = await resp.json()
```

## MCP Providers

For external services (OpenLeads, OpenEnrich), implement `MCPClient`:

```python
# apps/email_discovery/providers/mcp_client.py
class MCPClient:
    """Client for Model Context Protocol servers."""

    async def call(self, method: str, params: dict) -> dict:
        """Call MCP server method."""
        pass

    async def close(self):
        """Close connection."""
        pass
```

Register in `build_mcp_client(config)` and use in `VerificationEngine` for SMTP verification.

## Testing Providers

Create test file `apps/email_discovery/tests/test_my_provider.py`:

```python
import pytest
from apps.email_discovery.discovery.my_provider import MyProvider
from apps.leadgen.models import Contact, Company


@pytest.mark.asyncio
async def test_my_provider_discovers_email(db, contact_factory, company_factory):
    provider = MyProvider()
    contact = contact_factory(full_name="John Doe")
    company = company_factory(domain="example.com")

    result = await provider.discover(contact, company)

    assert len(result.candidates) > 0
    assert result.candidates[0].discovery_method == "my_provider"
    assert result.candidates[0].discovery_confidence > 0
```

Run with: `python -m pytest apps/email_discovery/tests/test_my_provider.py -v`

## Provider Comparison

| Provider | Speed | Accuracy | Coverage | Dependencies |
|----------|-------|----------|----------|--------------|
| database_lookup | Fast | High | Existing contacts only | None |
| public_website | Medium | High | Company has public team page | web_discovery |
| company_resolver | Fast | Medium | Most companies | Wikipedia/Wikidata |
| pattern_inference | Fast | Medium | Companies with patterns | CompanyEmailPattern data |
| mcp_smtp | Slow | Very High | Requires port 25 | MCP server |
| mcp_harvest | Slow | High | Deep sources | MCP server |

## Debugging Providers

Enable debug logging:

```python
import logging
logging.getLogger("apps.email_discovery.discovery").setLevel(logging.DEBUG)
```

Check provider health:

```python
from apps.email_discovery.providers import get_provider_registry
from apps.email_discovery.config import get_email_discovery_config

config = get_email_discovery_config()
registry = get_provider_registry()
providers = registry.get_enabled(config)

for p in providers:
    health = await p.health_check()
    print(f"{p.name}: {health}")
```

## Common Patterns

### Name Matching Heuristic

```python
def match_name_to_email(name: str, email: str) -> float:
    """Return 0-1 confidence that email belongs to name."""
    first, last = name_parts(name)
    local = email.split("@")[0].lower()

    # Exact pattern matches
    if local == f"{first}.{last}":
        return 0.95
    if local == f"{first}{last}":
        return 0.9
    if local == first:
        return 0.7

    # Partial matches
    if first in local and last in local:
        return 0.8
    if first in local:
        return 0.5

    return 0.1
```

### Domain Validation

```python
def is_valid_company_domain(domain: str) -> bool:
    """Filter out personal/free domains."""
    if is_free_provider(domain):
        return False
    if is_disposable(domain):
        return False
    # Check against known personal TLDs
    personal_tlds = {"me", "name", "info", "io", "dev", "app"}
    tld = domain.split(".")[-1]
    return tld not in personal_tlds
```
