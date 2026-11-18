# Reference Repository Audit — Email Discovery & Enrichment

## Executive Summary

This document audits three reference repositories for building a self-hosted email discovery and enrichment system inside JobAgent:

| Repository | License | Primary Value for JobAgent |
|------------|---------|---------------------------|
| **OpenLeads** | AGPL-3.0 | Email pattern learning, candidate generation, deliverability scoring, local persistence, public-source harvesting |
| **OpenEnrich** | AGPL-3.0 | Email verification engine (SMTP, DNS, catch-all detection), provider waterfall, domain memory, batch processing |
| **LinkedIn Email Finder** | MIT | Input/output format reference, Tomba API integration pattern (not for reuse) |

**Critical Finding**: Both OpenLeads and OpenEnrich are **AGPL-3.0 licensed**. This has significant implications for integration into JobAgent (see Licensing Obligations below).

---

## 1. OpenLeads (`https://github.com/Samyrrrrrr990/openleads`)

### 1.1 Technology Stack
- **Language**: Python 3.8+ (standard library first, minimal deps)
- **Runtime**: CLI, MCP server, local web dashboard
- **Storage**: Local SQLite (`~/.openleads/`)
- **Dependencies**: `requests`, `beautifulsoup4`, `dnslib`, `aiodns` (optional)

### 1.2 License: AGPL-3.0
- **Network-use trigger**: AGPL requires source disclosure when the software is "used over a network"
- **Implication for JobAgent**: Cannot be directly copied/modified and embedded in JobAgent unless:
  - JobAgent is also AGPL-3.0 (it is not — JobAgent has no explicit license in repo root)
  - OpenLeads runs as a **separate service/process** with its own network boundary (MCP server pattern)
  - A commercial license is purchased (`COMMERCIAL-LICENSE.md` exists)

### 1.3 Useful Modules for JobAgent

| Module | Purpose | Reusability |
|--------|---------|-------------|
| `openleads/emails/patterns.py` | Per-domain email pattern learning from ground-truth emails | **High** — pure logic, no network, unit-tested |
| `openleads/emails/permute.py` | Name → candidate email generation with 10 templates | **High** — pure logic, shared template grammar |
| `openleads/emails/score.py` | Consensus scoring: `safe`/`risky`/`bad` tiers with `confidence_pct` | **High** — pure logic, honest gating (guesses never reach `safe`) |
| `openleads/emails/resolve.py` | Orchestration: MX → harvest → Gravatar → SMTP → pattern learning | **Medium** — integrates multiple signals; adapt to JobAgent pacing |
| `openleads/emails/mx.py` | DNS-over-HTTPS MX lookup with multi-resolver agreement | **Medium** — replace with JobAgent's DNS infra |
| `openleads/emails/gravatar.py` | Gravatar existence check (free, no port 25) | **High** — independent signal |
| `openleads/emails/groundtruth.py` | Harvest real emails from company site + GitHub commits | **High** — core public-source discovery |
| `openleads/emails/netcheck.py` | Port 25 reachability test | **High** — simple, reusable |
| `openleads/emails/smtp_verify.py` | SMTP RCPT TO probe with catch-all detection | **Medium** — port 25 dependent; make optional |
| `openleads/db.py` | SQLite persistence: patterns, cache, workspace | **Low** — JobAgent uses Django ORM/PostgreSQL |
| `openleads/sources/` | 8+ public source adapters (OpenStreetMap, YC, GitHub, HN, Wikidata, etc.) | **Medium** — architecture reference only |

### 1.4 External Dependencies
- **No mandatory API keys** — all free sources
- **Port 25** required for SMTP verification (home/cloud IPs often blocked)
- **Optional paid providers**: Prospeo, LeadMagic (waterfall, skipped if no key)

### 1.5 Free Functionality (No API Keys)
- MX/DNS health checks (multi-resolver DoH)
- Gravatar existence
- Company site email harvesting
- GitHub public commit email harvesting (rate-limited)
- Per-domain pattern learning from observed addresses
- Candidate generation from learned patterns
- Disposable/free/role domain classification
- Consensus scoring with honest tiering

### 1.6 Code Suitable for Reuse (with AGPL Compliance)
**Approach**: Run OpenLeads as a **standalone MCP server** (`openleads mcp`) and call it from JobAgent via the MCP protocol. This keeps the AGPL boundary at the process/network level.

**Alternative**: Reimplement the **pure-Python, no-network logic** (patterns, permute, score, groundtruth parsing) in JobAgent under JobAgent's license. These are algorithms, not AGPL-covered "work as a whole" when extracted.

