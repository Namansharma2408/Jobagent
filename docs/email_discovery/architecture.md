# Email Discovery Architecture

## Overview

The JobAgent Email Discovery & Enrichment system is a self-contained, production-grade email discovery engine built natively into the JobAgent Django application. It discovers professional email addresses for contacts (recruiters, hiring managers, etc.) using only local resources and publicly accessible, lawfully obtained information — **no paid API dependencies required**.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           JobAgent Email Discovery                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────┐  │
│  │   Contact    │───▶│  Discovery   │───▶│  Candidate   │───▶│ Verifica-│  │
│  │   (Input)    │    │  Providers   │    │  Generator   │    │  tion    │  │
│  └──────────────┘    └──────────────┘    └──────────────┘    └──────────┘  │
│         │                   │                   │                   │       │
│         │                   │                   │                   ▼       │
│         │                   │                   │            ┌──────────┐  │
│         │                   │                   │            │ Scoring  │  │
│         │                   │                   │            │ (Tier)   │  │
│         │                   │                   │            └──────────┘  │
│         │                   │                   │                   │       │
│         ▼                   ▼                   ▼                   ▼       │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                      Persistence Layer (Django ORM)                  │  │
│  │  EmailCandidate │ CompanyEmailPattern │ EmailVerificationResult     │  │
│  │  EmailDiscoveryRun │ DiscoverySourceEvidence                        │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                 │
│  │   Batch      │    │  Pacing &    │    │  Domain      │                 │
│  │  Processor   │    │  Retry       │    │  Memory      │                 │
│  └──────────────┘    └──────────────┘    └──────────────┘                 │
│         │                   │                   │                          │
│         └───────────────────┴───────────────────┘                          │
│                                 │                                           │
│                                 ▼                                           │
│                    ┌────────────────────────┐                              │
│                    │   Management Commands  │                              │
│                    │   REST API Endpoints   │                              │
│                    └────────────────────────┘                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Discovery Providers (`apps/email_discovery/discovery/`)

Four independent discovery methods execute in priority order:

| Provider | Method | Description |
|----------|--------|-------------|
| **Database Lookup** | `database_lookup` | Searches existing JobAgent DB for contact's email (Contact, Company, EmailCandidate tables) |
| **Public Website** | `public_website` | Crawls company team/about/leadership pages via existing `web_discovery` adapter; extracts emails from mailto links and visible text |
| **Company Resolver** | `company_resolver` | Resolves company name → domain using Wikipedia/Wikidata and company website sitemap |
| **Pattern Inference** | `pattern_inference` | Generates candidates using learned company patterns or common templates |

All providers implement the `EmailDiscoveryProvider` interface and run independently — failure of one doesn't stop others.

### 2. Candidate Generator (`apps/email_discovery/core/candidates.py`)

Pure-Python name→email permutation engine (ported from OpenLeads `permute.py`):

- **10 pattern templates**: `{first}.{last}`, `{first}`, `{first}{last}`, `{f}{last}`, `{first}_{last}`, `{f}.{last}`, `{last}`, `{last}.{first}`, `{first}.{f}`, `{last}{f}`
- **Unicode normalization**: `ascii_fold()` handles `Müller→muller`, `Łukasz→lukasz`, etc.
- **Classification filters**: `is_role_account()`, `is_disposable()`, `is_free_provider()`, `is_common_pattern()`
- **Domain utilities**: `domain_of()`, `is_probable_domain()`, `local_tokens()`

### 3. Pattern Learner (`apps/email_discovery/core/patterns.py`)

Learns per-domain email conventions from verified addresses:

- `derive_pattern(local_part, full_name)` → matching template or `None`
- `learn_from_email(company, domain, email, full_name)` → persists `CompanyEmailPattern`
- `learned_candidates(company, full_name, domain)` → emails from learned patterns
- `matches_learned(company, email, full_name)` → boolean match check

Patterns stored in `CompanyEmailPattern` model with confidence scores and supporting examples.

### 4. Consensus Scorer (`apps/email_discovery/core/scoring.py`)

Honest tiered scoring (ported from OpenLeads `score.py`):

**Tiers (drive send decision):**
- `safe` — multiple independent signals agree → send by default
- `risky` — plausible but unconfirmed → keep, don't send unless user opts in
- `bad` — no MX / disposable / can't form address → drop

