# Email Discovery & Enrichment — Implementation Plan

## Overview

This document details the step-by-step implementation of a self-hosted email discovery and enrichment engine inside JobAgent. The system accepts existing JobAgent contacts (recruiters, hiring managers, etc.) and discovers their professional email addresses using only local resources and publicly accessible, lawfully obtained information.

---

## Phase 1: Database Models & Configuration (Days 1-2)

### 1.1 Django Models (`apps/email_discovery/models.py`)

| Model | Purpose | Key Fields |
|-------|---------|------------|
| `EmailCandidate` | One discovered email for a contact | contact (FK), email, normalized_email, discovery_method, discovery_confidence, identity_confidence, verification_confidence, verification_status, source_url, evidence_json, first_discovered_at, last_checked_at |
| `CompanyEmailPattern` | Learned email pattern for a domain | company (FK), domain, pattern, supporting_examples (JSON), confidence, discovered_at, updated_at |
| `EmailVerificationResult` | Verification outcome for a candidate | candidate (FK), syntax_valid, mx_exists, mx_hosts, dns_health, gravatar_exists, smtp_verified, catch_all, port25_blocked, disposable, free_provider, role_account, verified_at |
| `EmailDiscoveryRun` | Batch run tracking | run_id, status, contacts_processed, emails_discovered, emails_verified, errors, started_at, completed_at |
| `DiscoverySourceEvidence` | Provenance for each discovery | candidate (FK), source_type, source_url, evidence, discovered_at |

### 1.2 Configuration (`config/email_discovery.yaml`)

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
    smtp: false
    gravatar: true
    cache_ttl_days: 30

  scoring:
    high_confidence: 0.85
    medium_confidence: 0.60

  storage:
    persist_evidence: true
    deduplicate: true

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

### 1.3 Config Loader (`apps/email_discovery/config.py`)

- Load YAML with environment variable overrides
- Provide `EmailDiscoveryConfig` dataclass
- Default values when file absent

### 1.4 Database Migration

```bash
python manage.py makemigrations email_discovery
python manage.py migrate
```

---

## Phase 2: Core Engine — Pure Logic (Days 2-4)

### 2.1 Candidate Generator (`apps/email_discovery/core/candidates.py`)

Port OpenLeads `permute.py` logic:
- `PATTERN_TEMPLATES` — 10 local-part templates
- `name_parts(full_name)` → (first, last) with Unicode normalization
- `fill(template, first, last)` → rendered local-part or None
- `candidate_emails(full_name, domain)` → prioritized list
- `is_role_account(email)` — check against ROLE_LOCALS
- `is_disposable(domain)` — check against DISPOSABLE_DOMAINS
- `is_free_provider(domain)` — check against FREE_PROVIDERS
- `is_common_pattern(email, full_name)` — first or first.last
- `domain_of(website)` — extract bare domain
- `is_probable_domain(token)` — filter code/file tokens

**Tests**: Unit tests for each function with edge cases (Unicode, hyphens, apostrophes, compound names)

### 2.2 Pattern Learner (`apps/email_discovery/core/patterns.py`)

Port OpenLeads `patterns.py` logic:
- `derive_pattern(local_part, full_name)` → matching template or None
- `learn_from_email(db, email, full_name)` → persist pattern for domain
- `learned_candidates(db, full_name, domain)` → emails from learned patterns
- `matches_learned(db, email, full_name)` → boolean

**Storage**: Uses `CompanyEmailPattern` model (not OpenLeads SQLite)

### 2.3 Consensus Scorer (`apps/email_discovery/core/scoring.py`)

Port OpenLeads `score.py` logic:
- `assess(signals: dict) → dict` with keys:
  - `score` (0-100)
  - `tier`: `safe` / `risky` / `bad`
  - `confidence`: `verified` / `pattern_guess` / `catch_all_guess` / `none`
  - `reasons`: list of human-readable strings
  - `confidence_pct`: calibrated 0-100 deliverability likelihood

**Honesty Rules** (non-negotiable):
- Guess never reaches `safe` without corroboration
- Missing/errored signal never adds confidence
- `observed_pattern` (from real address) → `safe` even without SMTP
- `catch_all` capped at `risky` with pct ≤ 50

### 2.4 Domain Memory (`apps/email_discovery/core/domain_memory.py`)

