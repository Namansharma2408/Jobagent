# Email Discovery API Reference

## Base URL

```
/api/email-discovery/
```

All endpoints require authentication (Session or Token). Include `Authorization: Token <token>` header or use Django session auth.

## Endpoints

### Email Candidates

#### List Candidates

```
GET /api/email-discovery/candidates/
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `contact_id` | UUID | Filter by contact |
| `verification_status` | string | Filter by status (verified, publicly_confirmed, pattern_guess, etc.) |
| `discovery_method` | string | Filter by method (database_lookup, public_website, pattern_inference, company_resolver) |
| `page` | int | Page number (default: 1) |
| `page_size` | int | Results per page (default: 20, max: 100) |

**Response**: 200 OK
```json
{
  "count": 150,
  "next": "http://localhost:8000/api/email-discovery/candidates/?page=2",
  "previous": null,
  "results": [
    {
      "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
      "contact": {
        "contact_id": "550e8400-e29b-41d4-a716-446655440001",
        "full_name": "John Doe",
        "company": {
          "company_id": "550e8400-e29b-41d4-a716-446655440002",
          "name": "Acme Corp",
          "domain": "acme.com"
        }
      },
      "email": "john.doe@acme.com",
      "normalized_email": "john.doe@acme.com",
      "discovery_method": "public_website",
      "discovery_confidence": 0.85,
      "identity_confidence": 0.9,
      "verification_confidence": 0.82,
      "verification_status": "verified",
      "source_url": "https://acme.com/team",
      "evidence_json": {
        "reasons": ["found publicly (ground-truth address)"],
        "tier": "safe",
        "signals": {...}
      },
      "first_discovered_at": "2026-01-15T10:30:00Z",
      "last_checked_at": "2026-01-15T10:30:00Z"
    }
  ]
}
```

#### Get Candidate

```
GET /api/email-discovery/candidates/{candidate_id}/
```

**Response**: 200 OK (same object as list item)

#### Verify Candidate

```
POST /api/email-discovery/candidates/{candidate_id}/verify/
```

**Request Body**:
```json
{
  "deep": false
}
```

**Response**: 200 OK (updated candidate with verification result)

#### Get Candidate Evidence

```
GET /api/email-discovery/candidates/{candidate_id}/evidence/
```

**Response**: 200 OK
```json
[
  {
    "evidence_id": "550e8400-e29b-41d4-a716-446655440003",
    "source_type": "public_website",
    "source_url": "https://acme.com/team",
    "evidence": {
      "query": {"name": "John Doe", "domain": "acme.com"},
      "response": {"email": "john.doe@acme.com", "confidence": 0.9},
      "page_url": "https://acme.com/team",
      "selector": "mailto: link in team section"
    },
    "discovered_at": "2026-01-15T10:30:00Z"
  }
]
```

---

### Verification Results

#### List Verification Results

```
GET /api/email-discovery/verifications/
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `candidate_id` | UUID | Filter by candidate |
| `smtp_verified` | bool | Filter by SMTP verification |
| `catch_all` | bool | Filter by catch-all status |

**Response**: 200 OK
```json
{
  "count": 150,
  "results": [
    {
      "result_id": "550e8400-e29b-41d4-a716-446655440004",
      "candidate": {
        "candidate_id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "john.doe@acme.com"
      },
      "syntax_valid": true,
      "mx_exists": true,
      "mx_hosts": ["aspmx.l.google.com", "alt1.aspmx.l.google.com"],
      "dns_health": {
        "resolvers_ok": 2,
        "agreement": true,
        "spf": true,
        "dmarc": true,
        "provider": "google"
      },
      "gravatar_exists": true,
      "smtp_verified": false,
      "catch_all": false,
      "port25_blocked": true,
      "disposable": false,
      "free_provider": false,
      "role_account": false,
      "verified_at": "2026-01-15T10:30:00Z",
      "verification_method": "local"
    }
  ]
}
```

#### Get Verification Result

```
GET /api/email-discovery/verifications/{result_id}/
```

---

### Company Email Patterns

#### List Patterns

