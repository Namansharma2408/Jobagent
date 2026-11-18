# Email Discovery Database Schema

## Overview

Five tables created via Django migrations (`apps/email_discovery/migrations/0001_initial.py`). All tables use UUID primary keys and include indexes for common query patterns.

## Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Email Discovery Schema                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐       ┌─────────────────────────────────┐                 │
│  │   Contact   │       │         EmailCandidate          │                 │
│  │  (leadgen)  │◀──────│                                 │                 │
│  └─────────────┘       │ candidate_id (PK)               │                 │
│        │               │ contact_id (FK) ────────────────┘                 │
│        │               │ email                                     │       │
│        │               │ normalized_email (UK, IDX)                │       │
│        │               │ discovery_method                        │       │
│        │               │ discovery_confidence                    │       │
│        │               │ identity_confidence                     │       │
│        │               │ verification_confidence                 │       │
│        │               │ verification_status (IDX)               │       │
│        │               │ source_url                              │       │
│        │               │ evidence_json                           │       │
│        │               │ first_discovered_at (IDX)               │       │
│        │               │ last_checked_at                         │       │
│        │               └─────────────────────────────────┘         │       │
│        │                            │                               │       │
│        │              ┌──────────────┴──────────────┐               │       │
│        │              ▼                             ▼               │       │
│        │  ┌─────────────────────┐           ┌─────────────────┐    │       │
│        │  │ EmailVerification   │           │ DiscoverySource │    │       │
│        │  │ Result              │           │ Evidence        │    │       │
│        │  │                     │           │                 │    │       │
│        │  │ result_id (PK)      │           │ evidence_id (PK)│    │       │
│        │  │ candidate_id (FK,1:1)           │ candidate_id (FK)│    │       │
│        │  │ syntax_valid        │           │ source_type     │    │       │
│        │  │ mx_exists           │           │ source_url      │    │       │
│        │  │ mx_hosts (JSON)     │           │ evidence (JSON) │    │       │
│        │  │ dns_health (JSON)   │           │ discovered_at   │    │       │
│        │  │ gravatar_exists     │           └─────────────────┘    │       │
│        │  │ smtp_verified       │                                │       │
│        │  │ catch_all           │                                │       │
│        │  │ port25_blocked      │                                │       │
│        │  │ disposable          │                                │       │
│        │  │ free_provider       │                                │       │
│        │  │ role_account        │                                │       │
│        │  │ verified_at (IDX)   │                                │       │
│        │  │ verification_method │                                │       │
│        │  └─────────────────────┘                                │       │
│        │                                                         │       │
│        │  ┌─────────────────────────────────────────────────┐    │       │
│        │  │           CompanyEmailPattern                   │    │       │
│        │  │                                                 │    │       │
│        │  │ pattern_id (PK)                                 │    │       │
│        │  │ company_id (FK) ────────────────────────────────┘    │
│        │  │ domain (IDX)                                        │
│        │  │ pattern                                             │
│        │  │ supporting_examples (JSON)                          │
│        │  │ confidence                                          │
│        │  │ discovered_at                                       │
│        │  │ updated_at                                          │
│        │  └─────────────────────────────────────────────────────┘    │
│        │                                                         │
│        │  ┌─────────────────────────────────────────────────┐    │
│        └──▶│           EmailDiscoveryRun                     │    │
│           │                                                 │    │
│           │ run_id (PK)                                     │    │
│           │ status (IDX)                                    │    │
│           │ contacts_processed                              │    │
│           │ emails_discovered                               │    │
│           │ emails_verified                                 │    │
│           │ emails_safe / risky / bad                       │    │
│           │ errors (JSON)                                   │    │
│           │ started_at (IDX)                                │    │
│           │ completed_at                                    │    │
│           │ checkpoint (JSON)                               │    │
│           │ config_snapshot (JSON)                          │    │
│           └─────────────────────────────────────────────────┘    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Table Definitions

### 1. email_discovery_candidates

```sql
CREATE TABLE email_discovery_candidates (
    candidate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id UUID NOT NULL REFERENCES leadgen_contact(contact_id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    normalized_email VARCHAR(255) NOT NULL,
    discovery_method VARCHAR(40) NOT NULL,
    discovery_confidence DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    identity_confidence DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    verification_confidence DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    verification_status VARCHAR(40) NOT NULL DEFAULT 'unknown',
    source_url VARCHAR(500),
    evidence_json JSONB NOT NULL DEFAULT '{}',
    first_discovered_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    last_checked_at TIMESTAMP WITH TIME ZONE,

    CONSTRAINT uq_email_candidate_contact_email UNIQUE (contact_id, normalized_email)
);
```

**Indexes**:
```sql
CREATE INDEX idx_email_candidate_contact ON email_discovery_candidates (contact_id);
CREATE INDEX idx_email_candidate_normalized_email ON email_discovery_candidates (normalized_email);
CREATE INDEX idx_email_candidate_verification_status ON email_discovery_candidates (verification_status);
CREATE INDEX idx_email_candidate_discovery_method ON email_discovery_candidates (discovery_method);
CREATE INDEX idx_email_candidate_first_discovered_at ON email_discovery_candidates (first_discovered_at);
```

