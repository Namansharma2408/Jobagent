# Email Discovery Installation Guide

## Prerequisites

### System Requirements

| Component | Minimum Version | Notes |
|-----------|----------------|-------|
| Python | 3.11+ | JobAgent requirement |
| PostgreSQL | 14+ | Django database |
| Redis | 7+ | Caching, pacing (optional but recommended) |
| Node.js | 18+ | Only if running OpenLeads/OpenEnrich MCP servers |

### Python Dependencies

All core dependencies are included in JobAgent's `requirements.txt`. The email discovery module adds:

```txt
# DNS/verification (added by email_discovery)
dnslib>=0.9.0          # DNS queries (fallback if aiodns unavailable)
aiodns>=3.0            # Async DNS resolution (optional, speeds up MX lookups)
```

Install with:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Quick Start

### 1. Configure Email Discovery

Copy the example configuration:
```bash
cp config/email_discovery.example.yaml config/email_discovery.yaml
cp config/email_discovery.example.env config/email_discovery.env
```

Edit `config/email_discovery.yaml` to enable desired providers:
```yaml
email_discovery:
  enabled: true
  providers:
    database_lookup: true
    public_website: true
    pattern_inference: true
    company_resolver: true
    mcp_smtp: false
    mcp_harvest: false
    paid_apis: false
```

### 2. Run Migrations

```bash
source venv/bin/activate
python manage.py makemigrations email_discovery
python manage.py migrate
```

### 3. Verify Installation

```bash
# Run unit tests
python -m pytest apps/email_discovery/tests/ -v

# Show statistics (should show zeros initially)
python manage.py email_discover --stats
```

## Optional: MCP Server Setup

For **SMTP verification** and **deep harvesting**, run OpenLeads/OpenEnrich as external MCP servers. This keeps AGPL-3.0 code at a process boundary.

### OpenLeads MCP Server

```bash
# Install OpenLeads
pip install openleads

# Run MCP server (stdio transport)
openleads mcp

# Or with custom config
openleads mcp --config ~/.openleads/config.yaml
```

### OpenEnrich MCP Server

```bash
# Install OpenEnrich (Node.js)
npm install -g @openenrich/mcp-server

# Run MCP server
openenrich-mcp
```

### Configure JobAgent to Use MCP

Edit `config/email_discovery.yaml`:
```yaml
email_discovery:
  verification:
    smtp: true
  providers:
    mcp_smtp: true
    mcp_harvest: true
```

JobAgent will automatically discover and connect to MCP servers via stdio.

## Environment Variables

All config options can be overridden via `EMAIL_DISCOVERY_` prefix:

| Variable | Config Path | Default |
|----------|-------------|---------|
| `EMAIL_DISCOVERY_ENABLED` | `email_discovery.enabled` | `true` |
| `EMAIL_DISCOVERY_BATCH_SIZE` | `email_discovery.batch.size` | `100` |
| `EMAIL_DISCOVERY_MAX_CONCURRENCY` | `email_discovery.batch.max_concurrency` | `10` |
| `EMAIL_DISCOVERY_VERIFICATION_SMTP` | `email_discovery.verification.smtp` | `false` |
| `EMAIL_DISCOVERY_VERIFICATION_GRAVATAR` | `email_discovery.verification.gravatar` | `true` |
| `EMAIL_DISCOVERY_PROVIDERS_DATABASE_LOOKUP` | `email_discovery.providers.database_lookup` | `true` |
| `EMAIL_DISCOVERY_PROVIDERS_PUBLIC_WEBSITE` | `email_discovery.providers.public_website` | `true` |
| `EMAIL_DISCOVERY_PROVIDERS_PATTERN_INFERENCE` | `email_discovery.providers.pattern_inference` | `true` |
| `EMAIL_DISCOVERY_PROVIDERS_COMPANY_RESOLVER` | `email_discovery.providers.company_resolver` | `true` |
| `EMAIL_DISCOVERY_PROVIDERS_MCP_SMTP` | `email_discovery.providers.mcp_smtp` | `false` |
| `EMAIL_DISCOVERY_PROVIDERS_MCP_HARVEST` | `email_discovery.providers.mcp_harvest` | `false` |
| `EMAIL_DISCOVERY_PROVIDERS_PAID_APIS` | `email_discovery.providers.paid_apis` | `false` |
| `EMAIL_DISCOVERY_LIMITS_MAX_CONTACTS_PER_RUN` | `email_discovery.limits.max_contacts_per_run` | `500` |