Port OpenEnrich `domains.ts` logic:
- `DomainMemory` class backed by Django ORM
- `get(domain)` → cached MX hosts, pattern, catch-all flag, verified emails
- `patch(domain, updates)` → update cache
- `learn_from_email(row, email, source)` → update pattern

---

## Phase 3: Verification Engine (Days 4-6)

### 3.1 Verification Engine (`apps/email_discovery/core/verification.py`)

**Stage 1: Syntax Validation**
- RFC 5322 compliant regex
- Normalize to lowercase
- Reject malformed

**Stage 2: DNS/MX Check**
- Use JobAgent's existing DNS infrastructure or `dns.resolver`
- Multi-resolver agreement (Cloudflare + Google DoH)
- MX host classification (Google, Microsoft, Zoho, etc.)
- SPF/DMARC presence check
- Cache results (TTL from config)

**Stage 3: Gravatar Check**
- HTTP HEAD to `https://gravatar.com/avatar/{md5(email)}`
- 200 = exists, 404 = not exists
- Cache results

**Stage 4: SMTP Verification (Optional)**
- Only if `verification.smtp: true` and port 25 open
- Implement via MCP call to OpenEnrich/OpenLeads MCP server
- Or implement locally with `smtplib` (port 25 required)
- Catch-all detection via probe address
- Host locking per MX (serialize probes to same host)

**Signal Aggregation**
- Collect all signals into dict
- Pass to `scoring.assess()`
- Persist `EmailVerificationResult`

### 3.2 Port 25 Detection (`apps/email_discovery/core/netcheck.py`)

- TCP connect to known mail server on port 25
- Cache result per run
- Report `port25_blocked` signal if failed

---

## Phase 4: Discovery Providers (Days 6-9)

### 4.1 Provider Interface (`apps/email_discovery/providers/base.py`)

```python
class EmailDiscoveryProvider:
    name: str

    async def discover(self, contact: Contact, company: Company) -> list[EmailCandidate]:
        """Return discovered email candidates for a contact."""

    async def health_check(self) -> dict:
        """Return provider health status."""

    async def close(self):
        """Cleanup resources."""
```

### 4.2 Database Lookup Provider (`apps/email_discovery/discovery/database.py`)

- Search existing JobAgent DB for contact's email
- Match by: LinkedIn URL, name+company, normalized name
- Check `EmailCandidate` and `EmailVerificationResult` tables
- Return cached results if within TTL

### 4.3 Public Website Provider (`apps/email_discovery/discovery/public_web.py`)

Extend existing `web_discovery` adapter:
- Use company-site channel to crawl team/about/leadership pages
- Extract email addresses from mailto: links and visible text
- Respect robots.txt, rate limits
- Parse structured data (JSON-LD, microdata)
- Return candidates with `discovery_method: "public_website"`

### 4.4 Company Resolver (`apps/email_discovery/discovery/company_resolver.py`)

- Resolve company name → domain
- Use Wikipedia/Wikidata (existing `web_discovery` enrichment)
- Use company's own website (existing `web_discovery` sitemap crawl)
- Cache resolved domains

### 4.5 Pattern Inference Provider (`apps/email_discovery/discovery/pattern_inference.py`)

- For contact's company domain, get learned patterns
- Generate candidates using `learned_candidates()`
- If no patterns learned, fall back to `candidate_emails()` (common patterns)
- Return candidates with `discovery_method: "pattern_inference"`

### 4.6 Provider Registry (`apps/email_discovery/providers/registry.py`)

- Register enabled providers from config
- Execute in priority order: database → public_web → company_resolver → pattern_inference
- Aggregate results, deduplicate
- Failure of one provider doesn't stop others

---

## Phase 5: Batch Processor (Days 9-11)

### 5.1 Batch Processor (`apps/email_discovery/processing/batch.py`)

- Async processing with configurable concurrency
- Per-domain semaphore (max 2 concurrent per domain)
- Reuse `apps.pacing.PacingController` for delays
- Reuse `apps.pacing.RetryPolicy` for retries
- Reuse `apps.pacing.CircuitBreaker` for provider failures
- Checkpointing: save progress every N contacts
- Resume from checkpoint on restart
- Idempotency: skip already-processed contacts in run

### 5.2 Deduplication (`apps/email_discovery/processing/deduplication.py`)

- Dedupe candidates by normalized email per contact
- Keep highest-confidence discovery method
- Merge evidence from multiple sources