**Discovery Methods**:
- `database_lookup` — Found in existing JobAgent DB
- `public_website` — Extracted from company website
- `pattern_inference` — Generated from learned/common patterns
- `company_resolver` — Domain resolved, pattern applied
- `mcp_smtp` — Verified via MCP SMTP
- `mcp_harvest` — Discovered via MCP deep harvest

**Verification Statuses**:
- `publicly_confirmed` — Found on company site/public doc
- `database_match` — Matched existing DB record
- `pattern_inferred` — Inferred from learned pattern
- `syntax_valid` — Syntax valid only
- `mx_valid` — MX records exist
- `smtp_supported` — SMTP conversation succeeded
- `catch_all` — Catch-all domain
- `unknown` — Unable to verify
- `invalid` — Invalid (no MX, disposable, malformed)
- `unverifiable` — Cannot verify (port 25 blocked)

### 2. email_discovery_company_patterns

```sql
CREATE TABLE email_discovery_company_patterns (
    pattern_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES leadgen_company(company_id) ON DELETE CASCADE,
    domain VARCHAR(255) NOT NULL,
    pattern VARCHAR(60) NOT NULL,
    supporting_examples JSONB NOT NULL DEFAULT '[]',
    confidence DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    discovered_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_company_email_pattern UNIQUE (company_id, domain, pattern)
);
```

**Indexes**:
```sql
CREATE INDEX idx_company_email_pattern_company ON email_discovery_company_patterns (company_id);
CREATE INDEX idx_company_email_pattern_domain ON email_discovery_company_patterns (domain);
CREATE INDEX idx_company_email_pattern_pattern ON email_discovery_company_patterns (pattern);
```

**Pattern Format**: Template strings like `{first}.{last}`, `{first}`, `{f}{last}`, etc.

**supporting_examples JSON Structure**:
```json
[
  {"email": "ada.lovelace@acme.com", "name": "Ada Lovelace", "source": "public_website"},
  {"email": "alan.turing@acme.com", "name": "Alan Turing", "source": "smtp_verified"}
]
```

### 3. email_discovery_verification_results

```sql
CREATE TABLE email_discovery_verification_results (
    result_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL UNIQUE REFERENCES email_discovery_candidates(candidate_id) ON DELETE CASCADE,
    syntax_valid BOOLEAN NOT NULL DEFAULT FALSE,
    mx_exists BOOLEAN NOT NULL DEFAULT FALSE,
    mx_hosts JSONB NOT NULL DEFAULT '[]',
    dns_health JSONB NOT NULL DEFAULT '{}',
    gravatar_exists BOOLEAN NOT NULL DEFAULT FALSE,
    smtp_verified BOOLEAN NOT NULL DEFAULT FALSE,
    catch_all BOOLEAN NOT NULL DEFAULT FALSE,
    port25_blocked BOOLEAN NOT NULL DEFAULT FALSE,
    disposable BOOLEAN NOT NULL DEFAULT FALSE,
    free_provider BOOLEAN NOT NULL DEFAULT FALSE,
    role_account BOOLEAN NOT NULL DEFAULT FALSE,
    verified_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    verification_method VARCHAR(40) NOT NULL DEFAULT 'local'
);
```

**Indexes**:
```sql
CREATE INDEX idx_verification_result_candidate ON email_discovery_verification_results (candidate_id);
CREATE INDEX idx_verification_result_verified_at ON email_discovery_verification_results (verified_at);
```

**dns_health JSON Structure**:
```json
{
  "resolvers_ok": 2,
  "agreement": true,
  "spf": true,
  "dmarc": true,
  "provider": "google"
}
```

**verification_method**: `local` or `mcp`

### 4. email_discovery_runs

```sql
CREATE TABLE email_discovery_runs (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    contacts_processed INTEGER NOT NULL DEFAULT 0,
    emails_discovered INTEGER NOT NULL DEFAULT 0,
    emails_verified INTEGER NOT NULL DEFAULT 0,
    emails_safe INTEGER NOT NULL DEFAULT 0,
    emails_risky INTEGER NOT NULL DEFAULT 0,
    emails_bad INTEGER NOT NULL DEFAULT 0,
    errors JSONB NOT NULL DEFAULT '[]',
    started_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    checkpoint JSONB NOT NULL DEFAULT '{}',
    config_snapshot JSONB NOT NULL DEFAULT '{}'
);
```

**Indexes**:
```sql
CREATE INDEX idx_email_discovery_run_status ON email_discovery_runs (status);
CREATE INDEX idx_email_discovery_run_started_at ON email_discovery_runs (started_at);
```

**Status Values**:
- `pending` — Created, not started
- `running` — Currently processing
- `completed` — Finished successfully
- `failed` — Fatal error
- `partial` — Completed with errors

**checkpoint JSON Structure**:
```json
{
  "last_processed_index": 150,
  "contacts_processed": 150,
  "provider_states": {
    "public_website": {"last_domain": "acme.com", "pages_crawled": 12}
  }
}
```

