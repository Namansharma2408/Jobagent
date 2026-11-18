# JobAgent — Complete Command Reference

All commands run from the repository root with the virtual environment active:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

---

## 1. `main.py` — Primary runner (boards + outreach + career pages + Wellfound)

Default board is `linkedin` if `--boards` is omitted.
Source: `main.py:62` (`parse_args`).

### Job boards — apply

```bash
# Safe first runs
python main.py --dry-run --limit 3
python main.py --limit 1

# Single / multi board
python main.py --boards linkedin --limit 5
python main.py --boards linkedin,glassdoor,wellfound,ats --limit 5
python main.py --boards naukri --limit 5

# Real submit + headless
python main.py --boards linkedin --limit 5 --auto-submit --headless

# Unlimited long-run (0 removes attempt + confirmed caps)
python main.py --boards linkedin --limit 0 --auto-submit

# Unseen / retry gates (override config only_unseen_jobs)
python main.py --boards linkedin --limit 5 --only-unseen
python main.py --boards linkedin --limit 5 --allow-retry
```

Valid `--boards` values: `linkedin,glassdoor,indeed,wellfound,ats` (+ `naukri` implemented in `apps/jobboards/boards/`).
Note: `indeed` is **disabled by default and fails closed** — no authorized job-seeker API exists
(ToS prohibit automation; see `docs/indeed_integration.md`). Passing it prints the reason
and skips it; an indeed-only run exits non-zero without launching a browser.

`indeed` becomes runnable only in **authorized browser mode** (human-supervised
discovery, no automated submission):

```bash
# Visible, operator-driven discovery through the dedicated Chrome profile
JOBAGENT_INDEED_AUTHORIZED_BROWSER=1 python main.py --boards indeed --discover-only --limit 3

# Same run, but each listing's detail page is opened for the description
JOBAGENT_INDEED_AUTHORIZED_BROWSER=1 python main.py --boards indeed --discover-only --enrich --limit 2
```

Safety invariants for that mode:

- Discovery only. `IndeedBoard.apply_to_job` / `IndeedApplyFlow.run` additionally
  require `JOBAGENT_INDEED_AUTHORIZED_APPLY=1`, which this repository never sets.
- The adapter never types credentials. Sign in manually with `--browser-login`.
- A Cloudflare/verification page stops the source for the run
  (`blocked=checkpoint`); a HTTP 429 pauses the source (`blocked=rate_limited`).
  No bypass, no stealth, no proxy evasion.
- The operator's everyday Chrome profile is never used (Chrome 136+ blocks
  remote debugging against the default user-data directory anyway).

### Indeed: driving the operator's own browser (`--attach-cdp`)

When a site answers with a challenge, the supported way through is a human.
`--attach-cdp` lets the agent drive **the browser you opened yourself**, so
you sign in and resolve any challenge by hand and the agent uses that same
browser — no second instance, no second profile.

```bash
# 1. Open the dedicated profile yourself, with a debugging port
/usr/bin/google-chrome-stable \
  --user-data-dir="$PWD/data/browser_profile_chrome" \
  --profile-directory="Profile 1" \
  --remote-debugging-port=9222 \
  "https://www.indeed.com/"

# 2. Sign in / clear the challenge in that window, then run the agent
JOBAGENT_INDEED_AUTHORIZED_BROWSER=1 python main.py --boards indeed \
  --discover-only --limit 1 --attach-cdp http://127.0.0.1:9222
```

- The profile is verified before the attach (from the process table); the
  attach is **refused** if the browser uses any other profile, so your
  everyday Chrome can never be automated by accident.
- The operator's browser is left running when the run ends.
- This is not a bypass: the site sees the same client you warmed, and a
  human resolves anything that still asks for one.

### Indeed: the source cooldown

A challenge or block page is **not** an HTTP 429, so the shared rate limiter
never backs off on its own — the next run would repeat the refusal
immediately and the refusal escalates. The adapter therefore records a
**persistent cooldown** (`SourceRateLimiter.pause_source`, 30 minutes by
default) when the site refuses, and the next run refuses to start until it
expires:

```bash
# the cooldown is visible in the source state
python main.py --boards indeed --discover-only --limit 1
# -> Source indeed is paused for 1795s after a site challenge or block.
```

Waiting for that cooldown is the supported behaviour. Do not add evasion to
avoid it.

Per-board pacing for Indeed is a **runtime setting**: it lives in the
Django `JobAgentConfig` model (`board_overrides`, editable in Django Admin)
and overrides the shared values. The defaults are deliberately conservative —
one keyword, one page per keyword, a 20–40 s pause between searches:

