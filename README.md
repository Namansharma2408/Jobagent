# JobAgent

A multi-board job discovery and application agent built on Playwright,
Django, and local LLMs (Ollama). The browser agent streams jobs
(SEARCH → OPEN JOB → ANALYZE → APPLY → NEXT JOB) instead of collecting
jobs first, and reasons over a semantic DOM snapshot rather than
selector-heavy scraping.

## Architecture

```text
LinkedIn / Glassdoor / Wellfound / ATS / career pages
(Indeed: disabled — no authorized job-seeker API, docs/indeed_integration.md)
                        |
                        v
        apps.jobboards.boards.*  (pluggable board adapters,
        career_pages.py, page_monitor.py, rate_limit.py)
                        |
                        v
        Playwright (apps.browser) — persistent profile in
        data/browser_profile/, semantic DOM snapshots with
        data-agent-id targets
                        |
                        v
        apps.llm.LLMRouter (small-model-first via Ollama,
        OLLAMA_URL env) → structured BrowserAction JSON
                        |
                        v
        apps.applications (easy_apply, form_resolver, form_parser,
        harvest.py, sqlite_logger)
                        |
        +---------------+------------------+
        |                                  |
        v                                  v
apps.knowledge (facts, resolution,   apps.external_applications
 truth_resolver, FTS/SQLite repo,     (queue, detector, Google
 hybrid search, answer cache)         Forms worker)
        |
        v
Human-in-the-loop: apps.questions / notifications.PendingUserQuestion
 → Telegram Bot API → webhook /api/webhooks/telegram/ → READY_TO_RESUME

Tracking & ops: apps.pacing (token bucket, circuit breaker,
 backoff, idempotency, scheduler), apps.observability (events,
 field traces, metrics, PII scrubbing), apps.core (queue health,
 resource monitor).

Web/API: Django only (no FastAPI). Jinja2 pages + REST under
 /api/..., admin at /admin/ (+ /admin/api/).

Company intelligence (YC ecosystem, Work at a Startup):
apps.company_intel discovers companies and their open roles from
Waas, deduplicates them into canonical opportunities, enriches the
company's public website (careers page + ATS detection), scores
qualification, and wires people/outreach through the existing
leadgen and outreach systems. See docs/company_intelligence/.
```

### Application layer

- **Server: Django only.** `jobagent_django/` + `apps/*`; no
  FastAPI/uvicorn deployment remains.
- **HITL transport: Telegram only.** `PendingUserQuestion` → Telegram
  Bot API → webhook `/api/webhooks/telegram/` → answer →
  `READY_TO_RESUME` → resume from a serializable checkpoint (never
  live Playwright objects).
- **LLM interface: `apps.llm.LLMRouter`** (small-model-first, Ollama
  transport, `OLLAMA_URL` env). Defaults: `qwen3.5:9b` fast path,
  `gpt-oss:20b` strong path.
- **Candidate truth: candidate graph tables**
  (`candidate_entities` / `candidate_facts` /
  `candidate_relationships`) + `config/facts.json` fact store,
  resolving through `apps.knowledge.truth_resolver`.
- **Question bank: SQLite** `questions` / `question_aliases` /
  `question_keywords`; runtime answers from `config/knowledge.json`,
  with hybrid retrieval + answer cache in `apps.knowledge.resolution`.
- **Application tracking: SQLite** `applied_jobs_tracking`
  (`apps.applications.sqlite_logger`); per-application state in
  `applications` / `application_questions`; idempotency in
  `notifications_telegram_update`.
- **External applications:** persisted queue in
  `external_applications` with provider detectors and a Google Forms
  worker (`apps.external_applications.google_forms`).
- **Pacing & reliability:** `apps.pacing` (per-source token buckets,
  circuit breakers, backoff, idempotency keys, scheduler),
  `apps.core.queue_health`, `apps.core.resource_monitor`.