**config_snapshot JSON Structure**:
```json
{
  "batch_size": 100,
  "max_concurrency": 10,
  "verification": {"smtp": false, "gravatar": true},
  "providers": {"database_lookup": true, "public_website": true, ...}
}
```

### 5. email_discovery_source_evidence

```sql
CREATE TABLE email_discovery_source_evidence (
    evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    candidate_id UUID NOT NULL REFERENCES email_discovery_candidates(candidate_id) ON DELETE CASCADE,
    source_type VARCHAR(40) NOT NULL,
    source_url VARCHAR(500),
    evidence JSONB NOT NULL DEFAULT '{}',
    discovered_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**Indexes**:
```sql
CREATE INDEX idx_source_evidence_candidate ON email_discovery_source_evidence (candidate_id);
CREATE INDEX idx_source_evidence_source_type ON email_discovery_source_evidence (source_type);
```

**source_type Values**:
- `database_lookup` — Matched existing DB record
- `public_website` — Found on company website
- `pattern_inference` — Generated from pattern
- `company_resolver` — Domain resolved
- `mcp_smtp` — Verified via MCP SMTP
- `mcp_harvest` — Discovered via MCP harvest
- `wikidata` — Company domain from Wikidata
- `github` — Email from GitHub commits

**evidence JSON Structure**:
```json
{
  "query": {"name": "John Doe", "domain": "acme.com"},
  "response": {"email": "john.doe@acme.com", "confidence": 0.9},
  "page_url": "https://acme.com/team",
  "selector": "mailto: link in team section",
  "timestamp": "2026-01-15T10:30:00Z"
}
```

## Foreign Key Relationships

| Child Table | FK Column | Parent Table | On Delete |
|-------------|-----------|--------------|-----------|
| email_discovery_candidates | contact_id | leadgen_contact | CASCADE |
| email_discovery_verification_results | candidate_id | email_discovery_candidates | CASCADE |
| email_discovery_source_evidence | candidate_id | email_discovery_candidates | CASCADE |
| email_discovery_company_patterns | company_id | leadgen_company | CASCADE |

## Common Queries

### Get all verified emails for a contact
```sql
SELECT c.email, c.verification_status, c.verification_confidence, vr.smtp_verified, vr.gravatar_exists
FROM email_discovery_candidates c
LEFT JOIN email_discovery_verification_results vr ON vr.candidate_id = c.candidate_id
WHERE c.contact_id = '...'
  AND c.verification_status IN ('verified', 'publicly_confirmed', 'smtp_supported')
ORDER BY c.verification_confidence DESC;
```

### Get company patterns with examples
```sql
SELECT domain, pattern, confidence, supporting_examples
FROM email_discovery_company_patterns
WHERE company_id = '...'
ORDER BY confidence DESC;
```

### Get run statistics
```sql
SELECT status, contacts_processed, emails_discovered, emails_verified,
       emails_safe, emails_risky, emails_bad,
       EXTRACT(EPOCH FROM (completed_at - started_at)) as duration_seconds
FROM email_discovery_runs
ORDER BY started_at DESC
LIMIT 10;
```

### Find candidates by discovery method
```sql
SELECT discovery_method, COUNT(*) as count,
       AVG(discovery_confidence) as avg_confidence
FROM email_discovery_candidates
GROUP BY discovery_method
ORDER BY count DESC;
```

### Get evidence for a candidate
```sql
SELECT source_type, source_url, evidence, discovered_at
FROM email_discovery_source_evidence
WHERE candidate_id = '...'
ORDER BY discovered_at;
```

## Migration History

```
0001_initial.py — Creates all 5 tables with indexes and constraints
```

Apply migrations:
```bash
python manage.py migrate email_discovery
```

Rollback:
```bash
python manage.py migrate email_discovery zero
```

## Schema Evolution Guidelines

1. **Never remove columns** — Add new columns with defaults
2. **Never change UUID PKs** — Use new UUID columns if needed
3. **JSONB for flexibility** — Use `evidence_json`, `dns_health`, `supporting_examples`, `checkpoint`, `config_snapshot`, `evidence` for extensible data
4. **Index new query columns** — Add indexes in new migrations
5. **Unique constraints** — Protect data integrity (contact+email, company+domain+pattern)

## Performance Considerations

| Table | Expected Rows | Index Strategy |
|-------|---------------|----------------|
| email_discovery_candidates | 100K-1M | contact_id, normalized_email, verification_status, discovery_method |
| email_discovery_company_patterns | 1K-10K | company_id, domain, pattern |
| email_discovery_verification_results | 100K-1M | candidate_id (PK), verified_at |
| email_discovery_runs | 100-1K | status, started_at |
| email_discovery_source_evidence | 500K-5M | candidate_id, source_type |

**Partitioning**: For >1M candidates, consider partitioning `email_discovery_candidates` by `first_discovered_at` (monthly).

**Archiving**: Old runs (>90 days) can be archived to separate table or cold storage.