### 1.7 Code to Reimplement
- SQLite persistence layer → use JobAgent's Django ORM
- CLI/dashboard/MCP server → not needed
- Source adapters → JobAgent already has `web_discovery` adapter
- Rate limiting → use JobAgent's `apps.pacing`

### 1.8 Integration Risks
1. **AGPL contamination** if OpenLeads code is copied into JobAgent repo
2. **Port 25 blocking** on residential/cloud IPs breaks SMTP verification
3. **GitHub API rate limits** for commit harvesting
4. **DNS-over-HTTPS dependency** on public resolvers (Cloudflare/Google)

---

## 2. OpenEnrich (`https://github.com/openenrich/openenrich`)

### 2.1 Technology Stack
- **Language**: TypeScript/Node.js
- **Runtime**: CLI, local web app (binds to 127.0.0.1), MCP server
- **Storage**: In-memory `DomainMemory` + optional file cache
- **Dependencies**: Minimal (stdlib + `net` for SMTP)

### 2.2 License: AGPL-3.0
Same AGPL-3.0 obligations as OpenLeads. The web app binds to localhost, but the MCP server exposes it over stdio — still a network service under AGPL interpretation.

### 2.3 Useful Modules for JobAgent

| Module | Purpose | Reusability |
|--------|---------|-------------|
| `src/core/verify.ts` | Email verification: syntax → MX → catch-all probe → SMTP | **High** — clean logic, portable to Python |
| `src/core/mx.ts` | MX lookup with provider classification | **Medium** — JobAgent has DNS infra |
| `src/providers/local.ts` | Local provider: pattern candidates → SMTP probe with host locking | **High** — core verification engine |
| `src/providers/patterns.ts` | Candidate generation from learned patterns | **High** — algorithm reference |
| `src/providers/scrape.ts` | Company site scraping for emails | **Medium** — JobAgent has `web_discovery` |
| `src/providers/api.ts` | Paid provider adapters (Prospeo, LeadMagic) | **Low** — not for free tier |
| `src/core/domains.ts` | `DomainMemory`: per-domain MX, pattern, catch-all cache | **High** — adapt to JobAgent DB |
| `src/core/batch.ts` | Batched, concurrent verification with domain grouping | **High** — architecture pattern |
| `src/core/enrich.ts` | Waterfall: local → paid providers with cost ledger | **Medium** — JobAgent needs no paid tier by default |

