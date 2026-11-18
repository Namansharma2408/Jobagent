# JobAgent command reference

Run commands from the repository root with the project virtual environment
active. This reference lists the current entry points and commonly used
workflows. For exact options, use `--help`; Django commands are discovered from
`apps/*/management/commands/`.

```bash
source venv/bin/activate
```

## Safe checks and local setup

```bash
python manage.py check
python manage.py migrate --check
python manage.py jobagent_health
python main.py --browser-profile-status
python scripts/knowledge_graph.py check
```

`--browser-profile-status` reports the one configured profile and lock state.
Every browser command uses this same profile, including discovery. Sign in
once with the required `namansharma.techwork@gmail.com` account using
`python main.py --browser-login`. `--discovery-browser-login` remains as a
compatibility alias for the same shared profile.

## Job discovery

### Source-driven ATS discovery (HTTP; no applications)

`job_pipeline` is dry-run by default. Add `--write` only when persistence is
intended.

```bash
python manage.py job_pipeline --query "software engineer" --remote --max-results 5 --limit-sources 1
python manage.py job_pipeline --query "backend" --countries US,CA --max-results 20
python manage.py ats_discover test
python manage.py ats_discover run
python manage.py discovery_run --provider greenhouse
python manage.py source_registry list
python manage.py source_registry health
python manage.py source_registry discover
```

`ats_discover run`, `discovery_run`, and `source_registry discover` can fetch
remote data and write discovered jobs. Prefer `job_pipeline` without `--write`
for a write-free pipeline preview. `source_registry` also supports `add`,
`enable`, `disable`, `update`, and `seed`; check its help before changing the
registry.

### Browser-board discovery (opens a browser)

```bash
python main.py --boards linkedin --discover-only --dry-run --limit 3 --headless
python main.py --boards glassdoor --discover-only --dry-run --limit 3 --headless
python main.py --boards naukri --discover-only --dry-run --limit 3 --headless
python main.py --boards wellfound --discover-only --dry-run --limit 3 --headless
```

`--discover-only` never applies and cannot be combined with `--auto-submit`.
Board availability depends on site access and account state. If a login,
checkpoint, or access block appears, stop that source and resolve it manually;
the agent does not bypass challenges. Indeed is fail-closed unless the
authorized browser mode described in `docs/indeed_integration.md` is enabled.

### Career pages and monitoring

```bash
python main.py --career-url "https://boards.greenhouse.io/example" --discover-only --dry-run --limit 3
python main.py --monitor --scan-only --limit-pages 5
```

### Work at a Startup / company intelligence

Offline parser preview (no network):

```bash
python manage.py company_intel_discover --from-file tests/fixtures/company_intel/main-page.html --dry-run
```

Live access validation/discovery uses the configured shared browser profile.
It may require a one-time manual sign-in with
`python main.py --browser-login`:

```bash
python manage.py company_intel_discover --validate-access --dry-run
python manage.py company_intel_discover --limit 10 --dry-run
```

Company detail fetching, job ingestion, enrichment, and qualification can
write data or make network requests. Preview supported changes with
`--dry-run` first:

```bash
python manage.py company_intel_discover --limit 10 --company-details --ingest-jobs --dry-run
python manage.py company_intel_discover --enrich --dry-run
python manage.py company_intel_people --all --dry-run
python manage.py company_intel_targeting --all --dry-run
python manage.py company_intel_targeting --status
```

`company_intel_qualify` persists qualification verdicts and has no dry-run
option. Use `python manage.py company_intel_qualify --help` before invoking it.

## Applications: inspect and validate without submitting

```bash
python manage.py explore_applications --limit 3 --headless
python manage.py application_dry_run --job-id <QUEUED_JOB_ID>
python manage.py application_submit --job-id <JOB_ID>
python main.py --boards linkedin --dry-run --limit 1 --headless
```

`explore_applications` is instrumentation only and never submits.
`application_dry_run` requires a queued job. `application_submit` without
`--submit` is a dry run. Real submission is guarded by the readiness gate,
per-job approval, `JOBAGENT_ALLOW_SUBMIT=1`, and verified confirmation; see
`docs/knowledge_graph/SAFETY_AND_POLICIES.md`. `application_worker` processes
the application queue and is not a dry-run command; do not use it for a safe
pipeline check.

## Company people and outreach queue

```bash
python main.py --people-queue-status
python main.py --people-queue-list queued
python main.py --people-gate-check
python main.py --people-review
python main.py --people-reconcile
python main.py --people-outreach --dry-run --headless
```

Queue resolution commands (`--people-resolve` and `--people-skip`) update
review state. People outreach dry-run inspects candidates without connecting.

## Candidate intelligence and resumes

Use fixture inputs for a local pipeline check; choose a temporary output
directory to keep generated artifacts out of the repository:

```bash
python manage.py test_candidate_intelligence --help
python manage.py analyze_job --help
python manage.py generate_tailored_resume --help
python manage.py validate_tailored_resume --help
python manage.py resume_generation_report --help
```

The candidate-intelligence commands require explicit input paths/options.
Consult each command's help before running it; avoid using personal profile,
resume, or answer files as test fixtures.

## Email discovery

```bash
python manage.py email_stats
python manage.py email_discover --all-unresolved --limit 1 --dry-run
```

Discovery without `--dry-run` may persist results. `email_verify` can contact
external verification services and may consume configured API credits; review
its help and configuration before use.

## Lead discovery

Lead-generation commands use authorized sources configured in
`config/leadgen.yaml`. Discovery imports are dry-run by default only when
`--dry-run` is supplied; inspect source permissions and budgets before live
acquisition.

```bash
python manage.py configure_sources list
python manage.py check_sources --source web_discovery --offline
python manage.py generate_search_plan --source web_discovery --dry-run
python manage.py import_contacts --source web_discovery --stages people --dry-run --limit 10
python manage.py show_discovery_report
```

Imports with `--dry-run` do not write to the database. Validation,
deduplication, and scoring commands can update database state; inspect their
help before running them. Public-page acquisition is bounded by configured
permissions and request limits. Outreach preparation creates drafts and may
update contact states; it does not send messages:

```bash
python manage.py prepare_outreach --help
```

## Operations and integrations

```bash
python manage.py runserver
python manage.py migrate
python manage.py check_telegram
python manage.py telegram_webhook_status
python manage.py profile_facts audit
python manage.py profile_facts health
```

Commands such as `telegram_poll`, `send_test_telegram`,
`configure_telegram_webhook`, `run_google_forms_worker`, and
`application_worker` can perform external actions or process queued work.
Consult `--help` and configuration before running them.

## Current CLI entry points

- `main.py`: browser board discovery, gated application workflows, career
  pages, monitoring, people outreach, and offline Wellfound DOM processing.
- `manage.py`: Django discovery, company intelligence, candidate intelligence,
  applications, lead generation, email, profile, and integration commands.
- `supervisor.py`: continuous runner; it is not a dry-run validation command.
- `scripts/wellfound_dom_run.py`: offline Wellfound DOM processing.
- `scripts/wellfound_live_dryrun.py`: live Wellfound form inspection; opens a
  browser and never submits.

List all registered Django commands with `python manage.py help` and inspect
options with `python manage.py <command> --help`. Do not assume a command is
write-free because it is called a discovery, validation, or worker command.