### 5.3 Checkpointing (`apps/email_discovery/processing/checkpoint.py`)

- `EmailDiscoveryRun` model tracks run state
- Checkpoint: last processed contact ID, provider states
- On resume: skip completed contacts, continue from checkpoint

---

## Phase 6: JobAgent Integration (Days 11-13)

### 6.1 Automatic Discovery Hook

- In `apps/leadgen/service.py` `import_records()`: after contact upsert, queue for email discovery
- In `main.py` when recruiter contact discovered: submit to discovery queue
- Configurable: `email_discovery.auto_discover: true`

### 6.2 Manual Discovery Commands (`apps/email_discovery/management/commands/`)

```bash
python manage.py email_discover --contact-id <uuid>
python manage.py email_discover --batch-size 100
python manage.py email_discover --all-unresolved
python manage.py email_discover --input contacts.csv
python manage.py email_discover --stats
```

### 6.3 REST API (`apps/email_discovery/api/`)

```
POST   /api/email-discovery/contact/{contact_id}/
POST   /api/email-discovery/batch/
GET    /api/email-discovery/contact/{contact_id}/
GET    /api/email-discovery/runs/
GET    /api/email-discovery/runs/{run_id}/
GET    /api/email-discovery/statistics/
POST   /api/email-discovery/retry/{contact_id}/
```

### 6.4 Dashboard Integration

- Add email discovery stats to Django admin
- Show candidates per contact with verification status
- Link to discovery run details

---

## Phase 7: Statistics & Monitoring (Days 13-14)

### 7.1 Statistics Module (`apps/email_discovery/stats.py`)

Track and report:
- Total contacts processed
- Emails discovered (by method: database, public_web, pattern)
- Verification outcomes (safe, risky, bad, unknown)
- Source success rates
- Average processing time
- Cache hit ratios
- API expenditure (always 0 for free tier)

### 7.2 Observability Integration

- Use `apps.observability.events` for structured logging
- Use `apps.observability.metrics` for counters/gauges
- PII scrubbing for email addresses in logs

---

## Phase 8: Testing (Days 14-16)

### 8.1 Unit Tests (`apps/email_discovery/tests/`)

| Test File | Coverage |
|-----------|----------|
| `test_candidates.py` | Name parsing, candidate generation, Unicode, edge cases |
| `test_patterns.py` | Pattern derivation, learning, matching |
| `test_scoring.py` | All tier combinations, honesty rules |
| `test_domain_memory.py` | Cache operations, MX storage |
| `test_verification.py` | Signal aggregation, SMTP mock |

### 8.2 Integration Tests

| Test File | Coverage |
|-----------|----------|
| `test_batch_processor.py` | Concurrency, checkpointing, resume, failure isolation |
| `test_providers.py` | Each provider, registry, deduplication |
| `test_jobagent_integration.py` | Contact → discovery → verification flow |

### 8.3 Load Tests

```bash
# 100 contacts
python manage.py email_discover --batch-size 100 --limit 100

# 500 contacts
python manage.py email_discover --batch-size 100 --limit 500

# 1000 contacts
python manage.py email_discover --batch-size 100 --limit 1000
```

Measure: time, memory, network requests, cache performance, discovery yield, error rate

### 8.4 Accuracy Benchmark

- Create test fixture: 50 contacts with known public professional emails
- Measure:
  - **Discovery Recall** = Correctly Discovered / Known Available
  - **Precision** = Correct Discovered / All Discovered
  - **Verification Precision** = Correctly Classified Valid / All Classified Valid

---

## Phase 9: Documentation (Days 16-17)

### 9.1 Documentation Files (`docs/email_discovery/`)

| File | Content |
|------|---------|
| `architecture.md` | System architecture, data flow, component diagram |
| `installation.md` | Dependencies, setup, MCP server setup (optional) |
| `configuration.md` | All config options, environment variables |
| `provider_guide.md` | Adding new discovery providers |
| `database_schema.md` | Model diagrams, migration guide |
| `api_reference.md` | REST API endpoints, request/response examples |
| `accuracy_benchmark.md` | Benchmark methodology, results |
| `troubleshooting.md` | Common issues, port 25, rate limits |
| `performance_report.md` | Load test results, scaling guidance |

### 9.2 Update Main README

- Add email discovery section
- Quickstart commands
- Configuration reference

---