```
GET /api/email-discovery/patterns/
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `company_id` | UUID | Filter by company |
| `domain` | string | Filter by domain (case-insensitive) |

**Response**: 200 OK
```json
{
  "count": 5,
  "results": [
    {
      "pattern_id": "550e8400-e29b-41d4-a716-446655440005",
      "company": {
        "company_id": "550e8400-e29b-41d4-a716-446655440002",
        "name": "Acme Corp"
      },
      "domain": "acme.com",
      "pattern": "{first}.{last}",
      "supporting_examples": [
        {"email": "ada.lovelace@acme.com", "name": "Ada Lovelace", "source": "public_website"},
        {"email": "alan.turing@acme.com", "name": "Alan Turing", "source": "smtp_verified"}
      ],
      "confidence": 0.92,
      "discovered_at": "2026-01-10T08:00:00Z",
      "updated_at": "2026-01-15T10:30:00Z"
    }
  ]
}
```

#### Get Pattern

```
GET /api/email-discovery/patterns/{pattern_id}/
```

---

### Discovery Runs

#### List Runs

```
GET /api/email-discovery/runs/
```

**Query Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `status` | string | Filter by status (pending, running, completed, failed, partial) |
| `page` | int | Page number |
| `page_size` | int | Results per page |

**Response**: 200 OK
```json
{
  "count": 25,
  "results": [
    {
      "run_id": "550e8400-e29b-41d4-a716-446655440006",
      "status": "completed",
      "contacts_processed": 100,
      "emails_discovered": 87,
      "emails_verified": 87,
      "emails_safe": 45,
      "emails_risky": 32,
      "emails_bad": 10,
      "errors": [],
      "started_at": "2026-01-15T10:00:00Z",
      "completed_at": "2026-01-15T10:15:30Z",
      "checkpoint": {
        "last_processed_index": 100,
        "contacts_processed": 100
      },
      "config_snapshot": {
        "batch_size": 100,
        "max_concurrency": 10,
        "verification": {"smtp": false, "gravatar": true}
      }
    }
  ]
}
```

#### Create Run (Start Discovery)

```
POST /api/email-discovery/runs/
```

**Request Body**:
```json
{
  "contact_ids": ["550e8400-e29b-41d4-a716-446655440001", "..."],
  "all_unresolved": false,
  "limit": 100,
  "config_snapshot": {}
}
```

**Parameters**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `contact_ids` | array[UUID] | Yes* | Specific contacts to process |
| `all_unresolved` | bool | Yes* | Process all contacts without verified emails |
| `limit` | int | No | Max contacts (default: 100) |
| `config_snapshot` | object | No | Override config for this run |

*Must provide exactly one of `contact_ids` or `all_unresolved=true`

**Response**: 201 Created (run object with status=running)

#### Get Run

```
GET /api/email-discovery/runs/{run_id}/
```

#### Retry Run

```
POST /api/email-discovery/runs/{run_id}/retry/
```

**Response**: 200 OK or 501 Not Implemented (retry needs original contacts stored)

---

### Statistics

#### Get Statistics

```
GET /api/email-discovery/statistics/
```

**Response**: 200 OK
```json
{
  "total_contacts": 1250,
  "total_candidates": 3420,
  "verification": {
    "verified": 156,
    "safe": 142,
    "risky": 89,
    "bad": 34,
    "unknown": 12
  },
  "by_method": [
    {"discovery_method": "public_website", "count": 1250},
    {"discovery_method": "pattern_inference", "count": 980},
    {"discovery_method": "database_lookup", "count": 720},
    {"discovery_method": "company_resolver", "count": 470}
  ],
  "avg_confidence": {
    "discovery": 0.72,
    "identity": 0.78,
    "verification": 0.65
  },
  "recent_runs": [
    {
      "run_id": "550e8400-e29b-41d4-a716-446655440006",
      "status": "completed",
      "emails_discovered": 87,
      "emails_verified": 87,
      "emails_safe": 45,
      "emails_risky": 32,
      "emails_bad": 10,
      "started_at": "2026-01-15T10:00:00Z"
    }
  ]
}
```

#### Get Detailed Statistics

```
GET /api/email-discovery/statistics/?detailed=true
```

**Additional Fields**:
- `by_company`: Top companies by candidate count
- `by_domain`: Top domains by candidate count
- `verification_breakdown`: Detailed signal analysis
- `provider_performance`: Success rates per provider

---

## Discovery Workflow API

### Trigger Discovery for Contact

```
POST /api/email-discovery/contact/{contact_id}/discover/
```

**Response**: 202 Accepted
```json
{
  "run_id": "550e8400-e29b-41d4-a716-446655440006",
  "status": "started",
  "message": "Discovery started for contact"
}
```

### Bulk Discovery

```
POST /api/email-discovery/batch/
```

**Request Body**:
```json
{
  "contact_ids": ["...", "..."],
  "config_overrides": {
    "batch": {"max_concurrency": 5},
    "verification": {"smtp": true}
  }
}
```

**Response**: 202 Accepted (same as single contact)

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Invalid contact_id format"
}
```