**Honesty Rules (non-negotiable):**
1. Guess never reaches `safe` without corroboration
2. Missing/errored signal never adds confidence
3. `observed_pattern` (from real address) → `safe` even without SMTP
4. `catch_all` capped at `risky` with `confidence_pct ≤ 50`

**Output:** `{score: 0-100, tier: safe/risky/bad, confidence: verified/pattern_guess/catch_all_guess/none, reasons: [...], confidence_pct: 0-100}`

### 5. Verification Engine (`apps/email_discovery/core/verification.py`)

Four-stage pipeline:

| Stage | Check | Implementation |
|-------|-------|----------------|
| 1 | Syntax | RFC 5322 regex |
| 2 | DNS/MX | Multi-resolver DoH (Cloudflare + Google), SPF/DMARC, provider classification |
| 3 | Gravatar | HTTP HEAD to `gravatar.com/avatar/{md5(email)}` |
| 4 | SMTP (optional) | Port 25 probe via MCP server or local `smtplib`; catch-all detection |

Signals aggregated into `VerificationSignals` dataclass → passed to `scoring.assess()` → persisted as `EmailVerificationResult`.

### 6. Domain Memory (`apps/email_discovery/core/domain_memory.py`)

Per-domain cache (ported from OpenEnrich `domains.ts`):

- MX hosts, provider classification, agreement status
- Learned pattern, catch-all flag
- Verified email examples
- TTL-based expiry (configurable)

### 7. Batch Processor (`apps/email_discovery/processing/batch.py`)

Async, paced, resumable batch processing:

- **Concurrency**: Global semaphore (`max_concurrency`) + per-domain semaphore (max 2)
- **Pacing**: Reuses `apps.pacing.PacingController` for delays
- **Retry**: Reuses `apps.pacing.RetryPolicy` with exponential backoff
- **Circuit Breaker**: Reuses `apps.pacing.CircuitBreaker` for provider failures
- **Checkpointing**: Saves progress every batch to `EmailDiscoveryRun.checkpoint`
- **Resume**: `--run-id` flag continues from last checkpoint
- **Idempotency**: Skips contacts already processed in run

### 8. Deduplication (`apps/email_discovery/processing/deduplication.py`)

- Normalizes emails to lowercase
- Keeps highest `discovery_confidence` per contact+email
- Merges evidence from multiple sources

## Data Flow

```
Contact Input
     │
     ▼
┌─────────────────────────────────────┐
│  Provider Registry (priority order) │
│  1. Database Lookup                 │
│  2. Public Website                  │
│  3. Company Resolver                │
│  4. Pattern Inference               │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│  Candidate Deduplication            │
│  (normalize + highest confidence)   │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│  Verification Engine (per candidate)│
│  1. Syntax → 2. DNS/MX → 3. Gravatar│
│  4. SMTP (optional)                 │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│  Consensus Scorer                   │
│  → tier (safe/risky/bad)            │
│  → confidence_pct (0-100)           │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│  Persistence                        │
│  EmailCandidate + VerificationResult│
│  CompanyEmailPattern (learning)     │
│  DiscoverySourceEvidence            │
└─────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────┐
│  Batch Run Tracking                 │
│  EmailDiscoveryRun (checkpointing)  │
└─────────────────────────────────────┘
```

## AGPL Compliance Architecture

**Critical**: OpenLeads and OpenEnrich are AGPL-3.0 licensed. JobAgent avoids AGPL contamination by:

| Component | Approach |
|-----------|----------|
| Core algorithms (permute, patterns, scoring) | Reimplemented in pure Python inside JobAgent |
| SMTP verification | External MCP server (`mcp_smtp: false` by default) |
| Deep harvesting (GitHub, company site) | External MCP server (`mcp_harvest: false` by default) |
| Paid provider waterfall | Disabled by default (`paid_apis: false`) |

**MCP Boundary**: When `mcp_smtp: true` or `mcp_harvest: true`, JobAgent acts as an MCP client calling separate OpenLeads/OpenEnrich MCP server processes — keeping AGPL at the process/network boundary.

## Integration with JobAgent

### Existing Infrastructure Reused