- **Configs:** `.env` = secrets/runtime; `config/*.json|txt` =
  persistent user config; database = application state.

### Django apps

| App | Role |
| --- | --- |
| `apps.applications` | Application lifecycle, Easy Apply, form resolution, harvesting, SQLite job log |
| `apps.analytics` | Analytics REST/views |
| `apps.authagent` | LinkedIn / universal auth (`auth.py`, `auth_universal.py`) |
| `apps.browser` | Playwright browser, DOM snapshots, validators |
| `apps.configs` | Search config services, admin API, runtime settings |
| `apps.core` | Shared config, logging, errors, queue health, resource monitor |
| `apps.external_applications` | External ATS queue + Google Forms worker |
| `apps.forms` | Form scanner/engine/executor/validator, country/phone resolvers |
| `apps.graph` | Candidate entity/fact/relationship graph |
| `apps.interview_bank` | Offline interview question seeding |
| `apps.jobboards` | Board adapters (linkedin, glassdoor, indeed [disabled], wellfound, ats, naukri), career pages, daily monitor |
| `apps.knowledge` | Facts, truth resolver, hybrid search, FTS repo, answer cache |
| `apps.leadgen` | Hiring-manager / technical-recruiter discovery: sources, validation, dedup, lead score, exports (`docs/leadgen.md`) |
| `apps.llm` | `LLMRouter` + semantic search |
| `apps.notifications` | Telegram client, webhook, pending questions |
| `apps.observability` | Events, metrics, field traces, health |
| `apps.ops` | `/api/health` |
| `apps.outreach` | LinkedIn HR outreach |
| `apps.pacing` | Rate limits, backoff, circuit breakers, idempotency |
| `apps.questions` | Question models, HITL API |
| `apps.runs` | Run start/stop/status API |

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp config/profile.example.json config/profile.json
cp config/search_config.example.json config/search_config.json
```

Put the resume at `config/resume.pdf` (or set `resume_path`).

Ollama:

```bash
ollama serve
ollama list          # ensure qwen3.5:9b / gpt-oss:20b (or your model) exists
```

## Running

```bash
python main.py --dry-run --limit 3          # safe first run
python main.py --limit 1                    # one real application
python main.py --boards linkedin,glassdoor --limit 5
python main.py --career-pages --limit 5     # company career pages
python main.py --monitor --scan-only        # daily watch, no applying
python main.py --outreach                   # HR outreach mode
python manage.py runserver                  # web/API dashboard
```

Keep `"auto_submit": false` until you have inspected the agent's
behavior. `--auto-submit` or `"auto_submit": true` enables final
submissions.

Human-in-the-loop:

```bash
python manage.py telegram_poll          # dev long-polling
python manage.py check_telegram         # config check
python manage.py send_test_telegram     # test message
```

Career page health:

```bash
python scripts/health_check_career_pages.py --fast
python scripts/health_check_career_pages.py --browser
```

## Debugging

```bash
python dom-debug.py "https://www.linkedin.com/jobs/view/123456789/"
```

Outputs under `debug_dom/` (`snapshot.json`, `page.html`,
`visible_text.txt`, `page.png`).

## Email Discovery & Enrichment

JobAgent includes a self-hosted email discovery engine that finds professional email addresses for contacts (recruiters, hiring managers) using only local resources and public sources — **no paid API dependencies**.

### Quick Start

```bash
# 1. Configure (copy example and edit)
cp config/email_discovery.example.yaml config/email_discovery.yaml
cp config/email_discovery.example.env config/email_discovery.env

# 2. Run migrations
python manage.py migrate

# 3. Discover emails for all contacts without verified emails
python manage.py email_discover --all-unresolved --limit 50

# 4. Verify discovered emails
python manage.py email_verify --unverified --limit 100