### 401 Unauthorized
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 404 Not Found
```json
{
  "detail": "Not found."
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error",
  "detail": "Provider public_website failed: Connection timeout"
}
```

---

## Rate Limiting

| Endpoint | Limit |
|----------|-------|
| List endpoints | 100 req/min |
| Create run | 10 req/min |
| Verify candidate | 30 req/min |
| Statistics | 60 req/min |

Headers:
- `X-RateLimit-Limit`: Limit
- `X-RateLimit-Remaining`: Remaining
- `X-RateLimit-Reset`: Unix timestamp

---

## Pagination

All list endpoints support pagination:

```
GET /api/email-discovery/candidates/?page=2&page_size=50
```

Response includes:
```json
{
  "count": 1234,
  "next": "http://.../candidates/?page=3&page_size=50",
  "previous": "http://.../candidates/?page=1&page_size=50",
  "results": [...]
}
```

---

## Filtering & Searching

### Common Filters

| Endpoint | Filters |
|----------|---------|
| candidates | contact_id, verification_status, discovery_method |
| verifications | candidate_id, smtp_verified, catch_all |
| patterns | company_id, domain |
| runs | status |

### Ordering

```
GET /api/email-discovery/candidates/?ordering=-first_discovered_at
```

Prefix with `-` for descending. Available fields: `first_discovered_at`, `verification_confidence`, `discovery_confidence`, `email`

---

## WebSocket (Real-time Updates)

```
WS /api/email-discovery/runs/{run_id}/ws/
```

**Messages**:
```json
{"type": "progress", "processed": 45, "total": 100, "safe": 20, "risky": 15, "bad": 10}
{"type": "candidate", "candidate": {...}}
{"type": "complete", "stats": {...}}
{"type": "error", "message": "Provider failed"}
```

---

## Python Client Example

```python
import requests

class EmailDiscoveryClient:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/") + "/api/email-discovery"
        self.headers = {"Authorization": f"Token {token}"}

    def discover_contact(self, contact_id: str) -> dict:
        resp = requests.post(
            f"{self.base_url}/contact/{contact_id}/discover/",
            headers=self.headers
        )
        resp.raise_for_status()
        return resp.json()

    def get_candidates(self, contact_id: str) -> list[dict]:
        resp = requests.get(
            f"{self.base_url}/candidates/",
            params={"contact_id": contact_id},
            headers=self.headers
        )
        resp.raise_for_status()
        return resp.json()["results"]

    def get_stats(self) -> dict:
        resp = requests.get(
            f"{self.base_url}/statistics/",
            headers=self.headers
        )
        resp.raise_for_status()
        return resp.json()

# Usage
client = EmailDiscoveryClient("http://localhost:8000", "your-token")
run = client.discover_contact("550e8400-e29b-41d4-a716-446655440001")
candidates = client.get_candidates("550e8400-e29b-41d4-a716-446655440001")
stats = client.get_stats()
```

---

## cURL Examples

```bash
# Get statistics
curl -H "Authorization: Token your-token" \
  http://localhost:8000/api/email-discovery/statistics/

# Start discovery for all unresolved
curl -X POST -H "Authorization: Token your-token" \
  -H "Content-Type: application/json" \
  -d '{"all_unresolved": true, "limit": 50}' \
  http://localhost:8000/api/email-discovery/runs/

# Get candidates for contact
curl -H "Authorization: Token your-token" \
  "http://localhost:8000/api/email-discovery/candidates/?contact_id=550e8400-e29b-41d4-a716-446655440001"

# Verify candidate
curl -X POST -H "Authorization: Token your-token" \
  -H "Content-Type: application/json" \
  -d '{"deep": true}' \
  http://localhost:8000/api/email-discovery/candidates/550e8400-e29b-41d4-a716-446655440000/verify/
```
