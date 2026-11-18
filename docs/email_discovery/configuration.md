# Email Discovery Configuration Reference

## Configuration File

All settings live in `config/email_discovery.yaml`. Environment variables with `EMAIL_DISCOVERY_` prefix override any setting.

```yaml
# config/email_discovery.yaml
version: 1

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

## Complete Option Reference

### Core

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enabled` | bool | `true` | Master toggle for entire email discovery system |

### Batch Processing

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `batch.size` | int | `100` | Contacts per batch (checkpoint interval) |
| `batch.max_concurrency` | int | `10` | Global concurrent contact processing limit |
| `batch.retry_limit` | int | `3` | Max retries per contact per provider |

**Tuning**: Reduce `max_concurrency` if hitting rate limits; increase for faster processing on fast networks.

### Crawling (Public Website Provider)

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `crawling.max_pages_per_domain` | int | `20` | Max pages to crawl per company domain |
| `crawling.request_timeout` | int | `15` | HTTP request timeout in seconds |
| `crawling.respect_robots_txt` | bool | `true` | Obey robots.txt (required for compliance) |

### Verification Pipeline

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `verification.syntax` | bool | `true` | Stage 1: RFC 5322 syntax validation |
| `verification.dns` | bool | `true` | Stage 2: DNS/MX lookup via DoH |
| `verification.smtp` | bool | `false` | Stage 4: SMTP RCPT TO probe (requires port 25) |
| `verification.gravatar` | bool | `true` | Stage 3: Gravatar existence check |
| `verification.cache_ttl_days` | int | `30` | DNS/Gravatar cache TTL |

**Note**: SMTP verification disabled by default because:
- Port 25 blocked on most residential/cloud IPs
- Requires VPS or external MCP server
- Adds significant latency (~5-15s per candidate)

### Scoring Thresholds

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `scoring.high_confidence` | float | `0.85` | Threshold for "high confidence" display |
| `scoring.medium_confidence` | float | `0.60` | Threshold for "medium confidence" display |

Used by UI/dashboard for filtering; scoring engine uses internal logic.

### Storage

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `storage.persist_evidence` | bool | `true` | Save full evidence JSON per candidate |
| `storage.deduplicate` | bool | `true` | Deduplicate candidates by normalized email |

### Providers (Discovery Methods)

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `providers.database_lookup` | bool | `true` | Search existing JobAgent DB |
| `providers.public_website` | bool | `true` | Crawl company website for emails |
| `providers.pattern_inference` | bool | `true` | Generate from learned/common patterns |
| `providers.company_resolver` | bool | `true` | Resolve company name → domain |
| `providers.mcp_smtp` | bool | `false` | Use MCP server for SMTP verification |
| `providers.mcp_harvest` | bool | `false` | Use MCP server for deep harvesting |
| `providers.paid_apis` | bool | `false` | Enable paid provider waterfall |

**Execution Order**: database → public_website → company_resolver → pattern_inference

### Limits

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `limits.max_contacts_per_run` | int | `500` | Hard cap on contacts per batch run |
| `limits.max_requests_per_domain` | int | `20` | Max HTTP requests per domain per run |
| `limits.max_seconds_per_run` | int | `3600` | Max wall-clock time per run (1 hour) |

## Environment Variable Overrides

All nested keys flattened with `_` and prefixed with `EMAIL_DISCOVERY_`:

```bash
# Core
EMAIL_DISCOVERY_ENABLED=true

# Batch
EMAIL_DISCOVERY_BATCH_SIZE=100
EMAIL_DISCOVERY_BATCH_MAX_CONCURRENCY=10
EMAIL_DISCOVERY_BATCH_RETRY_LIMIT=3

# Crawling
EMAIL_DISCOVERY_CRAWLING_MAX_PAGES_PER_DOMAIN=20
EMAIL_DISCOVERY_CRAWLING_REQUEST_TIMEOUT=15
EMAIL_DISCOVERY_CRAWLING_RESPECT_ROBOTS_TXT=true

# Verification
EMAIL_DISCOVERY_VERIFICATION_SYNTAX=true
EMAIL_DISCOVERY_VERIFICATION_DNS=true
EMAIL_DISCOVERY_VERIFICATION_SMTP=false
EMAIL_DISCOVERY_VERIFICATION_GRAVATAR=true
EMAIL_DISCOVERY_VERIFICATION_CACHE_TTL_DAYS=30

# Scoring
EMAIL_DISCOVERY_SCORING_HIGH_CONFIDENCE=0.85
EMAIL_DISCOVERY_SCORING_MEDIUM_CONFIDENCE=0.60

# Storage
EMAIL_DISCOVERY_STORAGE_PERSIST_EVIDENCE=true
EMAIL_DISCOVERY_STORAGE_DEDUPLICATE=true

# Providers
EMAIL_DISCOVERY_PROVIDERS_DATABASE_LOOKUP=true
EMAIL_DISCOVERY_PROVIDERS_PUBLIC_WEBSITE=true
EMAIL_DISCOVERY_PROVIDERS_PATTERN_INFERENCE=true
EMAIL_DISCOVERY_PROVIDERS_COMPANY_RESOLVER=true
EMAIL_DISCOVERY_PROVIDERS_MCP_SMTP=false
EMAIL_DISCOVERY_PROVIDERS_MCP_HARVEST=false
EMAIL_DISCOVERY_PROVIDERS_PAID_APIS=false

# Limits
EMAIL_DISCOVERY_LIMITS_MAX_CONTACTS_PER_RUN=500
EMAIL_DISCOVERY_LIMITS_MAX_REQUESTS_PER_DOMAIN=20
EMAIL_DISCOVERY_LIMITS_MAX_SECONDS_PER_RUN=3600
```