```json
{
  "board_overrides": {
    "indeed": {
      "keywords": ["software development engineer"],
      "inter_job_delay_s": [20.0, 40.0],
      "max_pages_per_keyword": 1
    }
  }
}
```

Global modifiers: `--headless`, `--dry-run` (wins over `--auto-submit`), `--auto-submit`, `--limit N`.

### Browser profile (dedicated automation profile)

```bash
# Print the resolved profile (root, profile dir, executable, lock state)
python main.py --browser-profile-status

# Open the dedicated profile visibly and sign in by hand
python main.py --browser-login
```

`--browser-login` never reads, types or stores a credential: it opens the
visible profile and waits for you to press ENTER before closing it.
Details: `docs/browser_profile.md`.

### LinkedIn Jobs — discovery-only (never applies)

Record LinkedIn Jobs listings to the tracking DB with `status='discovered'`
without applying to any of them. Two-phase workflow: discover today,
claim + apply in a later `--allow-retry` run.

```bash
# Record fresh listings only (dedup vs. anything already tracked)
python main.py --discover-only
python main.py --boards linkedin --discover-only --limit 5

# Also open each listing's detail page for the full description
# (failure-isolated: a page failure records the card with empty fields)
python main.py --boards linkedin --discover-only --enrich --limit 5

# Re-attempt previously discovered listings through the apply pipeline
python main.py --boards linkedin --limit 5 --allow-retry
```

Safety invariants:

- `--discover-only` rejects `--auto-submit` (`main.py:470`; never applies, never claims).
- `--enrich` is impossible without `--discover-only` (`main.py:462`).
- Checkpoints/authwalls/429s raise `LinkedInProtectionError` and stop the run
  (detection only, never a bypass) — resolve manually in `data/browser_profile/`.
- `--allow-retry` is what ever submits an application for a `discovered` row;
  plain runs and unseen-only runs skip them.

Source: `run_discovery_only` (`main.py:1438`), flags (`main.py:316-333`).
Details: `docs/linkedin_jobs_integration.md`.

### Career pages / monitor

```bash
python main.py --career-pages --limit 5
python main.py --career-url "https://boards.greenhouse.io/xyz" --limit 5
python main.py --monitor --scan-only
python main.py --monitor --scan-only --limit-pages 5
python main.py --monitor --limit 5
```

### Outreach (classic HR outreach)

```bash
python main.py --outreach
python main.py --outreach --headless --auto-submit
```

### People Outreach (isolated — uses `config/people_campaign.yaml`)

Cannot be combined with `--boards/--outreach/--limit/--monitor/--auth-*` (`main.py:409`).

```bash
python main.py --people-outreach
python main.py --people-outreach --dry-run --headless

# Queue management (no browser needed)
python main.py --people-queue-status
python main.py --people-queue-list queued
# states: queued, in_review, ready_for_manual_outreach, manual_action_required, resolved, skipped, blocked, error
python main.py --people-gate-check
python main.py --people-queue-resume --people-queue-batch-size 25 --people-queue-limit 50
python main.py --people-review
python main.py --people-review in_review
python main.py --people-resolve "<profile_url>" --people-reason "reason"
python main.py --people-skip "<profile_url>" --people-reason "reason"
python main.py --people-reconcile
```

### Auth (standalone, skips job runs)

```bash
python main.py --auth-login "https://www.linkedin.com/login" --auth-site linkedin
python main.py --auth-signup "https://example.com/signup" --auth-site linkedin
```

### Wellfound offline DOM bulk (via main.py)

```bash
python main.py --wellfound-dom wellfound-page.html --wellfound-mode dry_run
python main.py --wellfound-dom wellfound-page.html --wellfound-detail wellfound-job-page.html --wellfound-mode review --wellfound-limit 20
python main.py --wellfound-dom wellfound-page.html --wellfound-mode submit --wellfound-batch-size 10 --wellfound-min-score 35 --wellfound-allow-partial --wellfound-answers
```

---

## 2. `supervisor.py` — 5-hour continuous loop

Hardcoded at `supervisor.py:312`: `hours=5, batch_limit=15`.

```bash
python supervisor.py
# Phase 1: python main.py --boards linkedin --limit 15 --auto-submit --headless (looped)
# Phase 2: python main.py --outreach --headless --auto-submit
```

---

## 3. `manage.py` — Django / dashboard / discovery / Telegram

```bash
python manage.py runserver
python manage.py migrate
python manage.py jobagent_health
```

### Applications

