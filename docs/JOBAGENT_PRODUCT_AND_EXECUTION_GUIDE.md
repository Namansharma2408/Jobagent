# JobAgent Product and Execution Guide

Last updated: 2026-10-17

## A. Product objective

JobAgent is a local-first job discovery, matching, application-preparation,
and operations system. It discovers jobs from authorized ATS sources and
board adapters, normalizes and deduplicates them, scores them against the
applicant profile, persists an inventory in SQLite, and prepares
applications through a Playwright browser worker without submitting
unless explicitly authorized.

The product's core loop is:

1. Configure sources and search criteria.
2. Discover and normalize jobs.
3. Deduplicate and score jobs.
4. Queue eligible jobs.
5. Prepare applications in a browser (fill, validate, report).
6. Resolve or record unanswered questions.
7. Track outcomes and recover safely after interruptions.
8. Operate via Django admin/API and logs.

Capabilities that are implemented and verified in this repository include
source-registry discovery, ATS providers (Greenhouse, Lever, Ashby),
deduplication, scoring, queue claiming, dry-run application preparation,
form scanning/filling, answer resolution, unresolved-question tracking,
and recovery. Indeed is intentionally disabled. ATS submission
(`provider.apply()`) is not yet implemented; dry runs are
submit-free by construction.

## B. Architecture and feature inventory

### Discovery

- Implementation: `apps/discovery/sources/engine.py`, `registry.py`,
  `search.py`, `capabilities.py`, `apps/discovery/ats/*`,
  `apps/discovery/management/commands/source_registry.py`.
- Entry points: `python manage.py source_registry ...`,
  `python manage.py ats_discover ...`, `python manage.py discovery_run`.
- State: `DiscoveredJob`, `DiscoveryRun`, `JobDiscoverySource`,
  `JobSnapshot`, `JobSource`, `ATSCompany`.
- External services: Greenhouse, Lever, Ashby public JSON APIs.
- Status: implemented and runtime-verified for Greenhouse; Lever/Ashby
  depend on network but are exercised by tests.

### Matching and scoring

- Implementation: `apps/discovery/filtering.py`, `scoring.py`,
  `apps/discovery/ats/worker.py` (`_apply_filter_and_score`).
- Inputs: `SearchRequest`, normalized jobs, `FilterConfig`,
  `ready_score_threshold`.
- Outputs: `score`, `status` transitions to `QUEUED` when eligible.
- Status: implemented and tested.

### Queue and recovery

- Implementation: `apps/discovery/queue.py`,
  `apps/pacing/state_machine.py`.
- Entry points: `claim_next`, `claim_specific`, `release`,
  `recover_expired_claims`.
- Status: implemented and tested; crash recovery verified by soak tests.

### Application browser worker

- Implementation: `apps/forms/*`, `apps/applications/management/commands/application_dry_run.py`,
  `apps/browser/*`.
- Entry point: `python manage.py application_dry_run --job-id N`.
- Status: implemented and runtime-verified; no submit path exists for ATS.

### Answer resolution and question ontology

- Implementation: `apps/knowledge/*`, `apps/questions/*`,
  `apps/forms/resolver.py`.
- Entry points: `profile_facts`, `harvest_needs_review`,
  `knowledge` APIs.
- Status: implemented; unresolved questions are recorded and reviewed.

### Dashboard and operations

- Implementation: Django admin and `apps/configs/admin_api.py`.
- Entry point: `python manage.py runserver`, `/admin/`.
- Status: admin reflects database state; additional API views can be
  added.

### Company/contact intelligence

- Implementation: `apps/outreach/*`, `apps/wellfound_dom/company_linkedin.py`.
- Status: people outreach workflow exists; associations to jobs are
  partial.

## C. Feature-level operating guide

### Discovery

Dry-run (no writes):

```bash
python manage.py source_registry discover --query "engineer" --remote --max-results 20
```

Persisted run:

```bash
python manage.py source_registry discover --query "engineer" --write --max-results 50
```

Source management:

```bash
python manage.py source_registry list
python manage.py source_registry health
python manage.py source_registry seed
python manage.py source_registry enable <id>
python manage.py source_registry disable <id>
```

### Application dry-run

```bash
python manage.py application_dry_run --job-id <ID> --max-passes 5
```

### Application submit (approval-gated)

```bash
# Dry-run evaluation only (default, never submits):
python manage.py application_submit --job-id <ID>

# Real submission (requires approval + JOBAGENT_ALLOW_SUBMIT=1):
JOBAGENT_ALLOW_SUBMIT=1 python manage.py application_submit --job-id <ID> --submit
```

This never submits. It claims the job, opens the application page in the
main browser profile, scans and fills fields, validates, reports, and
releases the claim back to `QUEUED`.

### Unresolved questions

```bash
python manage.py harvest_needs_review --limit 10 --no-browser
```

### Dashboard

```bash
python manage.py runserver
# open http://127.0.0.1:8000/admin/
```

Review / approval APIs:

```bash
curl http://127.0.0.1:8000/admin/api/application-review/
curl -X POST http://127.0.0.1:8000/admin/api/approve-application/ \
  -H 'Content-Type: application/json' -d '{"job_id": 687, "approver": "operator"}'
curl -X POST http://127.0.0.1:8000/admin/api/retry-application/ \
  -H 'Content-Type: application/json' -d '{"job_id": 687}'
```

### Logs

Application and worker logs are under `logs/`. Discovery logs print to
stdout with per-source outcomes.

## D. Implementation roadmap

Immediate (completed in this pass):
- Fix dry-run per-field filled reporting.
- Fix dry-run state-after reporting after claim release.
- Update product guide.

Subsequent:
- Implement ATS provider `apply()` with approval-gated submit.
- Controlled upload-attach dry-run.
- Improve dashboard APIs for discovery runs and unresolved questions.
- Tie company/contact intelligence to discovered jobs.

Blocked:
- Indeed live access (no authorized API).
- Live ATS submission requires explicit per-job approval plus
  `JOBAGENT_ALLOW_SUBMIT=1`; dry runs remain submit-free.

Completed in this pass:
- Per-job approval gate enforced in ApplicationWorker.
- Admin review/approve/retry APIs.
- Dashboard APIs for discovery state (existing).

## E. Operational runbook

### Start/stop services

```bash
python manage.py runserver
# stop with Ctrl+C
```

### Configure environment

Copy `.env.example` to `.env` and fill secrets. Do not commit `.env`.

### Run discovery

Use `source_registry discover` as above. Verify database counts:

```bash
sqlite3 data/jobagent.db "select status,count(*) from discovered_jobs group by status;"
```

### Browser workflow

Dry-run only unless `--auto-submit` is explicitly enabled.

### Recover stuck jobs

Expired claims recover automatically via `recover_expired_claims()`. Unknown
submission states are never auto-resubmitted.

### Diagnose failures

Inspect per-source outcomes in discovery output and `logs/`. Distinguish
dry-run (`submitted=false`) from submission.

---

## Implementation notes (2026-10-17)

- Fixed `FormRunResult` to carry `filled_ids` so dry-run reports can show
  per-field filled status accurately despite scanner value redaction.
- Fixed dry-run command to report the post-release job state.