| JobAgent Module | Reused For |
|-----------------|------------|
| `apps.leadgen.models.Contact/Company` | Input contacts, company domain resolution |
| `apps.pacing` (controller, token_bucket, circuit_breaker) | Rate limiting, retry, failure isolation |
| `apps.leadgen.sources.web_discovery` | Public website crawling (robots.txt compliant) |
| `apps.observability` | Structured logging, metrics |
| Django ORM / PostgreSQL | All persistence |

### Automatic Discovery Hook

In `apps/leadgen/service.py` `import_records()`: after contact upsert, queues for email discovery when `email_discovery.auto_discover: true` (config).

## Configuration

All settings in `config/email_discovery.yaml` with `EMAIL_DISCOVERY_` environment variable overrides:

```yaml
email_discovery:
  enabled: true
  batch:
    size: 100
    max_concurrency: 10
    retry_limit: 3
  crawling:
    max_pages_per_domain: 20
    request_timeout: 15
    respect_robots_txt: true
  verification:
    syntax: true
    dns: true
    smtp: false        # Optional; requires MCP server or VPS
    gravatar: true
    cache_ttl_days: 30
  scoring:
    high_confidence: 0.85
    medium_confidence: 0.60
  providers:
    database_lookup: true
    public_website: true
    pattern_inference: true
    company_resolver: true
    mcp_smtp: false
    mcp_harvest: false
    paid_apis: false
  limits:
    max_contacts_per_run: 500
    max_requests_per_domain: 20
    max_seconds_per_run: 3600
```

## Database Schema

Five tables created via Django migrations:

1. **`email_discovery_candidates`** — Discovered emails with confidence scores, verification status, evidence
2. **`email_discovery_company_patterns`** — Learned per-domain patterns with supporting examples
3. **`email_discovery_verification_results`** — Full verification signal breakdown per candidate
4. **`email_discovery_runs`** — Batch run tracking with checkpointing for resumability
5. **`email_discovery_source_evidence`** — Provenance per discovery source

## Safety & Policy Compliance

| Rule | Implementation |
|------|----------------|
| No CAPTCHA solving / auth evasion | Detection only; operator resolves manually |
| Robots.txt compliance | Enforced by `web_discovery` adapter |
| No credential logging | PII scrubbing in `apps.observability` |
| Port 25 optional | `smtp: false` by default; `port25_blocked` signal reported |
| No paid APIs required | All core features work offline |
| Restart-safe | Checkpointing + idempotent processing |

## Extensibility

### Adding a New Discovery Provider

1. Implement `EmailDiscoveryProvider` interface in `apps/email_discovery/discovery/`
2. Register in `ProviderRegistry.get_enabled()`
3. Add config flag in `config/email_discovery.yaml`

### Adding a New Verification Signal

1. Add field to `VerificationSignals` dataclass
2. Collect signal in `VerificationEngine._collect_signals()`
3. Update `scoring.assess()` logic
4. Persist in `EmailVerificationResult` model

### External MCP Services

Implement `MCPClient` interface in `apps/email_discovery/providers/mcp_client.py` for:
- SMTP verification (OpenEnrich/OpenLeads)
- Deep harvesting (OpenLeads)
- Paid provider waterfall (OpenEnrich)

## Performance Characteristics

| Metric | Typical Value |
|--------|---------------|
| Contacts/second (discovery only) | ~10-20 |
| Contacts/second (with verification) | ~3-8 |
| Memory per 1000 contacts | ~50-100 MB |
| DNS cache hit rate | >80% after warmup |
| Per-domain concurrency limit | 2 |
| Global concurrency limit | 10 (configurable) |

Load test results: see `performance_report.md`.

## Known Limitations

1. **Port 25 blocking**: Residential/cloud IPs often block outbound port 25; SMTP verification requires VPS or MCP server
2. **GitHub rate limits**: Deep commit harvesting limited to 60 req/hr without token
3. **DNS resolver dependency**: Relies on Cloudflare/Google DoH; cached to mitigate
4. **Company site blocking**: Some sites block bots via robots.txt or WAF
5. **Free provider guessing**: Cannot guess Gmail/Outlook handles — only Gravatar confirms
6. **Catch-all domains**: Cannot confirm specific mailbox existence without SMTP