### 2.4 External Dependencies
- **Node.js** runtime (not compatible with JobAgent's Python stack)
- **Port 25** for SMTP (same limitation)
- **Optional paid API keys** (Prospeo, LeadMagic)

### 2.5 Free Functionality
- Syntax validation
- MX existence + provider classification
- Catch-all detection via probe
- SMTP verification (when port 25 open)
- Per-domain memory (pattern, MX, catch-all)
- Disposable domain detection
- Role address detection
- Batched concurrent processing with host locking

### 2.6 Code Suitable for Reuse
**Approach**: Run OpenEnrich as a **standalone MCP server** (`npx openenrich-mcp`) and call via MCP.

**Alternative**: Port the **verification engine** (`local.ts`, `verify.ts`, `domains.ts`) to Python inside JobAgent. These are clean algorithms with no AGPL "network service" character when run in-process.

### 2.7 Code to Reimplement
- TypeScript → Python port of verification logic
- In-memory `DomainMemory` → JobAgent Django models
- CLI/web app → not needed
- Paid provider waterfall → not needed by default

### 2.8 Integration Risks
1. **AGPL boundary** — same as OpenLeads
2. **Language mismatch** — TypeScript vs Python
3. **Port 25 dependency** — same limitation

---

## 3. LinkedIn Email Finder (`https://github.com/tomba-io/linkedin-email-finder`)

### 3.1 Technology Stack
- **15 languages** — each a ~120-line standalone script
- **Python version**: `urllib` (stdlib only)
- **No dependencies** beyond Python stdlib

### 3.2 License: MIT
**Permissive** — can be freely copied, modified, embedded.

### 3.3 Purpose
Thin wrapper around **Tomba.io `/linkedin` API endpoint**:
- Input: LinkedIn profile URL
- Output: Verified email (masked), name, company, position, score, status
- Only returns `status == "valid"` emails

### 3.4 Useful for JobAgent
- **Input/output format reference** for LinkedIn profile → email resolution
- **Masking pattern** for safe logging
- **Confidence scoring** (0-100) and verification status semantics

### 3.5 NOT Suitable for Reuse
- **Mandatory Tomba API dependency** (paid, credit-based)
- **No local discovery/verification** — pure API client
- **Single-profile lookup** — no batch, no pattern learning

---

## 4. Licensing Obligations Summary

| Repository | License | Can Copy Into JobAgent? | Safe Integration Pattern |
|------------|---------|------------------------|-------------------------|
| OpenLeads | AGPL-3.0 | **No** (unless JobAgent becomes AGPL) | Run as separate MCP server; reimplement pure algorithms |
| OpenEnrich | AGPL-3.0 | **No** (unless JobAgent becomes AGPL) | Run as separate MCP server; port verification engine to Python |
| LinkedIn Email Finder | MIT | **Yes** | Copy/adapt freely |

### AGPL-3.0 Key Provisions (Section 13)
> "If you modify the Program, your modified version must prominently offer all users interacting with it remotely through a computer network [...] an opportunity to receive the Corresponding Source"

**Interpretation for JobAgent**:
- JobAgent is a **local desktop/CLI tool** with optional web dashboard (Django)
- If JobAgent **embeds OpenLeads/OpenEnrich code** and exposes it via the web dashboard → AGPL triggers
- If JobAgent **shells out to OpenLeads CLI** or **connects to OpenLeads MCP server** → separate process boundary, AGPL stays with OpenLeads

### Recommended Strategy for JobAgent
1. **Do not copy AGPL code** into JobAgent's `apps/` directory
2. **Reimplement pure algorithms** (patterns, permute, scoring, candidate generation) in JobAgent — these are mathematical/logical operations, not "the work as a whole"
3. **Run OpenLeads/OpenEnrich as external MCP servers** for heavy lifting (SMTP, harvesting)
4. **Call via MCP protocol** — JobAgent becomes an MCP client, not a derivative work

---

## 5. Architecture Decision for JobAgent Email Discovery

### 5.1 Core Components to Build In-Process (JobAgent Python)

| Component | Source Inspiration | Implementation |
|-----------|-------------------|----------------|
| **Candidate Generator** | OpenLeads `permute.py` | Pure Python, 10 templates, Unicode normalization |
| **Pattern Learner** | OpenLeads `patterns.py` | Derive pattern from (email, name); store per-domain |
| **Consensus Scorer** | OpenLeads `score.py` | `safe`/`risky`/`bad` tiers with `confidence_pct` |
| **Domain Memory** | OpenEnrich `domains.ts` | Django models: MX, pattern, catch-all, verified emails |
| **Syntax/DNS/Disposable Checks** | Both | Reuse JobAgent DNS infra; local disposable list |
| **Gravatar Check** | OpenLeads `gravatar.py` | HTTP HEAD to `gravatar.com/avatar/{md5}` |

### 5.2 Components to Run as External MCP Services (Optional)

| Component | MCP Server | Why External |
|-----------|------------|--------------|
| **SMTP Verification** | OpenEnrich / OpenLeads | Port 25 often blocked; VPS needed |
| **Company Site Harvesting** | OpenLeads | Robots-compliant crawling; separate process |
| **GitHub Commit Harvesting** | OpenLeads | API rate limits; optional deep mode |
| **Paid Provider Waterfall** | OpenEnrich | Only when API keys configured |

### 5.3 JobAgent-Native Components (No External Dependency)

| Component | Purpose |
|-----------|---------|
| **Identity Resolver** | Match existing JobAgent contacts (Contact, Company models) |
| **Company Domain Resolver** | Use existing `web_discovery` adapter + Wikipedia/Wikidata |
| **Public Website Email Extraction** | Extend `web_discovery` company-site channel |
| **Database Persistence** | Django models: EmailCandidate, CompanyEmailPattern, VerificationResult |
| **Batch Processing** | Reuse `apps.pacing` (token buckets, circuit breakers, retry) |
| **CLI/API Integration** | Django management commands + REST endpoints |
| **Statistics/Reporting** | Reuse `apps.observability` + custom metrics |

---

## 6. Integration Risk Matrix

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| AGPL contamination | High if code copied | Legal/compliance | Reimplement algorithms; use MCP boundary |
| Port 25 blocked on operator machine | High | SMTP verification fails | Make SMTP optional; report `port25_blocked` signal |
| GitHub API rate limits | Medium | Ground-truth harvest incomplete | Cache aggressively; make `deep` mode opt-in |
| DNS-over-HTTPS resolver failures | Low | MX lookup fails | Multiple resolvers; cache successful lookups |
| Company site robots.txt disallow | Medium | Harvest yields zero | Respect robots; report as `blocked` source |
| Duplicate candidate generation | Low | Wasted verification | Dedupe at candidate level + pattern level |
| Scaling beyond 500 contacts/day | Medium | Performance | Async batch, domain grouping, per-domain concurrency |

---

## 7. Implementation Priority

### Phase 1: Core Engine (Week 1-2)
1. Django models for email discovery
2. Candidate generator (`permute` logic)
3. Pattern learner (`patterns` logic)
4. Consensus scorer (`score` logic)
5. Domain memory (MX, pattern, catch-all cache)

### Phase 2: Discovery Methods (Week 2-3)
1. Database lookup (existing JobAgent contacts)
2. Public website extraction (extend `web_discovery`)
3. Company domain resolution (Wikipedia/Wikidata)
4. Pattern-based candidate generation

### Phase 3: Verification (Week 3-4)
1. Syntax validation
2. DNS/MX checks (reuse JobAgent DNS)
3. Disposable/role/free domain classification
4. Gravatar existence check
5. Optional SMTP verification (MCP call)

### Phase 4: Integration (Week 4-5)
1. Batch processor with pacing
2. Django management commands
3. REST API endpoints
4. JobAgent workflow integration (auto + manual + bulk)
5. Statistics dashboard

### Phase 5: Testing & Documentation (Week 5-6)
1. Unit tests for all pure logic
2. Integration tests with mocked HTTP
3. Load tests (100, 500, 1000 contacts)
4. Accuracy benchmark with known emails
5. Complete documentation

---

## 8. File Structure for Implementation

```
apps/email_discovery/
├── __init__.py
├── apps.py
├── models.py                    # EmailCandidate, CompanyEmailPattern, VerificationResult, DiscoveryRun
├── config.py                    # EmailDiscoveryConfig (YAML + env)
├── core/
│   ├── __init__.py
│   ├── candidates.py            # CandidateGenerator (permute logic)
│   ├── patterns.py              # PatternLearner (derive/learn/match)
│   ├── scoring.py               # ConsensusScorer (safe/risky/bad)
│   ├── domain_memory.py         # DomainMemory (MX, pattern, catch-all)
│   └── verification.py          # VerificationEngine (stages 1-4)
├── discovery/
│   ├── __init__.py
│   ├── database.py              # DatabaseLookupProvider
│   ├── public_web.py            # PublicWebsiteProvider (extends web_discovery)
│   ├── company_resolver.py      # CompanyDomainResolver
│   └── pattern_inference.py     # PatternInferenceProvider
├── providers/
│   ├── __init__.py
│   ├── base.py                  # EmailDiscoveryProvider interface
│   ├── mcp_client.py            # MCP client for OpenLeads/OpenEnrich
│   └── registry.py              # Provider registry
├── processing/
│   ├── __init__.py
│   ├── batch.py                 # BatchProcessor (async, paced, resumable)
│   ├── deduplication.py         # Candidate deduplication
│   └── checkpoint.py            # Run checkpointing
├── management/
│   └── commands/
│       ├── email_discover.py
│       ├── email_verify.py
│       └── email_stats.py
├── api/
│   ├── __init__.py
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
└── tests/
    ├── test_candidates.py
    ├── test_patterns.py
    ├── test_scoring.py
    ├── test_verification.py
    ├── test_batch_processor.py
    └── test_integration.py
```

---

## 9. Configuration Schema

```yaml
# config/email_discovery.yaml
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
    smtp: false              # Optional; requires MCP server or VPS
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
    mcp_smtp: false          # OpenEnrich/OpenLeads MCP
    mcp_harvest: false       # OpenLeads MCP (deep harvest)
    paid_apis: false

  limits:
    max_contacts_per_run: 500
    max_requests_per_domain: 20
    max_seconds_per_run: 3600
```

---

## 10. Conclusion

**Build Strategy**: Implement the core email discovery engine **natively in JobAgent** using algorithms inspired by (but not copied from) OpenLeads and OpenEnrich. Run optional heavy-lifting (SMTP, deep harvesting) via **external MCP servers** to maintain AGPL compliance.

**Key Differentiators from Reference Repos**:
1. **Integrated with JobAgent's existing models** (Contact, Company, LeadGen)
2. **Reuses JobAgent infrastructure** (pacing, retry, circuit breaker, Django ORM)
3. **No mandatory external dependencies** — works fully offline for core features
4. **Honest scoring** — pattern guesses never labeled "verified"
5. **Restart-safe batch processing** — checkpoints, idempotency, failure isolation