```bash
python manage.py application_dry_run --job-id <ID>
python manage.py application_worker --limit 10
python manage.py explore_applications --provider <name> --limit 10 --headless
python manage.py harvest_needs_review --limit 10 --no-browser
```

### Approval ledger (safety artifact — read before touching)

`data/review_approvals.jsonl` authorises exactly one real submission per
record. The ledger is **append-only** and its default path is resolved at
call time, so a test can never write into it.

```bash
# Read-only audit: records, currently approved job ids, flagged entries
python manage.py approval_ledger audit
python manage.py approval_ledger audit --suspicious

# Cancel one authorization WITHOUT deleting the record (appends a revocation)
python manage.py approval_ledger revoke --job-id <ID> --approver operator \
    --reason "stale test approval"

# Remove records (destructive: needs --apply, writes a timestamped backup)
python manage.py approval_ledger prune --approver-filter test --apply
```

Without `--apply`, `prune` is a dry run.

### Discovery (no applications)

```bash
python manage.py company_intel_discover --from-file capture.html --dry-run
python manage.py company_intel_discover --company-details --ingest-jobs
python manage.py company_intel_discover --enrich
python manage.py company_intel_qualify --all
python manage.py company_intel_people --all --promote-store
python manage.py company_intel_targeting --all --dry-run
python manage.py company_intel_targeting --status
python manage.py discovery_run --provider wellfound
python manage.py job_pipeline --query "backend" --remote --max-results 50
python manage.py ats_discover test
python manage.py ats_discover run
python manage.py source_registry list
python manage.py source_registry health
python manage.py source_registry discover
```

### Lead discovery (hiring managers / technical recruiters)

See `docs/leadgen.md` for the full workflow and the compliance
contract. Each command exists with an underscore and a hyphen spelling
(`configure_sources` / `configure-sources`).

```bash
# Inspect the authorized sources (never prints credentials)
python manage.py configure_sources list
python manage.py configure_sources add --name licensed_api --type licensed_api \
    --permission-basis licensed_provider --token-env LEADGEN_LICENSED_API_TOKEN
python manage.py configure_sources enable|disable --name licensed_api

# Verify that the sources are usable (fails fast, non-zero exit)
python manage.py check_sources
python manage.py check_sources --source web_discovery
python manage.py check_sources --source web_discovery --offline

# Global search plan (query registry); dry-run by default
python manage.py generate_search_plan --source web_discovery --dry-run
python manage.py generate_search_plan --source web_discovery --regions Europe,Asia-Pacific

# Import: manual sources need a file, the web source runs the plan
python manage.py import_contacts --source csv_import --file docs/leadgen/sample_contacts.csv
python manage.py import_contacts --source linkedin_export --file ~/exports/sales_navigator.csv
python manage.py import_contacts --source operator_store
python manage.py import_contacts --source licensed_api --resume

# Bounded, resumable acquisition run against the permitted public pages
python manage.py import_contacts --source web_discovery --stages people
python manage.py import_contacts --source web_discovery --stages company_enrich
python manage.py import_contacts --source web_discovery --stages people --resume
python manage.py import_contacts --source web_discovery --target 5000 \
    --max-records 5000 --max-requests 600 --max-seconds 3600

# Each public search index is an independent source with its own
# capability check (one blocked index never stops the others)
python manage.py check_sources --source index_duckduckgo_html
python manage.py import_contacts --source index_duckduckgo_html --stages people

# The employer directory: the permitted public category listings
python manage.py import_contacts --source wikipedia_directory --stages companies \
    --categories "Category:Software companies by country"

# Harvest the public team pages of a given company list
python manage.py import_contacts --source web_discovery --stages people \
    --company-list data/leadgen_companies.csv

# Harvest the public team pages of the employers already in the database
python manage.py import_contacts --source web_discovery --stages people \
    --from-database --require-size

# Validate, deduplicate, score
python manage.py validate_contacts --all
python manage.py deduplicate_contacts
python manage.py score_contacts

# Report and exports (the primary export holds the eligible contacts only)
python manage.py show_discovery_report
python manage.py show_discovery_report --json --out data/leadgen_exports/discovery_report.json
python manage.py source_yield_report --output-dir data/leadgen_exports
python manage.py export_contacts --companies --candidates --review-queue --report \
    --output-dir data/leadgen_exports
python manage.py export_review_queue --output-dir data/leadgen_exports

# Filtered exports
python manage.py export_contacts --country Germany --persona tier_a_direct_technical_hiring
python manage.py export_contacts --min-employees 51 --max-employees 1000 --min-lead-score 70
python manage.py export_contacts --verification-status verified --hiring-relevance active_hiring

# Outreach preparation: drafts for manual review, nothing is sent
python manage.py prepare_outreach --limit 50
```