## Phase 10: Final Validation (Days 17-18)

### 10.1 Acceptance Checklist

- [ ] Existing JobAgent architecture audited
- [ ] Reference repositories inspected
- [ ] Licensing obligations documented
- [ ] Local discovery works without API keys
- [ ] Public website email extraction works
- [ ] Company email patterns learned and stored
- [ ] Candidate generation works
- [ ] DNS verification works
- [ ] Optional SMTP classification works
- [ ] Confidence scoring works
- [ ] All results persisted
- [ ] Duplicate prevention works
- [ ] Batch processing works
- [ ] Restart recovery works
- [ ] Existing JobAgent contacts integrate correctly
- [ ] Automatic and manual discovery work
- [ ] CLI commands work
- [ ] APIs work
- [ ] Statistics available
- [ ] 100-contact integration test passes
- [ ] 500-contact controlled load test completes
- [ ] No paid API required
- [ ] Existing JobAgent tests remain passing
- [ ] Documentation complete

### 10.2 Final Report

Generate `docs/email_discovery/final_report.md` with:
1. Existing architecture discovered
2. Reference repositories inspected
3. Components reused vs independently implemented
4. Exact files created/modified
5. Database migrations
6. Dependencies added
7. Install/start commands
8. Discovery commands
9. Test results
10. Load test results
11. Measured recall/precision
12. Actual API expenditure (0)
13. Known limitations
14. Remaining work

---

## Dependencies to Add

```txt
# requirements.txt additions
dnslib>=0.9.0          # DNS queries (or use dnspython)
aiodns>=3.0            # Async DNS (optional)
gravatar>=1.0          # Or implement MD5 + HTTP HEAD directly
```

**No new heavy dependencies** — prefer stdlib + existing JobAgent deps (`requests`, `beautifulsoup4`, `django`)

---

## File Creation Summary

### New Files (~35 files)

```
apps/email_discovery/
├── __init__.py
├── apps.py
├── models.py
├── config.py
├── core/
│   ├── __init__.py
│   ├── candidates.py
│   ├── patterns.py
│   ├── scoring.py
│   ├── domain_memory.py
│   ├── verification.py
│   └── netcheck.py
├── discovery/
│   ├── __init__.py
│   ├── database.py
│   ├── public_web.py
│   ├── company_resolver.py
│   └── pattern_inference.py
├── providers/
│   ├── __init__.py
│   ├── base.py
│   ├── mcp_client.py
│   └── registry.py
├── processing/
│   ├── __init__.py
│   ├── batch.py
│   ├── deduplication.py
│   └── checkpoint.py
├── management/
│   └── commands/
│       ├── __init__.py
│       ├── email_discover.py
│       ├── email_verify.py
│       └── email_stats.py
├── api/
│   ├── __init__.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
├── stats.py
└── tests/
    ├── __init__.py
    ├── test_candidates.py
    ├── test_patterns.py
    ├── test_scoring.py
    ├── test_verification.py
    ├── test_batch_processor.py
    ├── test_providers.py
    └── test_integration.py

config/email_discovery.yaml
docs/email_discovery/
├── reference_repository_audit.md
├── implementation_plan.md
├── architecture.md
├── installation.md
├── configuration.md
├── provider_guide.md
├── database_schema.md
├── api_reference.md
├── accuracy_benchmark.md
├── troubleshooting.md
└── performance_report.md
```

### Modified Files

- `requirements.txt` — add `dnslib`, `aiodns`
- `config/automation.yaml` — add email_discovery section (optional)
- `apps/leadgen/service.py` — hook automatic discovery
- `main.py` — hook automatic discovery (optional)
- `jobagent_django/urls.py` — include email_discovery API URLs

---

## Timeline

| Week | Phase | Deliverable |
|------|-------|-------------|
| 1 | 1-2 | Models, config, core engine (candidates, patterns, scoring) |
| 2 | 3-4 | Verification engine, domain memory |
| 3 | 5 | Discovery providers (database, web, company, pattern) |
| 4 | 6 | Batch processor, checkpointing, deduplication |
| 5 | 7-8 | JobAgent integration (CLI, API, auto-discovery) |
| 6 | 9 | Statistics, monitoring, documentation |
| 7 | 10 | Testing (unit, integration, load, accuracy) |
| 8 | 10 | Final validation, report |

**Total: ~8 weeks** (can be parallelized with multiple agents)