Example `.env`:
```bash
EMAIL_DISCOVERY_ENABLED=true
EMAIL_DISCOVERY_BATCH_SIZE=50
EMAIL_DISCOVERY_MAX_CONCURRENCY=5
EMAIL_DISCOVERY_VERIFICATION_SMTP=false
EMAIL_DISCOVERY_PROVIDERS_MCP_SMTP=false
EMAIL_DISCOVERY_PROVIDERS_MCP_HARVEST=false
```

## Docker Deployment

### Docker Compose (Development)

```yaml
# docker-compose.yml additions
services:
  jobagent:
    build: .
    environment:
      - EMAIL_DISCOVERY_ENABLED=true
      - EMAIL_DISCOVERY_VERIFICATION_SMTP=false
    depends_on:
      - postgres
      - redis

  # Optional: OpenLeads MCP server
  openleads-mcp:
    image: ghcr.io/samyrrrrrr990/openleads:latest
    command: mcp
    volumes:
      - ./data/openleads:/root/.openleads
```

### Production Considerations

1. **Port 25**: SMTP verification requires outbound port 25. Most cloud providers block this. Options:
   - Use MCP server on a VPS with port 25 open
   - Disable SMTP verification (`verification.smtp: false`)
   - Use a dedicated email verification VPS

2. **Rate Limits**: Configure `crawling.request_timeout` and `crawling.max_pages_per_domain` based on target sites

3. **Database**: Ensure PostgreSQL `max_connections` supports batch concurrency

4. **Redis**: Recommended for pacing controller distributed locking

## Verification Commands

```bash
# Test with a single contact
python manage.py email_discover --contact-id <uuid> --dry-run

# Process all unresolved contacts (limit 10)
python manage.py email_discover --all-unresolved --limit 10

# Verify discovered emails
python manage.py email_verify --unverified --limit 100

# View statistics
python manage.py email_stats --detailed

# Run API server
python manage.py runserver
# API available at http://localhost:8000/api/email-discovery/
```

## Troubleshooting Installation

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: apps.email_discovery` | Ensure `apps.email_discovery` in `INSTALLED_APPS` in `jobagent_django/settings.py` |
| Migration fails | Check PostgreSQL connection, run `python manage.py migrate --fake-initial` if needed |
| Tests fail with DNS errors | Install `aiodns`: `pip install aiodns` |
| MCP connection refused | Verify MCP server is running; check stdio transport |
| Port 25 timeout | Expected on cloud; disable SMTP or use VPS |
| `web_discovery` import error | Ensure `apps.leadgen` is installed and migrated |

## Upgrading

```bash
# Pull latest changes
git pull

# Install new dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate email_discovery

# Run tests
python -m pytest apps/email_discovery/tests/ -v

# Rebuild knowledge graph
python scripts/knowledge_graph.py build
python scripts/knowledge_graph.py check
```

## Uninstalling

```bash
# Remove migrations
python manage.py migrate email_discovery zero

# Remove app from INSTALLED_APPS
# Edit jobagent_django/settings.py

# Delete config files
rm config/email_discovery.yaml config/email_discovery.env

# Remove database tables (if desired)
python manage.py dbshell -c "DROP TABLE email_discovery_candidates, email_discovery_company_patterns, email_discovery_verification_results, email_discovery_runs, email_discovery_source_evidence;"
```