Safety invariants: no profile scraping, no search-limit bypass, no
bulk automated messaging, opt-out records are excluded from every
export, and a source without `bulk_extraction_allowed` refuses to run
automatically.

### External forms

```bash
python manage.py run_google_forms_worker --once
python manage.py run_google_forms_worker --workers 4
```

### Profile facts

```bash
python manage.py profile_facts audit
python manage.py profile_facts reconcile
python manage.py profile_facts questions
python manage.py profile_facts validate
python manage.py profile_facts health
```

### Telegram human-in-the-loop

```bash
python manage.py telegram_poll
python manage.py check_telegram
python manage.py send_test_telegram
python manage.py configure_telegram_webhook --url https://example.com/api/webhooks/telegram/
python manage.py telegram_webhook_status
python manage.py delete_telegram_webhook
```

---

## 4. `scripts/wellfound_*` — Wellfound live flows

```bash
# Offline bulk (standalone version of main.py --wellfound-dom)
python scripts/wellfound_dom_run.py --listings wellfound-page.html --detail wellfound-job-page.html --mode dry_run --limit 20
python scripts/wellfound_dom_run.py --listings wellfound-page.html --mode review --allow-partial --batch-size 5
python scripts/wellfound_dom_run.py --listings wellfound-page.html --mode submit --allow-submit

# Live dry-run (never clicks submit, leaves browser open for inspection)
python scripts/wellfound_live_dryrun.py --job-url https://wellfound.com/jobs/... --visible
python scripts/wellfound_live_dryrun.py --auto-pick --visible --limit 12 --max-jobs 4

# Live real submit (requires --confirm-submit, Mistral-only)
python scripts/wellfound_live_apply.py --auto-pick --llm mistral --confirm-submit
python scripts/wellfound_live_apply.py --job-url https://wellfound.com/jobs/... --confirm-submit
python scripts/wellfound_live_apply.py --auto-pick --confirm-submit --no-pause --limit 12 --max-jobs 1
```

---

## 5. Health, debug, one-offs, tests

```bash
# Career page health
python scripts/health_check_career_pages.py --fast
python scripts/health_check_career_pages.py --browser --limit 20

# DOM debug (outputs debug_dom/: snapshot.json, page.html, visible_text.txt, page.png)
python dom-debug.py "https://www.linkedin.com/jobs/view/123/" [--headless]

# Bounded LinkedIn Easy Apply dry-run (headless, fill+validate, never submit)
python dryrun_job.py [JOB_ID TITLE COMPANY]

# Tests
pytest
```

Boards implemented in `apps/jobboards/boards/`: `linkedin_board.py`, `glassdoor.py`, `indeed.py` (fail-closed by default; authorized browser discovery only — see `docs/indeed_integration.md`), `wellfound.py`, `ats_board.py`, `naukri.py`.

---

## 8.5 `company_intel_*` — Company intelligence (YC ecosystem)

Y Combinator companies are discovered via Work at a Startup (`workatastartup`)
and fused into the existing discovery/application/people/outreach systems.
See `docs/company_intelligence/`.

```bash
# Offline parse of a saved directory capture (no network)
python manage.py company_intel_discover --from-file tests/fixtures/company_intel/main-page.html --dry-run

# Live discovery — needs a one-time Waas sign-in inside the DISCOVERY browser
# profile (operator action; adapter raises SourceAccessBlocked otherwise)
python manage.py company_intel_discover --limit 10 --company-details --ingest-jobs

# Enrich synced companies (website/careers/ATS detection, paced, robots.txt honored)
python manage.py company_intel_discover --enrich

# Score + persist qualification (weights in config/automation.yaml companyIntel)
python manage.py company_intel_qualify --all
python manage.py company_intel_qualify --company finku

# Associate people (Waas founders + promoted people-workflow candidates)
python manage.py company_intel_people --all --dry-run
python manage.py company_intel_people --company finku --promote-store

# Run / resume the targeting lifecycle (never applies, never sends)
python manage.py company_intel_targeting --all
python manage.py company_intel_targeting --status
python manage.py company_intel_targeting --company finku --dry-run
```

Safety invariants:

- Waas jobs are ingested as `DiscoveredJob(provider="workatastartup")` — the
  existing readiness gate + per-job approval still govern any submission.
- Targeting never submits applications and never sends outreach; outreach
  associations are `proposed` drafts for the operator's existing workflows.
- `--dry-run` on every command is write-free (rolled back).
