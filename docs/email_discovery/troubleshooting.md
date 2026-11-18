# Email Discovery Troubleshooting Guide

## Common Issues

### 1. No Emails Discovered

**Symptoms**: `email_discover` runs but finds 0 candidates.

**Diagnosis**:
```bash
# Check if providers are enabled
python manage.py shell -c "
from apps.email_discovery.config import get_email_discovery_config
config = get_email_discovery_config()
print('Providers:', config.providers)
print('Enabled:', [k for k,v in config.providers.__dict__.items() if v])
"

# Check if contacts exist
python manage.py shell -c "
from apps.leadgen.models import Contact
print('Total contacts:', Contact.objects.count())
print('With company:', Contact.objects.exclude(company__isnull=True).count())
"
```

**Causes & Fixes**:

| Cause | Fix |
|-------|-----|
| Providers disabled | Enable in `config/email_discovery.yaml`: `providers.database_lookup: true` etc. |
| No contacts in DB | Import contacts first via JobAgent leadgen |
| Contacts have no company | Company required for domain resolution; add `company` to contacts |
| Company has no domain | Run `company_resolver` provider or manually set `Company.domain` |
| All contacts already verified | Use `--all-unresolved` to skip verified contacts |

### 2. SMTP Verification Fails / Times Out

**Symptoms**: Verification stage hangs or returns `port25_blocked: true`.

**Diagnosis**:
```bash
# Test port 25 connectivity
python manage.py shell -c "
from apps.email_discovery.core.netcheck import port25_open
print('Port 25 open:', port25_open())
"

# Test specific MX host
python manage.py shell -c "
import socket
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(10)
result = sock.connect_ex(('aspmx.l.google.com', 25))
print('Google MX port 25:', 'open' if result == 0 else f'closed ({result})')
sock.close()
"
```

**Causes & Fixes**:

| Cause | Fix |
|-------|-----|
| Residential/cloud IP blocks port 25 | **Expected** - disable SMTP: `verification.smtp: false` |
| No VPS with port 25 | Use MCP server on VPS: `providers.mcp_smtp: true` |
| Firewall blocking outbound 25 | Check cloud provider security groups |
| MX host rejects connection | Some providers (Proofpoint, Mimecast) block unknown IPs |

**Workaround**: SMTP verification is **optional**. Core system works without it:
- DNS/MX + Gravatar + Pattern matching = `risky` tier (good for manual review)
- Only `safe` tier requires SMTP or ground-truth confirmation

### 3. Public Website Crawling Returns No Results

**Symptoms**: `public_website` provider finds 0 emails.

**Diagnosis**:
```bash
# Test crawling manually
python manage.py shell -c "
from apps.leadgen.sources.web_discovery import discover_company_pages
from apps.leadgen.models import Company
company = Company.objects.first()
pages = discover_company_pages(company.domain, max_pages=5)
print('Pages found:', len(pages))
for p in pages:
    print(f'  {p.url} - {len(p.emails)} emails')
"

# Check robots.txt
python manage.py shell -c "
import requests
company = Company.objects.first()
resp = requests.get(f'https://{company.domain}/robots.txt', timeout=10)
print(resp.text[:500])
"
```

**Causes & Fixes**:

| Cause | Fix |
|-------|-----|
| robots.txt disallows crawling | Respected by design; cannot bypass |
| Site uses JavaScript rendering | `web_discovery` only does static HTML; use MCP harvest |
| WAF blocks bot traffic | Respect rate limits; add delays in config |
| No team/about pages | Some companies don't publish emails publicly |
| Domain is wrong | Verify `Company.domain` is correct |

**Config Tuning**:
```yaml
crawling:
  max_pages_per_domain: 50    # Increase for large sites
  request_timeout: 30         # Increase for slow sites
  respect_robots_txt: true    # Keep true for compliance
```

### 4. Pattern Inference Generates Wrong Emails

**Symptoms**: Wrong pattern learned, candidates don't match real emails.