# 5. View statistics
python manage.py email_stats --detailed
```

### Discovery Methods

| Method | Description | Config Flag |
|--------|-------------|-------------|
| **Database Lookup** | Search existing JobAgent contacts/emails | `providers.database_lookup` |
| **Public Website** | Crawl company team/about pages for emails | `providers.public_website` |
| **Company Resolver** | Resolve company name → domain (Wikipedia/Wikidata) | `providers.company_resolver` |
| **Pattern Inference** | Generate from learned company email patterns | `providers.pattern_inference` |

### Verification Pipeline

| Stage | Check | Enabled By Default |
|-------|-------|-------------------|
| 1. Syntax | RFC 5322 validation | ✅ |
| 2. DNS/MX | Multi-resolver DoH (Cloudflare + Google) | ✅ |
| 3. Gravatar | Profile existence check | ✅ |
| 4. SMTP | RCPT TO probe (port 25) | ❌ (optional) |

### Honest Scoring

Emails are classified into tiers that drive send decisions:

- **`safe`** — Multiple independent signals confirm (ground truth, SMTP, observed pattern) → **send by default**
- **`risky`** — Plausible but unconfirmed (pattern guess, catch-all, port 25 blocked) → **manual review required**
- **`bad`** — No MX, disposable, malformed → **drop**

**Key principle**: A pattern guess never reaches `safe` without corroboration.

### Commands

```bash
# Single contact
python manage.py email_discover --contact-id <uuid>

# Batch from CSV (contact_id or linkedin_url columns)
python manage.py email_discover --input contacts.csv

# Resume interrupted run
python manage.py email_discover --run-id <run-uuid>

# Dry run (show what would be processed)
python manage.py email_discover --all-unresolved --limit 10 --dry-run

# Statistics
python manage.py email_stats --detailed
```

### REST API

```bash
# Start discovery run
curl -X POST -H "Authorization: Token <token>" \
  -H "Content-Type: application/json" \
  -d '{"all_unresolved": true, "limit": 50}' \
  http://localhost:8000/api/email-discovery/runs/

# Get candidates for contact
curl -H "Authorization: Token <token>" \
  "http://localhost:8000/api/email-discovery/candidates/?contact_id=<uuid>"

# Get statistics
curl -H "Authorization: Token <token>" \
  http://localhost:8000/api/email-discovery/statistics/
```

### Configuration

All settings in `config/email_discovery.yaml` with `EMAIL_DISCOVERY_` env overrides:

```yaml
email_discovery:
  enabled: true
  batch:
    size: 100
    max_concurrency: 10
  verification:
    smtp: false        # Requires port 25 or MCP server
    gravatar: true
  providers:
    database_lookup: true
    public_website: true
    pattern_inference: true
    company_resolver: true
    mcp_smtp: false    # OpenLeads/OpenEnrich MCP
    mcp_harvest: false
    paid_apis: false
```

### AGPL Compliance

Reference implementations (OpenLeads, OpenEnrich) are AGPL-3.0. JobAgent:
- **Reimplements pure algorithms** (patterns, permutations, scoring) in-process
- **Runs heavy-lifting via MCP** (SMTP, deep harvest) as external servers
- **No AGPL code copied** into JobAgent codebase

### Documentation

- [Architecture](docs/email_discovery/architecture.md)
- [Installation](docs/email_discovery/installation.md)
- [Configuration](docs/email_discovery/configuration.md)
- [Provider Guide](docs/email_discovery/provider_guide.md)
- [Database Schema](docs/email_discovery/database_schema.md)
- [API Reference](docs/email_discovery/api_reference.md)
- [Accuracy Benchmark](docs/email_discovery/accuracy_benchmark.md)
- [Troubleshooting](docs/email_discovery/troubleshooting.md)
- [Performance Report](docs/email_discovery/performance_report.md)

## Safety

- Do not use the agent to bypass CAPTCHA, identity verification, or
  other security controls.
- Never put your LinkedIn password in `config/profile.json`; the
  persistent browser profile lives in `data/browser_profile/` (keep
  it out of git).
- Final submission is opt-in (`auto_submit=false` by default).