## Configuration Loading

The config loader (`apps/email_discovery/config.py`):

1. Loads `config/email_discovery.yaml` (or returns defaults if missing)
2. Applies environment variable overrides
3. Validates types and ranges
4. Returns `EmailDiscoveryConfig` dataclass

```python
from apps.email_discovery.config import get_email_discovery_config

config = get_email_discovery_config()
print(config.batch.size)  # 100 (or env override)
print(config.verification.smtp)  # False (or env override)
```

## Example Configurations

### Minimal (Offline Only)
```yaml
email_discovery:
  enabled: true
  verification:
    smtp: false
  providers:
    mcp_smtp: false
    mcp_harvest: false
    paid_apis: false
```

### Full Verification (Requires VPS/MCP)
```yaml
email_discovery:
  enabled: true
  verification:
    smtp: true
    gravatar: true
    cache_ttl_days: 7
  providers:
    mcp_smtp: true
    mcp_harvest: true
  batch:
    max_concurrency: 5
  crawling:
    request_timeout: 30
```

### High-Throughput (Aggressive)
```yaml
email_discovery:
  enabled: true
  batch:
    size: 200
    max_concurrency: 20
    retry_limit: 2
  crawling:
    max_pages_per_domain: 50
    request_timeout: 10
  limits:
    max_contacts_per_run: 1000
    max_seconds_per_run: 7200
```

### Conservative (Respectful)
```yaml
email_discovery:
  enabled: true
  batch:
    size: 50
    max_concurrency: 3
    retry_limit: 5
  crawling:
    max_pages_per_domain: 10
    request_timeout: 30
    respect_robots_txt: true
  verification:
    smtp: false
  limits:
    max_contacts_per_run: 100
    max_requests_per_domain: 10
    max_seconds_per_run: 1800
```

## Validation Rules

| Rule | Error If Violated |
|------|-------------------|
| `batch.size` > 0 | ValueError |
| `batch.max_concurrency` > 0 | ValueError |
| `batch.retry_limit` >= 0 | ValueError |
| `crawling.max_pages_per_domain` > 0 | ValueError |
| `crawling.request_timeout` > 0 | ValueError |
| `verification.cache_ttl_days` > 0 | ValueError |
| `scoring.high_confidence` > `scoring.medium_confidence` | ValueError |
| `limits.max_contacts_per_run` > 0 | ValueError |
| `limits.max_requests_per_domain` > 0 | ValueError |
| `limits.max_seconds_per_run` > 0 | ValueError |

## Runtime Config Access

```python
from apps.email_discovery.config import get_email_discovery_config, EmailDiscoveryConfig

# Get singleton config (cached)
config = get_email_discovery_config()

# Or create custom config for testing
custom = EmailDiscoveryConfig(
    batch=BatchConfig(size=10, max_concurrency=2),
    verification=VerificationConfig(smtp=False),
    providers=ProviderConfig(database_lookup=True, public_website=False),
)
```

## Config Snapshots in Runs

Each `EmailDiscoveryRun` stores a `config_snapshot` JSON field capturing the exact config used for that run — enabling reproducibility and audit trails.

```python
run = EmailDiscoveryRun.objects.get(run_id=...)
print(run.config_snapshot)
# {
#   "batch_size": 100,
#   "max_concurrency": 10,
#   "verification": {"smtp": false, "gravatar": true},
#   "providers": {"database_lookup": true, ...}
# }
```