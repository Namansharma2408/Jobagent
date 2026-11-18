---
kind: database_design
status: maintained
evidence_type: verified_from_source
---

# Database design

## Phase 1 (applied: `company_intel.0001_initial`)

### `company_sources` (`CompanySource`)
Registry for company ecosystems. One row per (provider, name). Holds health,
pacing overrides, and the incremental-run `checkpoint` JSON
(`pages_done`, `complete`, `note`, `last_run_at`, `last_error`).

### `company_source_records` (`CompanySourceRecord`)
Provenance for one sighting of a company on a source.

| Column | Notes |
| --- | --- |
| `source` → `company_sources.id` | CASCADE |
| `company` → `leadgen_companies.id` | CASCADE; canonical identity |
| `source_record_id` | source-native stable id (Waas: **slug**) |
| `profile_url` | canonical Waas profile URL |
| `yc_slug` / `yc_batch` | indexed |
| `website_display` | domain chip as displayed (unverified until enrichment) |
| `is_hiring` | Waas badge — signal only, never proof |
| `visible_jobs` | count of `visible` jobs at observation time |
| `observed_at`, `first_seen_at`, `last_seen_at` | auto |
| `payload_hash`, `raw_payload` | compact JSON sighting (never full HTML) |

**Uniqueness:** `(source, source_record_id)`.
**Applied to `data/jobagent.db` on 2026-11-03.**

**Reuse, not duplicate:** `leadgen_companies` remains the only company table;
`discovered_jobs` / `job_sources` / `ats_companies` remain the job discovery
tables; `leadgen_contacts` the people table.

## Applied migrations

| Phase | Migration | Tables |
| --- | --- | --- |
| 2 | `0002_companyjobopportunity_companysignal_and_more` | `company_signals`, `company_enrichments`, `company_job_opportunities`, `job_source_references` |
| 3 | `0003_companyqualification_companyscorehistory` | `company_qualifications`, `company_score_history` |
| 4 | `0004_companyemployment` | `company_employments` |
| 5 | `0005_companytargetingrun_companytargetingevent_and_more` | `company_targeting_runs`, `company_targeting_events`, `outreach_company_associations` |

All are additive. No existing model is altered or renamed.