**Diagnosis**:
```bash
# Check learned patterns
python manage.py shell -c "
from apps.email_discovery.models import CompanyEmailPattern
patterns = CompanyEmailPattern.objects.select_related('company').all()
for p in patterns:
    print(f'{p.company.name} ({p.domain}): {p.pattern} (conf={p.confidence:.2f})')
    for ex in p.supporting_examples:
        print(f'  {ex[\"email\"]} <- {ex[\"name\"]} ({ex[\"source\"]})')
"

# Check candidate generation
python manage.py shell -c "
from apps.email_discovery.core.candidates import candidate_emails
from apps.email_discovery.core.patterns import learned_candidates
from apps.leadgen.models import Contact, Company
contact = Contact.objects.first()
company = contact.company
print('Common patterns:', candidate_emails(contact.full_name, company.domain))
print('Learned patterns:', learned_candidates(company, contact.full_name, company.domain))
"
```

**Causes & Fixes**:

| Cause | Fix |
|-------|-----|
| Learned from bad data | Delete bad `CompanyEmailPattern` records; re-learn from verified |
| Free provider domain | Patterns not learned for Gmail/Outlook (by design) |
| Role account learned | Role accounts (info@, sales@) excluded from learning |
| Single example | Need 2+ examples for confident pattern; wait for more data |

**Reset Patterns**:
```bash
python manage.py shell -c "
from apps.email_discovery.models import CompanyEmailPattern
CompanyEmailPattern.objects.all().delete()
print('All patterns cleared')
"
```

### 5. Duplicate Candidates

**Symptoms**: Same email appears multiple times for a contact.

**Diagnosis**:
```bash
python manage.py shell -c "
from apps.email_discovery.models import EmailCandidate
from django.db.models import Count
dupes = EmailCandidate.objects.values('contact_id', 'normalized_email').annotate(
    cnt=Count('candidate_id')
).filter(cnt__gt=1)
print('Duplicates:', dupes.count())
for d in dupes[:5]:
    print(f'  Contact {d[\"contact_id\"]}: {d[\"normalized_email\"]} x{d[\"cnt\"]}')
"
```

**Fix**: Deduplication runs automatically in batch processor. For existing duplicates:
```bash
python manage.py shell -c "
from apps.email_discovery.processing.deduplication import deduplicate_contact_candidates
from apps.leadgen.models import Contact
for contact in Contact.objects.all():
    deduplicate_contact_candidates(contact)
print('Deduplication complete')
"
```

### 6. Checkpoint/Resume Not Working

**Symptoms**: `--run-id` doesn't resume from checkpoint.

**Diagnosis**:
```bash
python manage.py shell -c "
from apps.email_discovery.models import EmailDiscoveryRun
run = EmailDiscoveryRun.objects.get(run_id='your-run-uuid')
print('Status:', run.status)
print('Checkpoint:', run.checkpoint)
print('Contacts processed:', run.contacts_processed)
"
```

**Fixes**:
- Ensure `run.status` is `partial` or `failed` (not `completed`)
- Check `run.checkpoint` has `last_processed_index`
- Use exact same `--run-id` value
- Run with same config (batch size affects checkpoint boundaries)

### 7. DNS/MX Lookup Failures

**Symptoms**: `mx_unknown: true`, `mx_exists: false` for known domains.

**Diagnosis**:
```bash
python manage.py shell -c "
import requests
domain = 'google.com'
for resolver in ['https://cloudflare-dns.com/dns-query', 'https://dns.google/resolve']:
    resp = requests.get(resolver, params={'name': domain, 'type': 'MX'},
                       headers={'Accept': 'application/dns-json'}, timeout=5)
    print(f'{resolver}: {resp.status_code} - {resp.json().get(\"Answer\", [])}')
"
```

**Causes & Fixes**:

| Cause | Fix |
|-------|-----|
| Network/DNS issues | Check connectivity; DoH resolvers may be blocked |
| Rate limited by resolver | Cache reduces this; increase `cache_ttl_days` |
| Domain has no MX | Some domains use A record only; handled by fallback |

### 8. Gravatar Checks Fail

**Symptoms**: `gravatar_exists: false` for known emails.

**Diagnosis**:
```bash
python manage.py shell -c "
import hashlib, requests
email = 'test@example.com'
h = hashlib.md5(email.lower().encode()).hexdigest()
url = f'https://gravatar.com/avatar/{h}?d=404'
resp = requests.head(url, timeout=5, allow_redirects=True)
print(f'Status: {resp.status_code}')
print(f'Exists: {resp.status_code == 200}')
"
```

**Notes**:
- Gravatar only works if user created a Gravatar profile
- Many professionals don't have Gravatar
- This is a **corroborating signal only** — not required

### 9. Configuration Not Loading

**Symptoms**: Settings not taking effect.

**Diagnosis**:
```bash
python manage.py shell -c "
from apps.email_discovery.config import get_email_discovery_config
config = get_email_discovery_config()
import json
print(json.dumps(config.__dict__, default=str, indent=2))
"
```

**Fixes**:
- Ensure `config/email_discovery.yaml` exists (copy from example)
- Environment variables use `EMAIL_DISCOVERY_` prefix with `_` for nesting
- Restart Django after config changes (config is cached)

### 10. Memory/Performance Issues

**Symptoms**: High memory usage, slow processing.

**Diagnosis**:
```bash
# Monitor batch processing
python manage.py email_discover --all-unresolved --limit 100 --dry-run

# Check concurrency
python manage.py shell -c "
from apps.email_discovery.config import get_email_discovery_config
config = get_email_discovery_config()
print('Batch size:', config.batch.size)
print('Max concurrency:', config.batch.max_concurrency)
"
```

**Tuning**:
```yaml
# Reduce for memory-constrained environments
batch:
  size: 50
  max_concurrency: 3

limits:
  max_contacts_per_run: 100
  max_seconds_per_run: 1800
```

## Error Codes Reference

| Error | Source | Resolution |
|-------|--------|------------|
| `PROVIDER_UNAVAILABLE` | ProviderRegistry | Check provider enabled in config |
| `DNS_LOOKUP_FAILED` | VerificationEngine | Network issue; check DoH resolvers |
| `SMTP_CONNECTION_FAILED` | VerificationEngine | Port 25 blocked; disable SMTP or use MCP |
| `RATE_LIMITED` | PacingController | Reduce concurrency; increase delays |
| `CHECKPOINT_CORRUPT` | BatchProcessor | Delete run and restart |
| `DOMAIN_RESOLUTION_FAILED` | CompanyResolver | Manual domain entry needed |

## Debugging Commands

```bash
# Enable debug logging
export PYTHONPATH=/home/naman/CodeFiles/Jobagent
python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
logging.getLogger('apps.email_discovery').setLevel(logging.DEBUG)
"

# Test single contact end-to-end
python manage.py email_discover --contact-id <uuid> --dry-run
python manage.py email_discover --contact-id <uuid> --limit 1

# Test verification only
python manage.py email_verify --contact-id <uuid> --limit 1

# Inspect candidate
python manage.py shell -c "
from apps.email_discovery.models import EmailCandidate
c = EmailCandidate.objects.get(candidate_id='...')
print(c.email, c.verification_status, c.evidence_json)
"

# Inspect verification result
python manage.py shell -c "
from apps.email_discovery.models import EmailVerificationResult
vr = EmailVerificationResult.objects.get(candidate__candidate_id='...')
print(vr.mx_hosts, vr.dns_health, vr.smtp_verified, vr.catch_all)
"
```

## Getting Help

1. **Check logs**: `tail -f logs/jobagent.log` (or Django log location)
2. **Run tests**: `python -m pytest apps/email_discovery/tests/ -v`
3. **Check knowledge graph**: `python scripts/knowledge_graph.py check`
4. **Review known issues**: `docs/knowledge_graph/KNOWN_ISSUES.md`
5. **Search existing issues**: GitHub Issues for JobAgent

## Reporting Bugs

Include in bug report:
1. Command run (with flags)
2. Full error traceback
3. Config snippet (`config/email_discovery.yaml`)
4. Contact/Company details (sanitized)
5. Expected vs actual behavior
